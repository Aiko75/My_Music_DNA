"""Task 5.1 integration checks. All synthetic mutations roll back."""

import os
from datetime import UTC, datetime
from uuid import UUID

import pytest
from pydantic import ValidationError
from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session

from src.catalog.tables import data_state
from src.config import load_settings
from src.database import make_engine
from src.jobs import service
from src.jobs.schemas import ImportReport, JobOutcome, SYNTHETIC_SOURCE
from src.jobs.tables import import_jobs, jobs

postgres = pytest.mark.skipif(os.getenv("MMD_TEST_DB") != "1", reason="Requires isolated synthetic PostgreSQL")


@pytest.fixture
def isolated():
    url = load_settings().sqlalchemy_url().set(database="music_dna_m1_test")
    engine = make_engine(url)
    try:
        with engine.connect() as connection, connection.begin() as transaction:
            assert connection.scalar(select(func.current_database())) == "music_dna_m1_test"
            assert connection.scalar(select(func.current_user())) == "music_dna_runtime"
            try:
                with Session(connection, join_transaction_mode="create_savepoint") as session:
                    yield session, connection
            finally:
                transaction.rollback()
    finally:
        engine.dispose()


def version(connection):
    return connection.scalar(select(data_state.c.data_version).where(data_state.c.id == 1))


def failure() -> JobOutcome:
    return JobOutcome(
        status="failed", result_status="none", error_code="SYNTHETIC_FAILURE",
        report=ImportReport(total_records=1, processed_count=1, failed_count=1,
                            error_summary={"SIMULATED_FAILURE": 1}),
    )


@pytest.mark.parametrize("data", [
    {"processed_count": -1},
    {"processed_count": True},
    {"total_records": 0, "processed_count": 1, "failed_count": 1},
    {"processed_count": 1},
    {"processed_count": 1, "imported_count": 1},
    {"error_summary": {"INVALID_FIXTURE": 1}},
    {"error_summary": {"private-payload": 1}},
    {"file_reference": "private-reference"},
])
def test_report_validation_rejects_invalid_or_private_input(data):
    with pytest.raises(ValidationError) as caught:
        ImportReport.model_validate(data)
    # Pydantic can put arbitrary dictionary keys in error locations; callers
    # must never expose the raw ValidationError.
    assert caught.value.error_count() > 0


@postgres
def test_job_lifecycle_retry_preserves_report_and_catalog_version(isolated):
    session, connection = isolated
    baseline_version = version(connection)
    new = service.create_job(session)
    assert new.status == "pending" and new.report == ImportReport()
    row = connection.execute(
        select(jobs.c.id, import_jobs.c.source)
        .join(import_jobs, jobs.c.id == import_jobs.c.job_id)
        .where(jobs.c.id == new.id)
    ).one()
    assert tuple(row) == (new.id, SYNTHETIC_SOURCE)
    # Force the existing deferred Job/ImportJob checks even though the fixture rolls back.
    connection.execute(text("SET CONSTRAINTS ALL IMMEDIATE"))
    connection.execute(text("SET CONSTRAINTS ALL DEFERRED"))
    assert service.poll_job(session, new.id) == new
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.retry_job(session, new.id)
    running = service.start_job(session, new.id)
    assert running.status == "running" and running.started_at == running.heartbeat_at
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.start_job(session, new.id)
    old_heartbeat = datetime(2026, 1, 1, tzinfo=UTC)
    connection.execute(update(jobs).where(jobs.c.id == new.id).values(heartbeat_at=old_heartbeat))
    assert service.heartbeat_job(session, new.id).heartbeat_at > old_heartbeat
    failed = service.finish_job(session, new.id, failure())
    assert failed.status == "failed" and failed.finished_at >= running.started_at
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.heartbeat_job(session, new.id)
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.finish_job(session, new.id, failure())
    retry = service.retry_job(session, new.id)
    assert retry.id != new.id and retry.retry_of_job_id == new.id and retry.status == "pending"
    assert service.retry_job(session, new.id).id == retry.id
    assert retry.report == ImportReport() and retry.error_code is None
    assert service.poll_job(session, new.id) == failed
    assert version(connection) == baseline_version


@postgres
def test_synthetic_service_does_not_touch_other_source(isolated):
    session, connection = isolated
    seeded_id = UUID("70000000-0000-4000-8000-000000000002")
    expected = connection.execute(select(jobs).where(jobs.c.id == seeded_id)).one()
    for operation in (service.poll_job, service.start_job, service.retry_job):
        with pytest.raises(service.JobError, match="^NOT_FOUND$"):
            operation(session, seeded_id)
    assert connection.execute(select(jobs).where(jobs.c.id == seeded_id)).one() == expected


@postgres
def test_invalid_report_and_private_metadata_never_leak(isolated, capsys):
    session, connection = isolated
    job = service.create_job(session)
    # File fields exist in PostgreSQL, but polling must not select or serialize them.
    connection.execute(text(
        "UPDATE public.import_jobs SET file_reference=:ref WHERE job_id=:job_id"
    ), {"ref": "private-file-marker", "job_id": job.id})
    connection.execute(update(jobs).where(jobs.c.id == job.id).values(error_message="private-error-marker"))
    assert "private-" not in service.poll_job(session, job.id).model_dump_json()
    running = service.start_job(session, job.id)
    outcome = failure()
    outcome.report.error_summary["private-payload"] = 1
    with pytest.raises(service.JobError, match="^INVALID_REPORT$"):
        service.finish_job(session, job.id, outcome)
    assert service.poll_job(session, job.id) == running
    connection.execute(update(import_jobs).where(import_jobs.c.job_id == job.id).values(
        error_summary={"private-payload": 0},
    ))
    with pytest.raises(service.JobError, match="^INVALID_STORED_REPORT$") as error:
        service.poll_job(session, job.id)
    assert "private-" not in str(error.value)
    assert "private-" not in capsys.readouterr().out


@postgres
def test_finish_rolls_back_report_and_status_together(isolated, monkeypatch):
    session, connection = isolated
    job = service.create_job(session)
    running = service.start_job(session, job.id)
    original = service._snapshot

    def interrupted(session, key):
        snapshot = original(session, key)
        if snapshot.status == "failed":
            raise RuntimeError("simulated write interruption")
        return snapshot

    monkeypatch.setattr(service, "_snapshot", interrupted)
    with pytest.raises(RuntimeError, match="simulated write interruption"):
        service.finish_job(session, job.id, failure())
    assert service.poll_job(session, job.id) == running
    report = connection.scalar(select(import_jobs.c.error_summary).where(import_jobs.c.job_id == job.id))
    assert report is None


@postgres
def test_creation_rolls_back_parent_if_subtype_insert_fails(isolated, monkeypatch):
    session, connection = isolated
    count = connection.scalar(select(func.count()).select_from(jobs))
    original = service.insert

    def reject_subtype(table):
        if table is import_jobs:
            raise RuntimeError("simulated subtype write failure")
        return original(table)

    monkeypatch.setattr(service, "insert", reject_subtype)
    with pytest.raises(RuntimeError, match="simulated subtype write failure"):
        service.create_job(session)
    assert connection.scalar(select(func.count()).select_from(jobs)) == count


@postgres
def test_completed_job_report_is_immutable_and_cannot_retry(isolated):
    session, connection = isolated
    before = version(connection)
    job = service.create_job(session)
    service.start_job(session, job.id)
    report = ImportReport(total_records=1, processed_count=1, imported_count=1, resolved_count=1)
    result = service.finish_job(session, job.id, JobOutcome(
        status="completed", result_status="success", report=report,
    ))
    assert result.status == "completed" and result.report == report
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.finish_job(session, job.id, failure())
    with pytest.raises(service.JobError, match="^CONFLICT$"):
        service.retry_job(session, job.id)
    assert service.poll_job(session, job.id) == result
    assert version(connection) == before
