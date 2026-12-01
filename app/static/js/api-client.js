// Data access layer (client): the only module that talks to the REST API.
// One function per endpoint; each sends one GET and resolves to the parsed JSON body.

const API_ROOT = "/api";

/** An answer with an error status (404, 422, 500); ``message`` is the API's detail. */
export class ApiError extends Error {
  constructor(status, detail) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
  }
}

async function getJson(path, params = new URLSearchParams(), signal = undefined) {
  const query = params.toString();
  const url = query ? `${API_ROOT}${path}?${query}` : `${API_ROOT}${path}`;
  const response = await fetch(url, { headers: { Accept: "application/json" }, signal });
  // fetch() fails only when there is no answer at all; a 404 or 422 is an answer, so
  // the status must be checked here.
  if (!response.ok) {
    throw new ApiError(response.status, await errorDetail(response));
  }
  return response.json();
}

async function errorDetail(response) {
  try {
    const body = await response.json();
    // FastAPI sends {"detail": "..."} for the service's errors, and a list of problems
    // for the 422 answers of its own parameter validation.
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
  } catch {
    return response.statusText;
  }
}

export function fetchRegions() {
  return getJson("/regions");
}

/** All countries, or only those of ``region`` when it is not empty. */
export function fetchCountries(region, signal) {
  const params = new URLSearchParams();
  if (region) {
    // URLSearchParams encodes the "&" of "Europe & Central Asia" as %26.
    params.set("region", region);
  }
  return getJson("/countries", params, signal);
}

export function fetchIndicators() {
  return getJson("/indicators");
}
