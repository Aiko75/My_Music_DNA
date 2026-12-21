import "dotenv/config";
import { defineConfig, env } from "prisma/config";

const migrationUrl = env("MIGRATION_DATABASE_URL");

// Keep draft migration commands restricted to local PostgreSQL.
// Do not print the full connection string in errors or logs.
let parsed: URL;
try {
  parsed = new URL(migrationUrl);
} catch {
  throw new Error("Invalid MIGRATION_DATABASE_URL.");
}
if (!["postgresql:", "postgres:"].includes(parsed.protocol)
  || !["localhost", "127.0.0.1", "[::1]"].includes(parsed.hostname)) {
  throw new Error("M1 migration requires a local PostgreSQL host.");
}

export default defineConfig({
  schema: "database/prisma/schema.prisma",
  migrations: {
    path: "database/prisma/migrations",
  },
  datasource: {
    url: migrationUrl,
  },
});
