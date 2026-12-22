// Stable public error codes/messages. Never pass raw DB errors to clients.
const definitions = {
  INVALID_INPUT: { status: 400, message: "Request data is invalid." },
  INVALID_JSON: { status: 400, message: "Request JSON is invalid." },
  INVALID_REQUEST: { status: 400, message: "Request is invalid." },
  NOT_FOUND: { status: 404, message: "Route not found." },
  PAYLOAD_TOO_LARGE: { status: 413, message: "Request body is too large." },
  UNSUPPORTED_MEDIA_TYPE: { status: 415, message: "Unsupported request encoding or media type." },
  INTERNAL_ERROR: { status: 500, message: "An unexpected error occurred." },
} as const;

export type ApiErrorCode = keyof typeof definitions;

export class AppError extends Error {
  readonly code: ApiErrorCode;
  readonly status: number;

  constructor(code: ApiErrorCode) {
    const definition = definitions[code];
    super(definition.message);
    this.name = "AppError";
    this.code = code;
    this.status = definition.status;
  }
}
