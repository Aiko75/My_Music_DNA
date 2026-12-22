import express from "express";
import { createErrorHandler, notFoundHandler } from "./middleware/error-handler.ts";

import { createRequestLogger } from "./middleware/request-logger.ts";
import { registerHealthRoutes } from "./health/routes.ts";
import { createLogger, type Logger } from "./shared/logger.ts";

type AppOptions = {
  logger?: Logger;
  checkDatabase?: () => Promise<void>;
  readinessTimeoutMs?: number;
};

export function createApp(options: AppOptions = {}) {
  const logger = options.logger ?? createLogger();
  const app = express();

  app.disable("x-powered-by");

  // Request ID must exist even for parser errors.
  app.use(createRequestLogger(logger));

  // Parse JSON before routes and cap request size. Schema validation is separate.
  // This preliminary limit is not for the future Takeout file upload route.
  app.use(express.json({ limit: "100kb" }));

  // Temporary smoke-test route; not a business API or DB readiness endpoint.
  app.get("/", (_req, res) => {
    res.status(200).json({
      service: "my-music-dna-api",
      status: "ok",
    });
  });

  registerHealthRoutes(app, options.checkDatabase, options.readinessTimeoutMs);

  // Keep these last, after all registered routes.
  app.use(notFoundHandler);
  app.use(createErrorHandler(logger));

  return app;
}
