from uuid import UUID, uuid4

from pydantic import ValidationError
from sqlalchemy import func, insert, select, update
from sqlalchemy.orm import Session

from .schemas import ImportReport, JobOutcome, JobSnapshot, SYNTHETIC_SOURCE
from .tables import import_jobs, jobs


class JobError(Exception):
    """An internal Job failure with a stable code and no raw payload."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _synthetic_jobs():
    return jobs.join(import_jobs, jobs.c.id == import_jobs.c.job_id)


def _state_for_update(session: Session, job_id: UUID) -> str:
    status = session.scalar(
        select(jobs.c.status).select_from(_synthetic_jobs())
        .where(jobs.c.id == job_id, import_jobs.c.source == SYNTHETIC_SOURCE)
        .with_for_update(of=jobs)
    )
    if status is None:
        raise JobError("NOT_FOUND")
    return status


def _snapshot(session: Session, job_id: UUID) -> JobSnapshot:
    job_fields = [
        jobs.c[name] for name in JobSnapshot.model_fields if name != "report"
    ]
    report_fields = [import_jobs.c[name] for name in ImportReport.model_fields]
    row = session.execute(
        select(*job_fields, *report_fields).select_from(_synthetic_jobs())
        .where(jobs.c.id == job_id, import_jobs.c.source == SYNTHETIC_SOURCE)
    ).mappings().one_or_none()
    if row is None:
        raise JobError("NOT_FOUND")
    try:
        return JobSnapshot.model_validate({
            **{column.name: row[column.name] for column in job_fields},
            "report": {column.name: row[column.name] for column in report_fields},
        })
    except ValidationError:
        raise JobError("INVALID_STORED_REPORT") from None


def _insert_pending(session: Session, retry_of_job_id: UUID | None = None) -> JobSnapshot:
    job_id = uuid4()
    session.execute(insert(jobs).values(
        id=job_id, type="import", status="pending", retry_of_job_id=retry_of_job_id,
    ))
    session.execute(insert(import_jobs).values(job_id=job_id, source=SYNTHETIC_SOURCE))
    return _snapshot(session, job_id)


def create_job(session: Session) -> JobSnapshot:
    with session.begin():
        return _insert_pending(session)


def poll_job(session: Session, job_id: UUID) -> JobSnapshot:
    with session.begin():
        return _snapshot(session, job_id)


def retry_job(session: Session, job_id: UUID) -> JobSnapshot:
    with session.begin():
        # The parent row lock covers both the lookup and any insert.
        if _state_for_update(session, job_id) != "failed":
            raise JobError("CONFLICT")
        existing = session.scalar(
            select(jobs.c.id).select_from(_synthetic_jobs())
            .where(jobs.c.retry_of_job_id == job_id, import_jobs.c.source == SYNTHETIC_SOURCE)
            .order_by(jobs.c.created_at, jobs.c.id).limit(1)
        )
        if existing is not None:
            return _snapshot(session, existing)
        return _insert_pending(session, retry_of_job_id=job_id)


def _start_locked(session: Session, job_id: UUID) -> JobSnapshot:
    if _state_for_update(session, job_id) != "pending":
        raise JobError("CONFLICT")
    session.execute(update(jobs).where(jobs.c.id == job_id).values(
        status="running", started_at=func.statement_timestamp(), heartbeat_at=func.statement_timestamp(),
    ))
    return _snapshot(session, job_id)


def start_job(session: Session, job_id: UUID) -> JobSnapshot:
    """Lifecycle primitive. The runner must hold the global lock before calling it."""
    with session.begin():
        return _start_locked(session, job_id)


def heartbeat_job(session: Session, job_id: UUID) -> JobSnapshot:
    with session.begin():
        if _state_for_update(session, job_id) != "running":
            raise JobError("CONFLICT")
        session.execute(update(jobs).where(jobs.c.id == job_id).values(heartbeat_at=func.statement_timestamp()))
        return _snapshot(session, job_id)


def finish_job(session: Session, job_id: UUID, outcome: JobOutcome) -> JobSnapshot:
    # Revalidate nested data before writing, including mutated error summary dictionaries.
    try:
        outcome = JobOutcome.model_validate(outcome.model_dump())
    except ValidationError:
        raise JobError("INVALID_REPORT") from None
    with session.begin():
        if _state_for_update(session, job_id) != "running":
            raise JobError("CONFLICT")
        session.execute(update(import_jobs).where(import_jobs.c.job_id == job_id).values(
            **outcome.report.model_dump(),
        ))
        session.execute(update(jobs).where(jobs.c.id == job_id).values(
            status=outcome.status, result_status=outcome.result_status,
            error_code=outcome.error_code, error_message=None, finished_at=func.statement_timestamp(),
        ))
        return _snapshot(session, job_id)
