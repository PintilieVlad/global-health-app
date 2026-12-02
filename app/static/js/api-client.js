// Data access layer (client): the only module that talks to the REST API.
// One function per endpoint; each sends one request (a GET, or a POST for an
// evaluation) and resolves to the parsed JSON body.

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

/** Sends ``body`` as JSON; the answer is checked like the answer of a GET. */
async function postJson(path, body) {
  const response = await fetch(`${API_ROOT}${path}`, {
    method: "POST",
    headers: { Accept: "application/json", "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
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

export function fetchSexes() {
  return getJson("/sexes");
}

/**
 * The averages of one indicator per period, for some countries.
 * @param {{indicatorCode: string, countryIso3s: string[], firstYear: number,
 *          lastYear: number, periodYears: number, sex: string}} query
 * @param {AbortSignal} signal lets the caller cancel a request it no longer needs.
 */
export function fetchPeriodAverages(query, signal) {
  const params = new URLSearchParams({
    first_year: String(query.firstYear),
    last_year: String(query.lastYear),
    period_years: String(query.periodYears),
    sex: query.sex,
  });
  // append() repeats the parameter: ?country=ROU&country=FRA
  for (const iso3 of query.countryIso3s) {
    params.append("country", iso3);
  }
  // The code comes from the data (for example NY.GDP.PCAP.CD), so it is encoded before
  // it goes into the path.
  const code = encodeURIComponent(query.indicatorCode);
  return getJson(`/indicators/${code}/period-averages`, params, signal);
}

// Lab 5: the analyses. ``params`` is the URLSearchParams of a form, whose field
// names are the query parameters of the API.

export function fetchRelationship(params) {
  return getJson("/analysis/relationship", params);
}

// Lab 5: classification.

/** The baseline and the classifiers, with the description of their parameters. */
export function fetchAlgorithms() {
  return getJson("/ml/algorithms");
}

/** Runs one evaluation; ``request`` is the JSON body of the API (see buildRequest()). */
export function evaluateClassifier(request) {
  return postJson("/ml/classification/evaluations", request);
}
