import json
from datetime import UTC, datetime
from time import monotonic
from uuid import uuid4

from fastapi import Request
from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

MAX_BODY_BYTES = 100 * 1024
METHODS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
LEVELS = {"debug": 10, "info": 20, "warn": 30, "error": 40}
ERRORS = {
    400: ("INVALID_REQUEST", "Request is invalid."),
    404: ("NOT_FOUND", "Route not found."),
    405: ("METHOD_NOT_ALLOWED", "Method not allowed."),
    413: ("PAYLOAD_TOO_LARGE", "Request body is too large."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Unsupported request encoding or media type."),
    500: ("INTERNAL_ERROR", "An unexpected error occurred."),
}


def log_event(minimum: str, level: str, event: str, **fields: object) -> None:
    if LEVELS[level] >= LEVELS[minimum]:
        print(json.dumps({
            "timestamp": datetime.now(UTC).isoformat(),
            "level": level,
            "event": event,
            **fields,
        }), flush=True)


def validation_response(request: Request, *, malformed_json: bool) -> JSONResponse:
    code = "INVALID_JSON" if malformed_json else "INVALID_INPUT"
    message = "Request JSON is invalid." if malformed_json else "Request data is invalid."
    return error_response(request.scope, 400, (code, message))


def error_response(
    scope: Scope, status: int, definition: tuple[str, str] | None = None,
    *, headers: dict[str, str] | None = None,
) -> JSONResponse:
    code, message = definition or ERRORS.get(status, ("HTTP_ERROR", "Request failed."))
    return JSONResponse(
        {"error": {"code": code, "message": message, "requestId": scope["state"]["request_id"]}},
        status_code=status,
        headers=headers,
    )


class RequestMiddleware:
    """Limit body memory and log request metadata from an explicit allowlist."""

    def __init__(self, app: ASGIApp, minimum_level: str) -> None:
        self.app = app
        self.minimum_level = minimum_level

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = str(uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        started = monotonic()
        status: int | None = None

        async def send_with_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["X-Request-Id"] = request_id
            await send(message)

        try:
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    return
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > MAX_BODY_BYTES:
                    await error_response(scope, 413)(scope, receive, send_with_id)
                    return
                body.extend(chunk)
                if not message.get("more_body", False):
                    break

            delivered = False

            async def receive_body() -> Message:
                nonlocal delivered
                if delivered:
                    return await receive()
                delivered = True
                return {"type": "http.request", "body": bytes(body), "more_body": False}

            await self.app(scope, receive_body, send_with_id)
        except Exception:
            if status is not None:
                # The response already began. Abort it with a sanitized error.
                raise RuntimeError("HTTP response interrupted.") from None
            await error_response(scope, 500)(scope, receive, send_with_id)
        finally:
            method = scope.get("method")
            level = "warn" if status is None or status >= 400 else "info"
            if status is not None and status >= 500:
                level = "error"
            log_event(
                self.minimum_level,
                level,
                "http.request.completed" if status is not None else "http.request.aborted",
                requestId=request_id,
                method=method if method in METHODS else "OTHER",
                route=getattr(scope.get("route"), "path", "unmatched"),
                statusCode=status,
                durationMs=round((monotonic() - started) * 1000, 2),
            )
