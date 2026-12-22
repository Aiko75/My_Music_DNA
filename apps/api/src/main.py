from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import DBAPIError, IntegrityError, TimeoutError as PoolTimeout
from sqlalchemy.orm import sessionmaker
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from .catalog.errors import PUBLIC_ERRORS, CatalogError
from .catalog.routes import router as catalog_router
from .config import Settings, load_settings
from .database import DatabaseProbe, make_engine
from .http import RequestMiddleware, error_response, log_event, validation_response
from .manual_import.routes import router as manual_router


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine = make_engine(config.sqlalchemy_url())
        probe = DatabaseProbe(engine)
        try:
            if not await run_in_threadpool(probe.reachable):
                log_event(config.log_level, "error", "api.database_check_failed")
                raise RuntimeError("Database startup check failed.")
            app.state.database_probe = probe
            app.state.sessions = sessionmaker(engine)
            yield
        finally:
            await run_in_threadpool(engine.dispose)

    app = FastAPI(title="My Music DNA", lifespan=lifespan)
    app.add_middleware(RequestMiddleware, minimum_level=config.log_level)
    app.include_router(catalog_router, prefix="/api/v1")
    app.include_router(manual_router, prefix="/api/v1")

    @app.exception_handler(CatalogError)
    async def catalog_error(request: Request, error: CatalogError) -> JSONResponse:
        status, message = PUBLIC_ERRORS[error.code]
        return error_response(request.scope, status, (error.code, message))

    @app.exception_handler(PoolTimeout)
    @app.exception_handler(DBAPIError)
    async def database_error(request: Request, error: PoolTimeout | DBAPIError) -> JSONResponse:
        state = getattr(getattr(error, "orig", None), "sqlstate", "") or ""
        if isinstance(error, IntegrityError):
            code = "CONFLICT"
        elif isinstance(error, PoolTimeout) or state.startswith("08") or state in {
            "", "57014", "55P03", "57P01", "57P02", "57P03",
        }:
            code = "SERVICE_UNAVAILABLE"
        elif state in {"40001", "40P01"}:
            code = "CONFLICT"
        else:
            return error_response(request.scope, 500)
        status, message = PUBLIC_ERRORS[code]
        return error_response(request.scope, status, (code, message))

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, error: RequestValidationError) -> JSONResponse:
        malformed_json = any(item["type"] == "json_invalid" for item in error.errors())
        return validation_response(request, malformed_json=malformed_json)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, error: HTTPException) -> JSONResponse:
        # Only retain the protocol header used by method-not-allowed responses.
        allow = (error.headers or {}).get("Allow")
        headers = {"Allow": allow} if allow is not None else None
        return error_response(request.scope, error.status_code, headers=headers)

    @app.get("/")
    def root() -> dict[str, str]:
        return {"service": "my-music-dna-api", "status": "ok"}

    @app.get("/health/live")
    def live() -> JSONResponse:
        return JSONResponse({"status": "ok"}, headers={"Cache-Control": "no-store"})

    @app.get("/health/ready")
    def ready(request: Request) -> JSONResponse:
        ready_now = request.app.state.database_probe.reachable()
        return JSONResponse(
            {"status": "ready" if ready_now else "not_ready",
             "database": "reachable" if ready_now else "unavailable"},
            status_code=200 if ready_now else 503,
            headers={"Cache-Control": "no-store"},
        )

    return app
