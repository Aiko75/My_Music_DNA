import { config as loadDotenv } from "dotenv";
import { fileURLToPath } from "node:url";
import { isLogLevel } from "../shared/logger.ts";

export function loadEnv() {
  // Resolve from this file, not the current working directory of npm workspace.
  const rootEnv = fileURLToPath(new URL("../../../../.env", import.meta.url));
  loadDotenv({ path: rootEnv, quiet: true });

  const databaseUrl = process.env.DATABASE_URL;
  if (!databaseUrl) {
    throw new Error("Missing DATABASE_URL.");
  }

  let parsedUrl: URL;
  try {
    parsedUrl = new URL(databaseUrl);
  } catch {
    throw new Error("DATABASE_URL is not a valid URL.");
  }

  if (!["postgresql:", "postgres:"].includes(parsedUrl.protocol)) {
    throw new Error("DATABASE_URL must use PostgreSQL.");
  }

  // M1 native local development only. Review before remote deployment.
  if (!["localhost", "127.0.0.1", "[::1]"].includes(parsedUrl.hostname)) {
    throw new Error("M1 requires a local PostgreSQL host.");
  }

  const rawPort = process.env.API_PORT ?? "3001";
  const port = Number(rawPort);
  if (!/^\d+$/.test(rawPort) || !Number.isInteger(port) || port < 1 || port > 65535) {
    throw new Error("API_PORT must be an integer from 1 to 65535.");
  }

  const logLevel = process.env.LOG_LEVEL ?? "info";
  if (!isLogLevel(logLevel)) throw new Error("Invalid LOG_LEVEL.");

  return {
    databaseUrl,
    logLevel,
    host: "127.0.0.1",
    port,
  };
}
