// Controller (client) of the classification page: loads the algorithms from the REST
// API and lets the view build the inputs of the chosen one from the description of its
// parameters, so a new algorithm on the server needs no change here. Each run sends the
// form to the API and is kept in the history of this visit, to be compared.

import { evaluateClassifier, fetchAlgorithms } from "./api-client.js";
import {
  RunHistory,
  buildRequest,
  changedSettings,
  comparisonData,
} from "./classification-model.js";
import { ClassificationView } from "./classification-view.js";

class ClassificationPage {
  constructor(view) {
    this.view = view;
    this.algorithms = [];
    this.history = new RunHistory();
  }

  async start() {
    this.algorithms = await fetchAlgorithms();
    this.view.renderAlgorithms(this.algorithms);
    this.changeAlgorithm();
    this.view.showValidationSettings();
    this.view.onAlgorithmChange(() => this.changeAlgorithm());
    this.view.onValidationChange(() => this.view.showValidationSettings());
    this.view.onSubmit(() => this.run());
    this.view.showStatus("Choose the settings and run. Start with the baseline.");
  }

  currentAlgorithm() {
    const key = this.view.algorithmSelect.value;
    return this.algorithms.find((algorithm) => algorithm.key === key);
  }

  changeAlgorithm() {
    this.view.renderParameterInputs(this.currentAlgorithm());
  }

  // A run is started on purpose, and the button stays disabled until it ends, so a
  // second request is never waiting (no AbortController is needed).
  async run() {
    let request;
    try {
      request = buildRequest(this.currentAlgorithm(), this.view.readForm());
    } catch (error) {
      this.view.showStatus(error.message, { isError: true });
      return;
    }
    this.view.setRunning(true);
    this.view.showStatus("Running…");
    try {
      const result = await evaluateClassifier(request);
      const run = this.history.add(request, result);
      this.view.renderResult(result, request.threshold);
      this.renderRuns();
      this.view.showStatus(`Run #${run.id} done.`);
    } catch (error) {
      this.view.showStatus(`The run failed: ${error.message}`, { isError: true });
    } finally {
      this.view.setRunning(false);
    }
  }

  renderRuns() {
    const selected = this.history.selected();
    this.view.renderRuns(this.history.runs, changedSettings(selected), (id, isSelected) => {
      this.history.toggle(id, isSelected);
      this.renderRuns();
    });
    this.view.renderComparison(comparisonData(selected));
  }
}

const view = new ClassificationView(document.querySelector("#classification"));
new ClassificationPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
