// Small structured logger for the local MVP. Only allowlisted fields are serialized.
const levels = { debug: 10, info: 20, warn: 30, error: 40 } as const;
export type LogLevel = keyof typeof levels;
export type LogFields = {
  requestId?: string;
  method?: string;
  route?: string;
  statusCode?: number;
  durationMs?: number;
  errorCode?: string;
  port?: number;
};
export type LogEntry = LogFields & { timestamp: string; level: LogLevel; event: string };
export type Logger = {
  log(level: LogLevel, event: string, fields?: LogFields): void;
};

export function isLogLevel(value: string): value is LogLevel {
  return Object.hasOwn(levels, value);
}

function writeToConsole(entry: LogEntry) {
  const line = JSON.stringify(entry);
  if (entry.level === "error") console.error(line);
  else if (entry.level === "warn") console.warn(line);
  else console.log(line);
}

export function createLogger(
  minimumLevel: LogLevel = "info",
  sink: (entry: LogEntry) => void = writeToConsole,
): Logger {
  return {
    log(level, event, fields = {}) {
      if (levels[level] < levels[minimumLevel]) return;

      sink({
        timestamp: new Date().toISOString(),
        level,
        event,
        requestId: fields.requestId,
        method: fields.method,
        route: fields.route,
        statusCode: fields.statusCode,
        durationMs: fields.durationMs,
        errorCode: fields.errorCode,
        port: fields.port,
      });
    },
  };
}
