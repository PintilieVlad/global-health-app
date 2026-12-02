// Controller (client) of the analysis page: fills the forms from the REST API, sends
// each form to its endpoint and lets the model and the view show the answer. The
// analyses are described in one object, and the same code runs all of them.

import { fetchIndicators, fetchRelationship } from "./api-client.js";
import { NO_CONTROL, defaultChoices, relationshipTable } from "./analysis-model.js";
import { AnalysisView } from "./analysis-view.js";

// For each analysis (the data-analysis attribute of its <section>): which API function
// answers it, and how the model turns the answer into a table.
const ANALYSES = {
  relationship: { fetch: fetchRelationship, toTable: relationshipTable },
};

class AnalysisPage {
  constructor(view) {
    this.view = view;
  }

  async start() {
    const indicators = await fetchIndicators();
    this.fillForms(indicators);
    for (const panel of this.view.panels) {
      this.view.onSubmit(panel, () => this.run(panel));
    }
    // Every analysis is shown with its defaults right away.
    await Promise.all(this.view.panels.map((panel) => this.run(panel)));
  }

  fillForms(indicators) {
    const options = indicators.map((indicator) => [indicator.code, indicator.name]);
    const choices = defaultChoices(indicators);
    this.view.renderOptions("x", options, choices.x);
    this.view.renderOptions("y", options, choices.y);
    this.view.renderOptions("control", [[NO_CONTROL, "(none)"], ...options], choices.control);
  }

  // The button stays disabled while a computation runs, so a second request for the
  // same panel is never waiting.
  async run(panel) {
    const analysis = ANALYSES[panel.dataset.analysis];
    this.view.setRunning(panel, true);
    this.view.showStatus(panel, "Computing…");
    try {
      const answer = await analysis.fetch(this.view.formParams(panel));
      this.view.showResult(panel, analysis.toTable(answer), answer.figure);
    } catch (error) {
      this.view.clearResult(panel);
      this.view.showStatus(panel, error.message, { isError: true });
    } finally {
      this.view.setRunning(panel, false);
    }
  }
}

const view = new AnalysisView(document.querySelector("#analysis"));
new AnalysisPage(view).start().catch((error) => {
  for (const panel of view.panels) {
    view.showStatus(panel, `Could not load the page: ${error.message}`, { isError: true });
  }
});
