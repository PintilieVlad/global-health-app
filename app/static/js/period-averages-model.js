// Model (client): the page's defaults and selection rules.
// No DOM and no fetch, so every function works on plain values.

export const DEFAULT_INDICATOR = "OWID_CRD_DEATH_RATE";
export const DEFAULT_REGION = "Europe & Central Asia";
export const DEFAULT_COUNTRIES = ["ROU", "FRA", "DEU", "ITA", "POL"];
// One distinct color per line: the palette has 8, and more lines than that could no
// longer be told apart on the chart.
export const MAX_SELECTED_COUNTRIES = 8;

/** The default indicator if the API lists it, otherwise the first one. */
export function defaultIndicator(indicators) {
  const preferred = indicators.find((indicator) => indicator.code === DEFAULT_INDICATOR);
  return (preferred ?? indicators[0])?.code ?? null;
}

/** The default countries that are in ``countries``, at most the maximum. */
export function defaultSelection(countries) {
  return keepAvailable(DEFAULT_COUNTRIES, countries).slice(0, MAX_SELECTED_COUNTRIES);
}

/** The selected countries that are still in ``countries`` (for example, in a new region). */
export function keepAvailable(selectedIso3s, countries) {
  const available = new Set(countries.map((country) => country.iso3));
  return selectedIso3s.filter((iso3) => available.has(iso3));
}

export function canSelectMore(selectedIso3s) {
  return selectedIso3s.length < MAX_SELECTED_COUNTRIES;
}

/** The selection after a country is ticked (``checked``) or unticked. */
export function toggleCountry(selectedIso3s, iso3, checked) {
  if (!checked) {
    return selectedIso3s.filter((selected) => selected !== iso3);
  }
  if (selectedIso3s.includes(iso3) || !canSelectMore(selectedIso3s)) {
    return selectedIso3s;
  }
  return [...selectedIso3s, iso3];
}
