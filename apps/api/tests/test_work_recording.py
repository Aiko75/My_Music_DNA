"""Task 4 integration checks. Writes target synthetic fixtures only."""

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.catalog import service
from src.catalog.errors import CatalogError
from src.catalog.models import Recording, Work
from src.catalog.tables import data_state, provenance, provider_contents, sources
from src.config import Settings, load_settings
from src.database import make_engine
from src.database_session import get_session
from src.main import create_app

pytestmark = pytest.mark.skipif(os.getenv("MMD_TEST_DB") != "1", reason="Requires isolated synthetic PostgreSQL")
ARTIST = "30000000-0000-4000-8000-000000000001"
WORK = "10000000-0000-4000-8000-000000000001"
RECORDING = UUID("20000000-0000-4000-8000-000000000001")
OTHER_RECORDING = UUID("20000000-0000-4000-8000-000000000002")
CONTENT = UUID("40000000-0000-4000-8000-000000000005")
COLLECTION = UUID("40000000-0000-4000-8000-000000000004")
API = "/api/v1"


@pytest.fixture
def integration_settings():
    url = load_settings().sqlalchemy_url().set(database="music_dna_m1_test")
    return Settings(
        database_url=SecretStr(url.render_as_string(hide_password=False)), log_level="debug",
    )


@pytest.fixture
def engine(integration_settings):
    engine = make_engine(integration_settings.sqlalchemy_url())
    try:
        with engine.connect() as connection:
            assert connection.scalar(select(func.current_database())) == "music_dna_m1_test"
            assert connection.scalar(select(Work.id).where(Work.id == UUID(WORK))) == UUID(WORK)
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def isolated(engine, integration_settings):
    with engine.connect() as connection, connection.begin() as transaction:
        app = create_app(integration_settings)

        def session():
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session

        app.dependency_overrides[get_session] = session
        try:
            with TestClient(app) as client:
                yield client, connection
        finally:
            transaction.rollback()


def version(connection):
    return connection.scalar(select(data_state.c.data_version).where(data_state.c.id == 1))


def error(response, status, code):
    assert response.status_code == status
    public = response.json()["error"]
    assert public["code"] == code
    assert public["requestId"] == response.headers["X-Request-Id"]


def test_manual_work_recording_lifecycle_and_reads(isolated):
    client, connection = isolated
    initial = version(connection)
    work_body = {"title": "  Lifecycle Fixture  ", "original_release_date": "2020-01-02",
                 "credits": [{"artist_id": ARTIST, "role": "composer"}]}
    response = client.post(API + "/import/manual/works", json=work_body)
    assert response.status_code == 201, response.json()
    work = response.json()
    assert work["title"] == "Lifecycle Fixture"
    assert work["review_status"] == "pending" and work["recording_count"] == 0
    assert work["credits"] == [{"artist_id": ARTIST, "role": "composer", "verification_status": "unverified"}]
    path = API + "/import/manual/works/" + work["id"] + "/recordings"
    rec_body = {"title": "Recording Fixture", "duration_ms": 1500, "release_date": "2020-02-01",
                "credits": [{"artist_id": ARTIST, "role": "main_artist"}]}
    response = client.post(path, json=rec_body)
    assert response.status_code == 201, response.json()
    rec = response.json()
    assert rec["work_id"] == work["id"] and rec["credits"][0]["role"] == "main_artist"
    error(client.post(path, json=rec_body), 409, "IDENTITY_CONFIRMATION_REQUIRED")
    assert version(connection) == initial + 2
    assert client.post(path, json={**rec_body, "confirm_distinct": True}).status_code == 201
    work_path = API + "/catalog/works/" + work["id"]
    detail = client.get(work_path).json()
    assert detail["review_status"] == "resolved" and detail["recording_count"] == 2
    listing = client.get(work_path + "/recordings?limit=1").json()
    assert listing["has_more"] and listing["offset"] == 0 and listing["limit"] == 1
    assert client.get(work_path + "/recordings?limit=1&offset=1").json()["items"][0]["id"] != listing["items"][0]["id"]
    assert client.get(API + "/catalog/recordings/" + rec["id"]).json()["id"] == rec["id"]
    assert client.get(API + "/catalog/works", params={"q": "lifecycle fixture"}).json()["items"][0]["id"] == work["id"]
    assert client.get(API + "/catalog/works", params={"q": "%"}).json()["items"] == []
    assert version(connection) == initial + 3


def test_duplicate_work_confirmation_uses_new_id(isolated):
    client, connection = isolated
    before = version(connection)
    url = API + "/import/manual/works"
    first = client.post(url, json={"title": "Distinct Fixture"})
    assert first.status_code == 201
    error(client.post(url, json={"title": " distinct fixture "}), 409, "IDENTITY_CONFIRMATION_REQUIRED")
    second = client.post(url, json={"title": "Distinct Fixture", "confirm_distinct": True})
    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]
    assert version(connection) == before + 2


def test_patch_provenance_noop_and_rollback(isolated, monkeypatch):
    client, connection = isolated
    start = version(connection)
    create = client.post(API + "/import/manual/works", json={"title": "Evidence Fixture", "description": "first"})
    key = UUID(create.json()["id"])
    path = API + "/catalog/works/" + str(key)

    def evidence():
        return connection.execute(
            select(provenance.c.field_name, provenance.c.verification_status, sources.c.source_type)
            .join(sources, sources.c.id == provenance.c.metadata_source_id)
            .where(provenance.c.work_id == key).order_by(provenance.c.field_name)
        ).all()

    expected = [("description", "unverified", "manual"), ("title", "unverified", "manual")]
    assert evidence() == expected
    assert client.patch(path, json={}).json() == create.json()
    assert client.patch(path, json={"description": "first"}).status_code == 200
    assert version(connection) == start + 1
    patched = client.patch(path, json={"description": None, "title": "Evidence Fixture Updated"})
    assert patched.status_code == 200
    assert patched.json()["description"] is None and patched.json()["review_status"] == "pending"
    assert evidence() == [("title", "unverified", "manual")]
    assert version(connection) == start + 2
    original_bump = service.bump_version

    def fail_after_bump(session):
        original_bump(session)
        raise RuntimeError("synthetic-private-failure")

    monkeypatch.setattr(service, "bump_version", fail_after_bump)
    error(client.patch(path, json={"title": "Rolled back", "description": "rolled back"}), 500, "INTERNAL_ERROR")
    assert client.get(path).json() == patched.json()
    assert evidence() == [("title", "unverified", "manual")]
    assert version(connection) == start + 2


def test_existing_work_review_not_inferred_from_pending(isolated):
    client, _ = isolated
    key = "10000000-0000-4000-8000-000000000003"
    path = API + "/catalog/works/" + key
    before = client.get(path).json()
    response = client.post(API + "/import/manual/works/" + key + "/recordings", json={"title": "Fixture"})
    assert response.status_code == 201
    after = client.get(path).json()
    assert after["review_status"] == before["review_status"]
    assert after["recording_count"] == 1


def test_validation_and_privacy(isolated, capsys):
    client, connection = isolated
    before = version(connection)
    create = API + "/import/manual/works"
    for data in [
        {"title": None}, {"title": " "},
        {"title": "valid", "credits": [{"artist_id": ARTIST, "role": "private-role"}]},
        {"title": "valid", "credits": [{"artist_id": str(uuid4()), "role": "composer"}]},
        {"title": "valid", "credits": [{"artist_id": ARTIST, "role": "composer"}] * 2},
    ]:
        error(client.post(create, json=data), 400, "INVALID_INPUT")
    path = API + "/catalog/recordings/" + str(RECORDING)
    error(client.patch(path, json={"work_id": WORK}), 400, "INVALID_INPUT")
    error(client.patch(path, json={"duration_ms": 0}), 400, "INVALID_INPUT")
    error(client.patch(API + "/catalog/works/" + WORK, json={"title": None}), 400, "INVALID_INPUT")
    error(client.get(API + "/catalog/works?limit=101"), 400, "INVALID_INPUT")
    error(client.get(API + "/catalog/works/" + str(uuid4())), 404, "NOT_FOUND")
    error(client.get(API + "/catalog/works/private-path"), 400, "INVALID_INPUT")
    client.get(API + "/catalog/works?q=private-search")
    assert version(connection) == before
    output = capsys.readouterr().out
    assert all(marker not in output for marker in ("private-role", "private-path", "private-search"))
    assert "/catalog/works/{work_id}" in output


def test_nul_text_is_rejected_before_reaching_postgresql(isolated):
    client, connection = isolated
    before = version(connection)
    invalid = "synthetic\x00input"
    cases = [
        ("POST", API + "/import/manual/works", {"title": invalid}),
        ("POST", API + "/import/manual/works", {"title": "NUL fixture", "description": invalid}),
        ("PATCH", API + "/catalog/works/" + WORK, {"description": invalid}),
        ("PATCH", API + "/catalog/recordings/" + str(RECORDING), {"version_label": invalid}),
    ]
    for method, path, payload in cases:
        error(client.request(method, path, json=payload), 400, "INVALID_INPUT")
    error(client.get(API + "/catalog/works", params={"q": invalid}), 400, "INVALID_INPUT")
    assert version(connection) == before


def test_recording_patch_clears_evidence_and_preserves_parent(isolated):
    client, connection = isolated
    initial = version(connection)
    key = "20000000-0000-4000-8000-000000000001"
    path = API + "/catalog/recordings/" + key
    row = client.get(path).json()
    response = client.patch(path, json={"duration_ms": None, "version_label": "Revision"})
    assert response.status_code == 200
    assert response.json()["duration_ms"] is None
    assert response.json()["work_id"] == row["work_id"]
    fields = connection.scalars(select(provenance.c.field_name).where(provenance.c.recording_id == UUID(key))).all()
    assert "duration_ms" not in fields and "version_label" in fields
    assert version(connection) == initial + 1


def test_resolve_unlink_and_conflict(isolated):
    _, connection = isolated
    initial = version(connection)
    with Session(connection, join_transaction_mode="create_savepoint") as session:
        service.change_mapping(session, CONTENT, RECORDING)
        service.change_mapping(session, CONTENT, RECORDING)
        for key, recording in [(CONTENT, OTHER_RECORDING), (COLLECTION, RECORDING)]:
            with pytest.raises(CatalogError, match="CONFLICT"):
                service.change_mapping(session, key, recording)
    row = connection.execute(select(provider_contents).where(provider_contents.c.id == CONTENT)).mappings().one()
    assert (row["recording_id"], row["content_kind"], row["resolution_status"], row["review_status"]) == (
        RECORDING, "single_recording", "resolved", "resolved",
    )
    assert row["metadata_source_id"] is not None
    assert version(connection) == initial + 1
    with Session(connection, join_transaction_mode="create_savepoint") as session:
        service.change_mapping(session, CONTENT, None)
    row = connection.execute(select(provider_contents).where(provider_contents.c.id == CONTENT)).mappings().one()
    assert (row["recording_id"], row["resolution_status"], row["review_status"], row["metadata_source_id"]) == (
        None, "unresolved", "pending", None,
    )
    assert version(connection) == initial + 2


@pytest.mark.skipif(os.getenv("MMD_TEST_COMMITS") != "1", reason="Opt in to two committed synthetic records")
def test_concurrent_commits_increment_twice(engine):
    prefix = "MMD INT03 " + str(uuid4())
    with engine.connect() as connection:
        before = version(connection)
    barrier = Barrier(2)

    def create(n):
        with Session(engine) as session:
            barrier.wait(timeout=5)
            return service.create_work(session, {"title": f"{prefix} {n}"}, [], False).id

    with ThreadPoolExecutor(max_workers=2) as pool:
        ids = list(pool.map(create, (1, 2)))
    with engine.connect() as connection:
        assert version(connection) == before + 2
        assert set(connection.scalars(select(Work.id).where(Work.id.in_(ids)))) == set(ids)
