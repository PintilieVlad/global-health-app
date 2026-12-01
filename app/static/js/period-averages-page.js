// Controller (client): fills the filters from the REST API and reacts to them. It
// connects the other modules: the data access (api-client.js), the model and the view.

import { fetchCountries, fetchIndicators, fetchRegions } from "./api-client.js";
import {
  DEFAULT_REGION,
  canSelectMore,
  defaultIndicator,
  defaultSelection,
  keepAvailable,
  toggleCountry,
} from "./period-averages-model.js";
import { PeriodAveragesView } from "./period-averages-view.js";

class PeriodAveragesPage {
  constructor(view) {
    this.view = view;
    this.countries = [];
    this.selectedIso3s = [];
    this.pendingCountries = null;
  }

  async start() {
    // The two lists do not depend on each other, so they are requested in parallel.
    const [indicators, regions] = await Promise.all([fetchIndicators(), fetchRegions()]);
    const region = regions.includes(DEFAULT_REGION) ? DEFAULT_REGION : "";
    this.view.renderIndicators(indicators, defaultIndicator(indicators));
    this.view.renderRegions(regions, region);

    this.countries = await fetchCountries(region);
    this.selectedIso3s = defaultSelection(this.countries);
    this.renderCountries();
    this.listen();
    this.view.showStatus("");
  }

  listen() {
    const { view } = this;
    view.regionSelect.addEventListener("change", () => this.changeRegion());
    view.countryList.addEventListener("change", (event) => this.changeCountry(event.target));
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
  }

  changeCountry(checkbox) {
    this.selectedIso3s = toggleCountry(this.selectedIso3s, checkbox.value, checkbox.checked);
    this.renderCountries();
  }

  renderCountries() {
    this.view.renderCountries(this.countries, this.selectedIso3s, canSelectMore(this.selectedIso3s));
  }
}

const view = new PeriodAveragesView(document.querySelector("#period-averages"));
new PeriodAveragesPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
