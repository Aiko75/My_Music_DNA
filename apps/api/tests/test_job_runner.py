"""INT-05 uses independent PostgreSQL sessions and commits only synthetic Jobs."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Barrier, Event

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from src.catalog.tables import data_state
from src.config import load_settings
from src.database import make_engine
from src.jobs import runner, service
from src.jobs.schemas import ImportReport, JobOutcome, SYNTHETIC_SOURCE
from src.jobs.tables import import_jobs, jobs

pytestmark = pytest.mark.skipif(
    os.getenv("MMD_TEST_DB") != "1" or os.getenv("MMD_TEST_RUNNER_COMMITS") != "1",
    reason="Opt in to committed synthetic Jobs on isolated PostgreSQL",
)

SUCCESS = JobOutcome(status="completed", result_status="success", report=ImportReport(total_records=0))


@pytest.fixture
def queue():
    url = load_settings().sqlalchemy_url().set(database="music_dna_m1_test")
    engine = make_engine(url)
    try:
        with engine.connect() as connection:
            assert connection.scalar(select(func.current_database())) == "music_dna_m1_test"
            assert connection.scalar(select(func.current_user())) == "music_dna_runtime"
            active = connection.scalar(
                select(func.count()).select_from(jobs.join(import_jobs, jobs.c.id == import_jobs.c.job_id))
                .where(jobs.c.status.in_(["pending", "running"]), import_jobs.c.source == SYNTHETIC_SOURCE)
            )
            assert active == 0, "Refusing to claim previously queued synthetic Jobs."
            assert connection.scalar(select(func.count()).select_from(jobs).where(jobs.c.status == "running")) == 0
            before = connection.scalar(select(data_state.c.data_version))
        yield engine, url
        with engine.connect() as connection:
            assert connection.scalar(select(data_state.c.data_version)) == before
    finally:
        engine.dispose()


def enqueue(engine):
    with Session(engine) as session:
        return service.create_job(session)


def poll(engine, job_id):
    with Session(engine) as session:
        return service.poll_job(session, job_id)


def test_exclusive_claim_with_one_and_two_pending_jobs(queue):
    engine, url = queue
    first = enqueue(engine)
    entered = Event()
    release = Event()

    def hold(job, heartbeat):
        assert job.id == first.id
        heartbeat()
        entered.set()
        if not release.wait(timeout=10):
            raise RuntimeError("synthetic handler was not released")
        return SUCCESS

    def must_not_run(_job, _heartbeat):
        pytest.fail("A competing runner started a handler.")

    with ThreadPoolExecutor(max_workers=2) as pool:
        owner = pool.submit(runner.run_once, url, hold)
        try:
            assert entered.wait(timeout=8)
            assert pool.submit(runner.run_once, url, must_not_run).result(timeout=5) is None
            second = enqueue(engine)
            assert pool.submit(runner.run_once, url, must_not_run).result(timeout=5) is None
            observed = poll(engine, first.id)
            assert observed.status == "running" and observed.heartbeat_at is not None
            assert poll(engine, second.id).status == "pending"
        finally:
            release.set()
        assert owner.result(timeout=8).status == "completed"
    result = runner.run_once(url)
    assert result.id == second.id and result.status == "completed"


def test_physical_disconnect_blocks_stale_writes_and_allows_recovery(queue):
    engine, url = queue
    original = enqueue(engine)
    with runner.take_lease(url) as old:
        assert old is not None
        assert old.claim().id == original.id
        old.heartbeat()
        # invalidate() physically closes the underlying psycopg connection.
        old._connection.invalidate()
        with pytest.raises(runner.RunnerConnectionLost):
            old.heartbeat()
        with pytest.raises(runner.RunnerConnectionLost):
            old.finish(SUCCESS)

        with runner.take_lease(url) as successor:
            assert successor is not None
            assert successor.recover() == ()
            assert successor.claim() is None
        assert poll(engine, original.id).status == "running"

        # Advance only this synthetic fixture's heartbeat age, without a long sleep.
        with engine.begin() as connection:
            connection.execute(update(jobs).where(jobs.c.id == original.id).values(
                heartbeat_at=datetime(2020, 1, 1, tzinfo=UTC),
            ))
        with runner.take_lease(url) as successor:
            assert successor is not None
            assert successor.recover() == (original.id,)
            assert successor.recover() == ()
            failed = poll(engine, original.id)
            assert failed.status == "failed" and failed.error_code == "RUNNER_INTERRUPTED"
            assert failed.report == original.report
            barrier = Barrier(2)

            def request_retry():
                with Session(engine) as session:
                    barrier.wait(timeout=5)
                    return service.retry_job(session, original.id)

            with ThreadPoolExecutor(max_workers=2) as pool:
                first = pool.submit(request_retry)
                second = pool.submit(request_retry)
                retry = first.result(timeout=8)
                assert second.result(timeout=8).id == retry.id
            with engine.connect() as connection:
                assert connection.scalar(select(func.count()).select_from(jobs).where(
                    jobs.c.retry_of_job_id == original.id,
                )) == 1
            assert retry.retry_of_job_id == original.id and retry.id != original.id
            assert successor.claim().id == retry.id
            with pytest.raises(runner.RunnerConnectionLost):
                old.finish(SUCCESS)
            assert successor.finish(SUCCESS).status == "completed"
        assert poll(engine, original.id) == failed
        with Session(engine) as session:
            assert service.retry_job(session, original.id).id == retry.id


def test_handler_failure_is_terminal_and_sanitized(queue):
    engine, url = queue
    job = enqueue(engine)

    def fail(_job, heartbeat):
        heartbeat()
        raise ValueError("private-handler-payload")

    outcome = runner.run_once(url, fail)
    assert outcome.id == job.id and outcome.status == "failed"
    assert outcome.error_code == "SYNTHETIC_FAILURE"
    assert "private-handler-payload" not in outcome.model_dump_json()
    assert runner.run_once(url) is None
