import { randomUUID } from "node:crypto";
import { performance } from "node:perf_hooks";
import type { RequestHandler } from "express";
import type { Logger } from "../shared/logger.ts";

const standardMethods = new Set(["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]);

export function createRequestLogger(logger: Logger): RequestHandler {
  return (req, res, next) => {
    const requestId = randomUUID();
    const started = performance.now();
    const method = standardMethods.has(req.method) ? req.method : "OTHER";

    // Generate server-side IDs; do not trust arbitrary client-supplied identifiers.
    res.locals.requestId = requestId;
    res.setHeader("X-Request-Id", requestId);

    // Only the route template, never req.originalUrl, query, body, cookies or auth.
    const route = () => typeof req.route?.path === "string" ? req.route.path : "unmatched";
    const duration = () => Math.round((performance.now() - started) * 100) / 100;

    res.once("finish", () => {
      const statusCode = res.statusCode;
      logger.log(statusCode >= 500 ? "error" : statusCode >= 400 ? "warn" : "info",
        "http.request.completed",
        { requestId, method, route: route(), statusCode, durationMs: duration() });
    });

    res.once("close", () => {
      if (!res.writableFinished) {
        logger.log("warn", "http.request.aborted",
          { requestId, method, route: route(), durationMs: duration() });
      }
    });

    next();
  };
}
