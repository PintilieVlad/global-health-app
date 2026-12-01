// Controller (client): fills the filters from the REST API, reacts to every change of a
// filter, asks the API for the averages and lets the model shape them and the view draw
// them. It connects the other modules: the data access (api-client.js), the model and
// the view.

import {
  fetchCountries,
  fetchIndicators,
  fetchPeriodAverages,
  fetchRegions,
  fetchSexes,
} from "./api-client.js";
import {
  ColorSlots,
  DEFAULT_PERIOD_YEARS,
  DEFAULT_REGION,
  DEFAULT_SEX,
  FIRST_YEAR,
  LAST_YEAR,
  PERIOD_CHOICES,
  canSelectMore,
  countriesWithoutData,
  defaultIndicator,
  defaultSelection,
  keepAvailable,
  toChart,
  toTable,
  toggleCountry,
} from "./period-averages-model.js";
import { PeriodAveragesView } from "./period-averages-view.js";

class PeriodAveragesPage {
  constructor(view) {
    this.view = view;
    this.colorSlots = new ColorSlots(view.seriesColorCount);
    this.countries = [];
    this.selectedIso3s = [];
    this.report = null;
    this.pendingCountries = null;
    this.pendingRequest = null;
  }

  async start() {
    // The lists do not depend on each other, so they are requested in parallel.
    const [indicators, regions, sexes] = await Promise.all([
      fetchIndicators(),
      fetchRegions(),
      fetchSexes(),
    ]);
    const region = regions.includes(DEFAULT_REGION) ? DEFAULT_REGION : "";
    this.view.renderIndicators(indicators, defaultIndicator(indicators));
    this.view.renderRegions(regions, region);
    this.view.renderSexes(sexes, DEFAULT_SEX);
    this.view.renderPeriodChoices(PERIOD_CHOICES, DEFAULT_PERIOD_YEARS);

    this.countries = await fetchCountries(region);
    this.selectedIso3s = defaultSelection(this.countries);
    this.renderCountries();
    this.listen();
    await this.refresh();
  }

  listen() {
    const { view } = this;
    view.indicatorSelect.addEventListener("change", () => this.refresh());
    view.periodSelect.addEventListener("change", () => this.refresh());
    view.sexSelect.addEventListener("change", () => this.refresh());
    view.regionSelect.addEventListener("change", () => this.changeRegion());
    view.countryList.addEventListener("change", (event) => this.changeCountry(event.target));
    // The chart's colors come from CSS, which has other values in dark mode.
    window
      .matchMedia("(prefers-color-scheme: dark)")
      .addEventListener("change", () => this.renderReport());
  }

  async changeRegion() {
    // Only the answer for the latest region may be drawn: an older request that
    // finishes later is cancelled.
    this.pendingCountries?.abort();
    const request = new AbortController();
    this.pendingCountries = request;
    try {
      this.countries = await fetchCountries(this.view.regionSelect.value, request.signal);
    } catch (error) {
      if (error.name !== "AbortError") {
        this.view.showStatus(`Could not load the countries: ${error.message}`, {
          isError: true,
        });
      }
      return;
    }
    // Keep the ticked countries that are in the new region.
    this.selectedIso3s = keepAvailable(this.selectedIso3s, this.countries);
    this.renderCountries();
    await this.refresh();
  }

  async changeCountry(checkbox) {
    this.selectedIso3s = toggleCountry(this.selectedIso3s, checkbox.value, checkbox.checked);
    this.renderCountries();
    await this.refresh();
  }

  renderCountries() {
    this.view.renderCountries(this.countries, this.selectedIso3s, canSelectMore(this.selectedIso3s));
  }

  async refresh() {
    // Only the answer to the latest filters may be drawn: answers can arrive in another
    // order than the requests were sent, so the previous request is cancelled.
    this.pendingRequest?.abort();
    if (this.selectedIso3s.length === 0) {
      this.report = null;
      this.view.clearResults();
      this.view.showStatus("Choose at least one country.");
      return;
    }

    const request = new AbortController();
    this.pendingRequest = request;
    this.view.showStatus("Loading…");
    try {
      this.report = await fetchPeriodAverages(this.currentQuery(), request.signal);
    } catch (error) {
      // A cancelled request ends with an AbortError, which is expected and ignored.
      if (error.name !== "AbortError") {
        this.report = null;
        this.view.clearResults();
        this.view.showStatus(`Could not load the data: ${error.message}`, { isError: true });
      }
      return;
    }
    this.colorSlots.update(this.selectedIso3s);
    this.renderReport();
  }

  currentQuery() {
    return {
      indicatorCode: this.view.indicatorSelect.value,
      countryIso3s: this.selectedIso3s,
      firstYear: FIRST_YEAR,
      lastYear: LAST_YEAR,
      periodYears: Number(this.view.periodSelect.value),
      sex: this.view.sexSelect.value,
    };
  }

  renderReport() {
    if (this.report === null) {
      return;
    }
    this.view.renderTable(toTable(this.report));
    this.view.renderChart(toChart(this.report, this.colorSlots));
    const missing = countriesWithoutData(this.report, this.selectedIso3s, this.countries);
    this.view.showStatus(missing.length ? `No data for: ${missing.join(", ")}.` : "");
  }
}

const view = new PeriodAveragesView(document.querySelector("#period-averages"));
new PeriodAveragesPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
