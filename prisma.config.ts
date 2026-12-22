import "dotenv/config";
import { defineConfig, env } from "prisma/config";

function projectDatabase(key: string, allowed: readonly string[]): string {
  const value = env(key);
  let parsed: URL;
  try {
    parsed = new URL(value);
  } catch {
    throw new Error(`Invalid ${key}.`);
  }
  if (!["postgresql:", "postgres:"].includes(parsed.protocol)
    || parsed.hostname !== "127.0.0.1" || parsed.port !== "5433"
    || !allowed.includes(parsed.pathname.slice(1))
    || parsed.searchParams.get("schema") !== "public") {
    throw new Error(`${key} must target an approved local My Music DNA database.`);
  }
  return value;
}

const migrationUrl = projectDatabase("MIGRATION_DATABASE_URL", [
  "music_dna_dev", "music_dna_m1_test", "music_dna_m1_replay",
]);
const shadowUrl = projectDatabase("SHADOW_DATABASE_URL", ["music_dna_shadow"]);

export default defineConfig({
  schema: "database/prisma/schema.prisma",
  migrations: {
    path: "database/prisma/migrations",
  },
  datasource: {
    url: migrationUrl,
    shadowDatabaseUrl: shadowUrl,
  },
});
