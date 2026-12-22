import assert from "node:assert/strict";
import { once } from "node:events";
import { test } from "node:test";
import express, { type Express } from "express";
import { z } from "zod";
import { createApp } from "../src/app.ts";
import { createErrorHandler } from "../src/middleware/error-handler.ts";
import { createRequestLogger } from "../src/middleware/request-logger.ts";
import { createLogger, type LogEntry } from "../src/shared/logger.ts";
import { AppError } from "../src/shared/app-error.ts";
import { validateInput } from "../src/shared/validate-input.ts";

async function withServer(app: Express, run: (base: string) => Promise<void>) {
  const server = app.listen(0, "127.0.0.1");
  await once(server, "listening");
  try {
    const address = server.address();
    assert.ok(address !== null && typeof address !== "string");
    await run(`http://127.0.0.1:${address.port}`);
  } finally {
    await new Promise<void>((resolve, reject) => {
      server.close((error) => error ? reject(error) : resolve());
    });
  }
}

// Test fixture schema only; the real Work API contract belongs to Task 4.
const fixtureSchema = z.strictObject({ title: z.string().trim().min(1) });

test("validation: valid title is trimmed and returned", () => {
  assert.deepEqual(validateInput(fixtureSchema, { title: "  Fixture  " }), { title: "Fixture" });
});

test("validation: reject wrong type, blank title, missing field and extra fields", () => {
  for (const input of [{ title: 123 }, { title: "   " }, {}, { title: "Fixture", secret: true }]) {
    assert.throws(() => validateInput(fixtureSchema, input), (error: unknown) =>
      error instanceof AppError && error.code === "INVALID_INPUT");
  }
});

test("HTTP: root returns expected JSON", async () => {
  await withServer(createApp(), async (base) => {
    const res = await fetch(base + "/");
    assert.equal(res.status, 200);
    assert.deepEqual(await res.json(), { service: "my-music-dna-api", status: "ok" });
  });
});

test("HTTP: unknown route returns stable JSON 404", async () => {
  await withServer(createApp(), async (base) => {
    const res = await fetch(base + "/missing");
    assert.equal(res.status, 404);
    const id = res.headers.get("x-request-id");
    assert.ok(id);
    assert.deepEqual(await res.json(), { error: { code: "NOT_FOUND", message: "Route not found.", requestId: id } });
  });
});

test("HTTP: malformed JSON returns 400 without echoing raw input", async () => {
  await withServer(createApp(), async (base) => {
    const res = await fetch(base + "/missing", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: '{"title":"fixture-sensitive-marker"',
    });
    assert.equal(res.status, 400);
    const text = await res.text();
    assert.equal(JSON.parse(text).error.code, "INVALID_JSON");
    assert.ok(!text.includes("fixture-sensitive-marker"));
  });
});

test("HTTP: oversized JSON returns 413", async () => {
  await withServer(createApp(), async (base) => {
    const res = await fetch(base + "/missing", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: "a".repeat(110 * 1024) }),
    });
    assert.equal(res.status, 413);
    assert.equal((await res.json()).error.code, "PAYLOAD_TOO_LARGE");
  });
});

test("HTTP: unknown async error is sanitized", async () => {
  // A separate fixture application; no deliberately broken route in the real app.
  const app = express();
  const logger = createLogger("error", () => {});
  app.use(createRequestLogger(logger));
  app.get("/fixture-error", async () => {
    throw new Error("fixture-sensitive-marker");
  });
  app.use(createErrorHandler(logger));

  await withServer(app, async (base) => {
    const res = await fetch(base + "/fixture-error");
    const text = await res.text();
    assert.equal(res.status, 500);
    assert.equal(JSON.parse(text).error.code, "INTERNAL_ERROR");
    assert.ok(!text.includes("fixture-sensitive-marker"));
    assert.ok(!text.includes("stack"));
  });
});

test("logging: server-owned request IDs, safe route and no query/secret in log", async () => {
  const entries: LogEntry[] = [];
  const logger = createLogger("debug", (entry) => entries.push(entry));
  await withServer(createApp({ logger }), async (base) => {
    const first = await fetch(base + "/?token=fixture-private-marker", {
      headers: { "X-Request-Id": "client-private-marker" },
    });
    const second = await fetch(base + "/missing");
    const firstId = first.headers.get("x-request-id");
    const secondId = second.headers.get("x-request-id");
    assert.ok(firstId && secondId && firstId !== secondId);
    assert.notEqual(firstId, "client-private-marker");
    await first.json();
    const error = await second.json();
    assert.equal(error.error.requestId, secondId);

    const completion = entries.find((e) => e.event === "http.request.completed" && e.requestId === firstId);
    assert.ok(completion);
    assert.equal(completion.route, "/");
    assert.equal(completion.statusCode, 200);
    assert.ok(typeof completion.durationMs === "number");
    assert.ok(!JSON.stringify(entries).includes("private-marker"));
  });
});

test("logging: minimum level filters debug/info and serializes only allowed fields", () => {
  const entries: LogEntry[] = [];
  const logger = createLogger("warn", (entry) => entries.push(entry));
  logger.log("debug", "fixture.debug");
  logger.log("info", "fixture.info");
  logger.log("warn", "fixture.warn", { statusCode: 404 });
  assert.equal(entries.length, 1);
  assert.equal(entries[0].event, "fixture.warn");
  assert.equal(entries[0].statusCode, 404);
  assert.ok(entries[0].timestamp);
});

test("health: liveness does not access DB and readiness is unavailable without DB check", async () => {
  await withServer(createApp(), async (base) => {
    const live = await fetch(base + "/health/live");
    const ready = await fetch(base + "/health/ready");
    assert.equal(live.status, 200);
    assert.deepEqual(await live.json(), { status: "ok" });
    assert.equal(ready.status, 503);
    assert.deepEqual(await ready.json(), { status: "not_ready", database: "unavailable" });
  });
});

test("health: DB becomes unavailable; readiness 503 but liveness remains 200", async () => {
  let dbAvailable = true;
  let checks = 0;
  const app = createApp({
    checkDatabase: async () => {
      checks += 1;
      if (!dbAvailable) throw new Error("fixture-private-db-error");
    },
  });
  await withServer(app, async (base) => {
    const initial = await fetch(base + "/health/ready");
    assert.equal(initial.status, 200);
    assert.deepEqual(await initial.json(), { status: "ready", database: "reachable" });
    dbAvailable = false;
    const unavailable = await fetch(base + "/health/ready");
    assert.equal(unavailable.status, 503);
    const body = await unavailable.text();
    assert.ok(!body.includes("fixture-private-db-error"));
    assert.equal(JSON.parse(body).database, "unavailable");
    const live = await fetch(base + "/health/live");
    assert.equal(live.status, 200);
    await live.json();
    assert.equal(checks, 2);
  });
});

test("health: timeout returns 503 and concurrent slow probe shares pending query", async () => {
  let checks = 0;
  let complete!: () => void;
  const pending = new Promise<void>((resolve) => { complete = resolve; });
  const app = createApp({
    readinessTimeoutMs: 20,
    checkDatabase: async () => {
      checks += 1;
      await pending;
    },
  });
  try {
    await withServer(app, async (base) => {
      const responses = await Promise.all([
        fetch(base + "/health/ready"),
        fetch(base + "/health/ready"),
      ]);
      for (const response of responses) {
        assert.equal(response.status, 503);
        await response.json();
      }
      assert.equal(checks, 1);
      complete();
      await pending;
    });
  } finally {
    complete();
  }
});
