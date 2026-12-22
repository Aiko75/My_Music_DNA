"""Session-owned execution of one synthetic heavy Job at a time."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID

from sqlalchemy import Connection, cast, create_engine, func, or_, select, update
from sqlalchemy.dialects.postgresql import TIMESTAMP
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from ..config import runtime_url
from . import service
from .schemas import ImportReport, JobOutcome, JobSnapshot, SYNTHETIC_SOURCE
from .tables import import_jobs, jobs

# Two signed int32 keys in PostgreSQL's session lock namespace.
HEAVY_JOB_LOCK = (0x4D4D44, 1)
STALE_AFTER = timedelta(seconds=30)
Handler = Callable[[JobSnapshot, Callable[[], None]], JobOutcome]


def database_clock():
    # Compare timestamps at the precision used by the Job columns.
    return cast(func.statement_timestamp(), TIMESTAMP(timezone=True, precision=3))


class RunnerConnectionLost(service.JobError):
    def __init__(self) -> None:
        super().__init__("RUNNER_CONNECTION_LOST")


class RunnerBlocked(service.JobError):
    def __init__(self, job_id: UUID) -> None:
        super().__init__("RUNNER_BLOCKED_BY_RUNNING_JOB")
        self.job_id = job_id


class RunnerLease:
    """Use the original physical connection for every mutation of an attempt."""

    def __init__(self, connection: Connection) -> None:
        self._connection = connection
        self._physical = connection.connection.driver_connection
        self._job_id: UUID | None = None
        self._claimed = False
        self.blocking_job_id: UUID | None = None

    @contextmanager
    def _session(self) -> Iterator[Session]:
        if (
            self._connection.closed or self._connection.invalidated
            or self._physical.closed or self._physical.broken
            or self._connection.connection.driver_connection is not self._physical
        ):
            raise RunnerConnectionLost()
        try:
            with Session(bind=self._connection) as session:
                yield session
        except DBAPIError as error:
            if error.connection_invalidated or self._physical.closed or self._physical.broken:
                raise RunnerConnectionLost() from None
            raise

    def recover(self, stale_after: timedelta = STALE_AFTER) -> tuple[UUID, ...]:
        """Fail abandoned attempts. Retrying remains an explicit, separate operation."""
        if stale_after <= timedelta(0):
            raise ValueError("Heartbeat expiry must be positive.")
        if self._claimed:
            raise service.JobError("CONFLICT")
        with self._session() as session, session.begin():
            now = database_clock()
            expired = func.coalesce(jobs.c.heartbeat_at, jobs.c.started_at) < (now - stale_after)
            invalid = or_(jobs.c.heartbeat_at > now, jobs.c.heartbeat_at < jobs.c.started_at)
            synthetic = select(import_jobs.c.job_id).where(import_jobs.c.source == SYNTHETIC_SOURCE)
            updated = session.scalars(
                update(jobs).where(
                    jobs.c.type == "import", jobs.c.status == "running",
                    # A future start cannot be closed without violating finish >= start.
                    jobs.c.id.in_(synthetic), jobs.c.started_at <= now, or_(expired, invalid),
                ).values(
                    status="failed", result_status="none", error_code="RUNNER_INTERRUPTED",
                    error_message=None, finished_at=func.statement_timestamp(),
                ).returning(jobs.c.id)
            )
            return tuple(updated)

    def claim(self) -> JobSnapshot | None:
        if self._claimed:
            raise service.JobError("CONFLICT")
        self.blocking_job_id = None
        with self._session() as session, session.begin():
            # A lost runner may still have a fresh heartbeat. Wait for expiry
            # instead of opening another attempt while that row is still running.
            running = (select(jobs.c.id).where(jobs.c.type == "import", jobs.c.status == "running")
                       .order_by(jobs.c.created_at, jobs.c.id).limit(1))
            self.blocking_job_id = session.scalar(running)
            if self.blocking_job_id is not None:
                return None
            pending = (
                select(jobs.c.id).join(import_jobs, jobs.c.id == import_jobs.c.job_id)
                .where(jobs.c.type == "import", jobs.c.status == "pending", import_jobs.c.source == SYNTHETIC_SOURCE)
                .order_by(jobs.c.created_at, jobs.c.id).limit(1)
                .with_for_update(of=jobs)
            )
            job_id = session.scalar(pending)
            if job_id is None:
                return None
            snapshot = service._start_locked(session, job_id)
        self._job_id = job_id
        self._claimed = True
        return snapshot

    def heartbeat(self) -> None:
        with self._session() as session:
            if self._job_id is None:
                raise service.JobError("CONFLICT")
            service.heartbeat_job(session, self._job_id)

    def finish(self, outcome: JobOutcome) -> JobSnapshot:
        with self._session() as session:
            if self._job_id is None:
                raise service.JobError("CONFLICT")
            result = service.finish_job(session, self._job_id, outcome)
        self._job_id = None
        return result


@contextmanager
def take_lease(url: URL) -> Iterator[RunnerLease | None]:
    """Try once, without blocking, then physically close the lock connection."""
    url = runtime_url(url.render_as_string(hide_password=False))
    engine = create_engine(
        url, poolclass=NullPool, hide_parameters=True,
        connect_args={"connect_timeout": 2, "options": "-c statement_timeout=1500"},
    )
    try:
        with engine.connect() as connection:
            with connection.begin():
                acquired = connection.scalar(select(func.pg_try_advisory_lock(*HEAVY_JOB_LOCK)))
            # NullPool closes the PostgreSQL session, releasing even an
            # advisory lock held when a transaction or handler fails.
            yield RunnerLease(connection) if acquired else None
    finally:
        engine.dispose()


def synthetic_handler(_job: JobSnapshot, heartbeat: Callable[[], None]) -> JobOutcome:
    heartbeat()
    return JobOutcome(status="completed", result_status="success", report=ImportReport(total_records=0))


def run_once(url: URL, handler: Handler = synthetic_handler) -> JobSnapshot | None:
    with take_lease(url) as lease:
        if lease is None:
            return None
        lease.recover()
        job = lease.claim()
        if job is None:
            if lease.blocking_job_id is not None:
                raise RunnerBlocked(lease.blocking_job_id)
            return None
        try:
            outcome = handler(job, lease.heartbeat)
        except (RunnerConnectionLost, DBAPIError):
            raise
        except Exception:
            # Never persist raw handler input or exception messages.
            outcome = JobOutcome(
                status="failed", result_status="none",
                error_code="SYNTHETIC_FAILURE", report=ImportReport(),
            )
        return lease.finish(outcome)
