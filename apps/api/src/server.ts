import { createApp } from "./app.ts";
import { loadEnv } from "./config/env.ts";
import { createPrismaClient } from "./database/client.ts";
import { createLogger } from "./shared/logger.ts";

const startupLogger = createLogger();

async function main() {
  let config: ReturnType<typeof loadEnv>;
  try {
    config = loadEnv();
  } catch {
    startupLogger.log("error", "api.config_invalid");
    process.exitCode = 1;
    return;
  }

  const logger = createLogger(config.logLevel);
  const prisma = createPrismaClient(config.databaseUrl);

  try {
    await prisma.$connect();
    // Verifies an actual simple DB query, not application schema readiness.
    await prisma.$queryRaw`SELECT 1`;
  } catch {
    logger.log("error", "api.database_check_failed");
    await prisma.$disconnect().catch(() => {
      logger.log("error", "api.database_disconnect_failed");
    });
    process.exitCode = 1;
    return;
  }

  const app = createApp({
    logger,
    checkDatabase: async () => { await prisma.$queryRaw`SELECT 1`; },
  });
  const server = app.listen(config.port, config.host);

  let stopping = false;

  // Basic graceful shutdown for the API process only; no Job Runner yet.
  async function shutdown() {
    if (stopping) return;
    stopping = true;
    logger.log("info", "api.shutdown_started");

    try {
      if (server.listening) {
        await new Promise<void>((resolve, reject) => {
          server.close((error) => error ? reject(error) : resolve());
        });
      }
    } catch {
      logger.log("error", "api.http_shutdown_failed");
      process.exitCode = 1;
    } finally {
      try {
        await prisma.$disconnect();
      } catch {
        logger.log("error", "api.database_disconnect_failed");
        process.exitCode = 1;
      }
    }
    logger.log("info", "api.shutdown_finished");
  }

  server.once("listening", () => {
    logger.log("info", "api.listening", { port: config.port });
  });

  server.once("error", () => {
    logger.log("error", "api.server_error", { port: config.port });
    process.exitCode = 1;
    void shutdown();
  });

  process.once("SIGINT", () => void shutdown());
  process.once("SIGTERM", () => void shutdown());
}

void main().catch(() => {
  // Do not include connection strings, raw error objects or secrets in logs.
  startupLogger.log("error", "api.startup_failed");
  process.exitCode = 1;
});
