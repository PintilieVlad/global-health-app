// Controller (client) of the classification page: loads the algorithms from the REST
// API and lets the view build the inputs of the chosen one from the description of its
// parameters, so a new algorithm on the server needs no change here.

import { fetchAlgorithms } from "./api-client.js";
import { ClassificationView } from "./classification-view.js";

class ClassificationPage {
  constructor(view) {
    this.view = view;
    this.algorithms = [];
  }

  async start() {
    this.algorithms = await fetchAlgorithms();
    this.view.renderAlgorithms(this.algorithms);
    this.changeAlgorithm();
    this.view.showValidationSettings();
    this.view.onAlgorithmChange(() => this.changeAlgorithm());
    this.view.onValidationChange(() => this.view.showValidationSettings());
    this.view.showStatus("");
  }

  currentAlgorithm() {
    const key = this.view.algorithmSelect.value;
    return this.algorithms.find((algorithm) => algorithm.key === key);
  }

  changeAlgorithm() {
    this.view.renderParameterInputs(this.currentAlgorithm());
  }
}

const view = new ClassificationView(document.querySelector("#classification"));
new ClassificationPage(view).start().catch((error) => {
  view.showStatus(`Could not load the page: ${error.message}`, { isError: true });
});
