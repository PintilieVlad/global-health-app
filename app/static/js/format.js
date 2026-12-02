// Shared by the models (client): how a missing value is recognized and shown.

export const MISSING = "—";

/** null or undefined: a value the server could not compute. */
export function isMissing(value) {
  return value === null || value === undefined;
}
