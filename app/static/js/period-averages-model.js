// Model (client): the page's defaults and selection rules, and the shaping of an API
// report into table rows and chart lines. No DOM and no fetch, so every function works
// on plain values.

export const DEFAULT_INDICATOR = "OWID_CRD_DEATH_RATE";
export const DEFAULT_REGION = "Europe & Central Asia";
export const DEFAULT_COUNTRIES = ["ROU", "FRA", "DEU", "ITA", "POL"];
// The years of the project, as in the API's defaults (period_average_service.py).
export const FIRST_YEAR = 2000;
export const LAST_YEAR = 2024;
export const PERIOD_CHOICES = [1, 2, 5, 10];
export const DEFAULT_PERIOD_YEARS = 5;
export const DEFAULT_SEX = "BTSX";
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

/**
 * Gives each selected country one of ``slotCount`` color slots and keeps it while the
 * country stays selected, so ticking another country never repaints the lines that are
 * already on the chart.
 */
export class ColorSlots {
  constructor(slotCount) {
    this.slotCount = slotCount;
    this.slotByIso3 = new Map();
  }

  /** Frees the slots of the countries that are no longer selected, then gives the new
   * ones the first free slots. */
  update(selectedIso3s) {
    const selected = new Set(selectedIso3s);
    for (const iso3 of [...this.slotByIso3.keys()]) {
      if (!selected.has(iso3)) {
        this.slotByIso3.delete(iso3);
      }
    }
    for (const iso3 of selectedIso3s) {
      if (!this.slotByIso3.has(iso3)) {
        this.slotByIso3.set(iso3, this.firstFreeSlot());
      }
    }
  }

  slotOf(iso3) {
    return this.slotByIso3.get(iso3);
  }

  firstFreeSlot() {
    const used = new Set(this.slotByIso3.values());
    for (let slot = 0; slot < this.slotCount; slot += 1) {
      if (!used.has(slot)) {
        return slot;
      }
    }
    throw new Error(`more than ${this.slotCount} countries selected`);
  }
}

/** "name (unit)", or the name alone for an indicator without a unit. */
export function describeIndicator(indicator) {
  return indicator.unit ? `${indicator.name} (${indicator.unit})` : indicator.name;
}

/** Table: one row per country, one cell per period (null where there is no value). */
export function toTable(report) {
  return {
    caption: describeIndicator(report.indicator),
    columns: report.periods.map((period) => period.label),
    rows: report.series.map((series) => ({
      label: `${series.country_name} (${series.country_iso3})`,
      cells: series.averages,
    })),
  };
}

/** Chart: the period labels on the x axis, one line per country. */
export function toChart(report, colorSlots) {
  return {
    title: report.indicator.name,
    labels: report.periods.map((period) => period.label),
    yTitle: report.indicator.unit ?? "",
    lines: report.series.map((series) => ({
      label: series.country_name,
      values: series.averages,
      colorSlot: colorSlots.slotOf(series.country_iso3),
    })),
  };
}

/** The names of the selected countries that have no value at all for the indicator. */
export function countriesWithoutData(report, selectedIso3s, countries) {
  const withData = new Set(report.series.map((series) => series.country_iso3));
  return countries
    .filter((country) => selectedIso3s.includes(country.iso3) && !withData.has(country.iso3))
    .map((country) => country.name);
}
