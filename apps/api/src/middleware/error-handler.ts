import type { ErrorRequestHandler, RequestHandler } from "express";
import { AppError } from "../shared/app-error.ts";
import type { Logger } from "../shared/logger.ts";

function normalizeError(error: unknown): AppError {
  if (error instanceof AppError) return error;

  // express.json/body-parser errors may contain the raw request body.
  // Map known error types; never echo the original body, message or stack.
  if (typeof error === "object" && error !== null && "type" in error) {
    switch (error.type) {
      case "entity.parse.failed":
        return new AppError("INVALID_JSON");
      case "entity.too.large":
        return new AppError("PAYLOAD_TOO_LARGE");
      case "charset.unsupported":
      case "encoding.unsupported":
        return new AppError("UNSUPPORTED_MEDIA_TYPE");
      case "request.aborted":
      case "request.size.invalid":
        return new AppError("INVALID_REQUEST");
    }
  }

  return new AppError("INTERNAL_ERROR");
}

export const notFoundHandler: RequestHandler = (_req, _res, next) => {
  next(new AppError("NOT_FOUND"));
};

export function createErrorHandler(logger: Logger): ErrorRequestHandler {
  return (error: unknown, _req, res, next) => {
    const requestId = typeof res.locals.requestId === "string"
      ? res.locals.requestId : undefined;
    const safeError = normalizeError(error);

    logger.log(safeError.status >= 500 ? "error" : "debug", "http.request.error", {
      requestId,
      statusCode: safeError.status,
      errorCode: safeError.code,
    });

    if (res.headersSent) {
      // Delegate to Express after headers have been sent; do not pass raw error.
      next(new AppError("INTERNAL_ERROR"));
      return;
    }

    res.status(safeError.status).json({
      error: {
        code: safeError.code,
        message: safeError.message,
        requestId,
      },
    });
  };
}
