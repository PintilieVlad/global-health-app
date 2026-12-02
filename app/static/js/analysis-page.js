// Controller (client) of the analysis page: fills the forms from the REST API.

import { fetchIndicators } from "./api-client.js";
import { NO_CONTROL, defaultChoices } from "./analysis-model.js";
import { AnalysisView } from "./analysis-view.js";

class AnalysisPage {
  constructor(view) {
    this.view = view;
  }

  async start() {
    const indicators = await fetchIndicators();
    this.fillForms(indicators);
    for (const panel of this.view.panels) {
      this.view.showStatus(panel, "");
    }
  }

  fillForms(indicators) {
    const options = indicators.map((indicator) => [indicator.code, indicator.name]);
    const choices = defaultChoices(indicators);
    this.view.renderOptions("x", options, choices.x);
    this.view.renderOptions("y", options, choices.y);
    this.view.renderOptions("control", [[NO_CONTROL, "(none)"], ...options], choices.control);
  }
}

const view = new AnalysisView(document.querySelector("#analysis"));
new AnalysisPage(view).start().catch((error) => {
  for (const panel of view.panels) {
    view.showStatus(panel, `Could not load the page: ${error.message}`, { isError: true });
  }
});
