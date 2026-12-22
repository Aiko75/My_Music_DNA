"""Task 5.3 integration checks on PostgreSQL with synthetic Jobs."""

import json
import os
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Event
from time import monotonic, sleep
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4

import pytest
import uvicorn
from pydantic import SecretStr
from sqlalchemy import func, insert, select, text, update
from sqlalchemy.orm import Session

from src.catalog.tables import data_state
from src.config import Settings, load_settings
from src.database import make_engine
from src.jobs import runner, service
from src.jobs.audit import Finding, inspect_jobs
from src.jobs.schemas import ImportReport, JobOutcome, SYNTHETIC_SOURCE
from src.jobs.tables import import_jobs, jobs
from src.main import create_app

pytestmark = pytest.mark.skipif(os.getenv("MMD_TEST_DB") != "1", reason="Requires isolated synthetic PostgreSQL")


@pytest.fixture
def database():
    url = load_settings().sqlalchemy_url().set(database="music_dna_m1_test")
    engine = make_engine(url)
    try:
        with engine.connect() as connection:
            assert connection.scalar(select(func.current_database())) == "music_dna_m1_test"
            assert connection.scalar(select(func.current_user())) == "music_dna_runtime"
        yield engine, url
    finally:
        engine.dispose()


def test_audit_clean_snapshot_enforces_read_only_transaction(database):
    engine, _ = database
    with engine.begin() as connection:
        connection.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"))
        assert connection.scalar(text("SHOW transaction_read_only")) == "on"
        assert inspect_jobs(connection) == []


def test_audit_reports_anomalies_without_repairing_or_echoing_payload(database):
    engine, _ = database
    now = datetime.now(UTC)
    missing, stale, absent, invalid = [uuid4() for _ in range(4)]
    with engine.connect() as connection, connection.begin() as transaction:
        try:
            for job_id, heartbeat in (
                (missing, now + timedelta(minutes=5)),
                (stale, now - timedelta(minutes=2)),
                (absent, None),
                (invalid, now - timedelta(minutes=10)),
            ):
                connection.execute(insert(jobs).values(
                    id=job_id, type="import", status="running", started_at=now - timedelta(minutes=5),
                    heartbeat_at=heartbeat,
                ))
            for job_id, summary in ((stale, {"private-audit-marker": 0}), (absent, None), (invalid, None)):
                connection.execute(insert(import_jobs).values(
                    job_id=job_id, source=SYNTHETIC_SOURCE, error_summary=summary,
                ))
            before = connection.execute(
                select(jobs.c.id, jobs.c.status, jobs.c.heartbeat_at)
                .where(jobs.c.id.in_([missing, stale, absent, invalid])).order_by(jobs.c.id)
            ).all()
            assert set(inspect_jobs(connection)) == {
                Finding("MISSING_IMPORT_SUBTYPE", missing), Finding("INVALID_HEARTBEAT", missing),
                Finding("STALE_HEARTBEAT", stale), Finding("INVALID_IMPORT_REPORT", stale),
                Finding("MISSING_HEARTBEAT", absent), Finding("INVALID_HEARTBEAT", invalid),
                Finding("MULTIPLE_RUNNING_IMPORTS"),
            }
            assert connection.execute(
                select(jobs.c.id, jobs.c.status, jobs.c.heartbeat_at)
                .where(jobs.c.id.in_([missing, stale, absent, invalid])).order_by(jobs.c.id)
            ).all() == before
        finally:
            transaction.rollback()


def get_json(port, path):
    begin = monotonic()
    with urlopen(f"http://127.0.0.1:{port}{path}", timeout=4) as response:
        return response.status, json.load(response), round((monotonic() - begin) * 1000, 2)


def test_recovery_of_invalid_heartbeat_unblocks_pending_job(database):
    engine, _ = database
    with engine.connect() as connection, connection.begin() as transaction:
        try:
            assert connection.scalar(select(func.pg_try_advisory_lock(*runner.HEAVY_JOB_LOCK)))
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                old = service.create_job(session)
                service.start_job(session, old.id)
                pending = service.create_job(session)
            connection.execute(update(jobs).where(jobs.c.id == old.id).values(
                heartbeat_at=func.statement_timestamp() + timedelta(days=1),
            ))
            lease = runner.RunnerLease(connection)
            assert lease.recover() == (old.id,)
            assert lease.claim().id == pending.id
            assert lease.finish(JobOutcome(
                status="completed", result_status="success", report=ImportReport(),
            )).status == "completed"
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                result = service.poll_job(session, old.id)
            assert result.status == "failed" and result.error_code == "RUNNER_INTERRUPTED"
            assert result.report == old.report
        finally:
            connection.execute(select(func.pg_advisory_unlock(*runner.HEAVY_JOB_LOCK)))
            transaction.rollback()


def test_future_start_blocks_queue_with_explicit_diagnostic(database, monkeypatch, capsys):
    from src.jobs import __main__ as cli

    engine, _ = database
    with engine.connect() as connection, connection.begin() as transaction:
        try:
            assert connection.scalar(select(func.pg_try_advisory_lock(*runner.HEAVY_JOB_LOCK)))
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                old = service.create_job(session)
                service.start_job(session, old.id)
                pending = service.create_job(session)
            future = func.statement_timestamp() + timedelta(days=1)
            connection.execute(update(jobs).where(jobs.c.id == old.id).values(
                started_at=future, heartbeat_at=future,
            ))

            @contextmanager
            def use_test_lease(_url):
                yield runner.RunnerLease(connection)

            monkeypatch.setattr(runner, "take_lease", use_test_lease)
            assert cli.main() == 1
            event = json.loads(capsys.readouterr().out)
            assert event["event"] == "runner.queue_blocked"
            assert event["errorCode"] == "RUNNER_BLOCKED_BY_RUNNING_JOB"
            assert event["jobId"] == str(old.id)
            with Session(connection, join_transaction_mode="create_savepoint") as session:
                assert service.poll_job(session, old.id).status == "running"
                assert service.poll_job(session, pending.id).status == "pending"
        finally:
            connection.execute(select(func.pg_advisory_unlock(*runner.HEAVY_JOB_LOCK)))
            transaction.rollback()


@pytest.mark.skipif(os.getenv("MMD_TEST_RUNNER_COMMITS") != "1", reason="Opt in to a committed synthetic Job")
def test_api_health_responds_while_runner_holds_heavy_job(database):
    engine, url = database
    with engine.connect() as connection:
        active = connection.scalar(
            select(func.count()).select_from(jobs.join(import_jobs, jobs.c.id == import_jobs.c.job_id))
            .where(jobs.c.status.in_(["pending", "running"]), import_jobs.c.source == SYNTHETIC_SOURCE)
        )
        assert active == 0, "Refusing to claim previously queued synthetic Jobs."
        assert connection.scalar(select(func.count()).select_from(jobs).where(jobs.c.status == "running")) == 0
        before = connection.scalar(select(data_state.c.data_version))

    settings = Settings(database_url=SecretStr(url.render_as_string(hide_password=False)))
    server = uvicorn.Server(uvicorn.Config(
        create_app(settings), host="127.0.0.1", port=0, access_log=False, timeout_graceful_shutdown=5,
    ))
    entered, release = Event(), Event()
    with socket.socket() as listener, ThreadPoolExecutor(max_workers=2) as pool:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        serving = pool.submit(server.run, sockets=[listener])
        attempt = None
        try:
            deadline = monotonic() + 8
            while True:
                try:
                    assert get_json(port, "/health/ready")[0] == 200
                    break
                except URLError:
                    if serving.done() or monotonic() >= deadline:
                        raise
                    sleep(0.05)

            with Session(engine) as session:
                job = service.create_job(session)

            def busy(claimed, heartbeat):
                assert claimed.id == job.id
                heartbeat()
                entered.set()
                if not release.wait(timeout=12):
                    raise RuntimeError("synthetic handler timed out")
                return JobOutcome(status="completed", result_status="success", report=ImportReport(total_records=0))

            attempt = pool.submit(runner.run_once, url, busy)
            assert entered.wait(timeout=6)
            observed = {}
            for path in ("/", "/health/live", "/health/ready"):
                status, _, elapsed_ms = get_json(port, path)
                assert status == 200
                assert not attempt.done()
                observed[path] = elapsed_ms
            with Session(engine) as session:
                assert service.poll_job(session, job.id).status == "running"
            print("INT-08 localhost latency ms while Job running:", json.dumps(observed))
        finally:
            release.set()
            server.should_exit = True
            serving.result(timeout=8)
        assert attempt is not None and attempt.result(timeout=8).status == "completed"
        with engine.connect() as connection:
            assert connection.scalar(select(data_state.c.data_version)) == before
