from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator
from sqlalchemy.exc import OperationalError

from src import main
from src.config import Settings
from src.database import DatabaseProbe


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1)

    @field_validator("title", mode="before")
    @classmethod
    def trim_title(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class FakeDatabase:
    reachable = True
    checks = 0
    disposed = False

    def connect(self):
        self.checks += 1
        if not self.reachable:
            raise OperationalError(None, None, Exception("private-db-marker"))
        return self

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def scalar(self, _statement):
        return 1

    def dispose(self):
        self.disposed = True


def settings():
    return Settings(
        _env_file=None,
        database_url=SecretStr(
            "postgresql://music_dna_runtime:fixture@127.0.0.1:5433/music_dna_m1_test?schema=public"
        ),
        log_level="debug",
    )


@pytest.fixture
def client(monkeypatch):
    db = FakeDatabase()
    monkeypatch.setattr(main, "make_engine", lambda _url: db)
    app = main.create_app(settings())

    @app.post("/fixture")
    def validate(body: Input):
        return body

    @app.get("/fixture/{item_id}")
    def fixture_error(item_id: str):
        raise RuntimeError(f"private-exception-{item_id}")

    @app.post("/db-error")
    def database_failure(body: Input):
        raise OperationalError("private-sql", {"title": body.title}, Exception("private-db"))

    with TestClient(app) as client:
        yield client, db
    assert db.disposed


def test_root_and_validation(client):
    http, _ = client
    assert http.get("/").json() == {"service": "my-music-dna-api", "status": "ok"}
    assert http.post("/fixture", json={"title": "  Fixture "}).json() == {"title": "Fixture"}


@pytest.mark.parametrize("data", [{}, {"title": 1}, {"title": " "}, {"title": "ok", "extra": "private-input"}])
def test_invalid_input(client, data):
    response = client[0].post("/fixture", json=data)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_INPUT"
    assert "private-input" not in response.text


def test_malformed_json(client):
    response = client[0].post("/fixture", content=b'{"title":private-fragment', headers={"Content-Type": "application/json"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_JSON"
    assert "private-fragment" not in response.text


def test_chunked_oversized_body(client):
    response = client[0].post("/fixture", content=iter([b"x" * 65536, b"y" * 65536]))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_http_errors_and_log_privacy(client, capsys):
    http, _ = client
    for path, status, code in [("/missing", 404, "NOT_FOUND"), ("/fixture/private-item", 500, "INTERNAL_ERROR")]:
        response = http.get(path + "?secret=private-query", headers={"X-Request-Id": "private-client-id"})
        error = response.json()["error"]
        assert response.status_code == status and error["code"] == code
        assert error["requestId"] == response.headers["x-request-id"] != "private-client-id"
        assert "private-item" not in response.text
    log = capsys.readouterr().out
    assert "/fixture/{item_id}" in log
    assert response.headers["x-request-id"] in log
    assert all(marker not in log for marker in ("private-item", "private-query", "private-client-id"))


def test_health_and_recovery(client):
    http, db = client
    count = db.checks
    assert http.get("/health/live").status_code == 200
    assert db.checks == count
    assert http.get("/health/ready").status_code == 200
    db.reachable = False
    failed = http.get("/health/ready")
    assert failed.status_code == 503
    assert failed.headers["cache-control"] == "no-store"
    assert failed.json() == {"status": "not_ready", "database": "unavailable"}
    assert http.get("/health/live").status_code == 200
    db.reachable = True
    assert http.get("/health/ready").status_code == 200


def test_db_error_privacy(client, capsys):
    response = client[0].post("/db-error?q=private-query", json={"title": "private-body"},
                              headers={"Authorization": "Bearer private-token"})
    assert response.status_code == 503
    captured = capsys.readouterr()
    assert "http.request.completed" in captured.out
    assert "private-" not in captured.out + captured.err + response.text + str(response.headers)


def test_startup_and_runner_privacy(monkeypatch, capsys):
    from src import __main__ as api
    from src.jobs import __main__ as runner

    def invalid():
        raise RuntimeError("private-config")

    def failed(_url):
        raise OperationalError("private-sql", {}, Exception("private-db"))

    monkeypatch.setattr(api, "load_settings", invalid)
    monkeypatch.setattr(runner, "load_settings", settings)
    monkeypatch.setattr(runner, "run_once", failed)
    assert api.main() == runner.main() == 1
    captured = capsys.readouterr()
    assert "api.config_invalid" in captured.err and "runner.attempt_failed" in captured.out
    assert "private-" not in captured.out + captured.err


def test_docs_host_characterization(client):
    # Current M1 exposure. Change to rejection when Host validation is enabled.
    response = client[0].get("/docs", headers={"Host": "example.invalid"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")


def test_local_browser_surface(client):
    http, _ = client
    headers = {"Origin": "https://example.invalid"}
    response = http.get("/docs", headers=headers)
    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
    preflight = http.options("/fixture", headers={
        **headers, "Access-Control-Request-Method": "POST",
    })
    assert preflight.status_code == 405
    assert "access-control-allow-origin" not in preflight.headers


def test_probe_fails_fast_while_another_probe_is_pending():
    entered, release = Event(), Event()

    class SlowDatabase(FakeDatabase):
        def scalar(self, statement):
            entered.set()
            assert release.wait(3)
            return super().scalar(statement)

    db = SlowDatabase()
    probe = DatabaseProbe(db)
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(probe.reachable)
        try:
            assert entered.wait(3)
            assert not probe.reachable()
            assert db.checks == 1
        finally:
            release.set()
        assert pending.result(timeout=3)


def test_invalid_config_hides_input():
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None, database_url="private-invalid-url", api_port="3001.0")
    assert "private-invalid-url" not in str(error.value)
