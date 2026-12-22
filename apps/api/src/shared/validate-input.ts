import type { ZodType } from "zod";
import { AppError } from "./app-error.ts";

// Synchronous schema validation; asynchronous refinements would need a separate helper.
// Only parsed output reaches the service. Never depend on a TypeScript cast of req.body.
export function validateInput<T>(schema: ZodType<T>, input: unknown): T {
  const result = schema.safeParse(input);
  if (!result.success) {
    // Public field-level error details can be added when the API contract is reviewed.
    // Do not return arbitrary issue messages or raw input here.
    throw new AppError("INVALID_INPUT");
  }
  return result.data;
}
