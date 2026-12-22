import type { Express } from "express";

type CheckDatabase = () => Promise<void>;

// Single in-flight check: if an underlying DB query outlives the HTTP timeout,
// subsequent readiness requests share it instead of starting unbounded queries.
export function createReadinessCheck(checkDatabase?: CheckDatabase, timeoutMs = 2000) {
  let inFlight: Promise<boolean> | undefined;

  return async function isReady(): Promise<boolean> {
    if (!checkDatabase) return false;

    if (!inFlight) {
      inFlight = Promise.resolve()
        .then(checkDatabase)
        .then(() => true, () => false)
        .finally(() => { inFlight = undefined; });
    }

    let timer: ReturnType<typeof setTimeout> | undefined;
    try {
      const timeout = new Promise<boolean>((resolve) => {
        timer = setTimeout(() => resolve(false), timeoutMs);
      });
      return await Promise.race([inFlight, timeout]);
    } finally {
      if (timer !== undefined) clearTimeout(timer);
    }
  };
}

export function registerHealthRoutes(
  app: Express,
  checkDatabase?: CheckDatabase,
  timeoutMs = 2000,
) {
  const isReady = createReadinessCheck(checkDatabase, timeoutMs);

  app.get("/health/live", (_req, res) => {
    res.setHeader("Cache-Control", "no-store");
    res.status(200).json({ status: "ok" });
  });

  app.get("/health/ready", async (_req, res) => {
    const ready = await isReady();
    res.setHeader("Cache-Control", "no-store");
    res.status(ready ? 200 : 503).json({
      status: ready ? "ready" : "not_ready",
      database: ready ? "reachable" : "unavailable",
    });
  });
}
