// View (client) of the classification page: lists the algorithms and builds the inputs
// of their parameters from the descriptions the API gives. It never fetches data and
// decides nothing. Text is set with textContent, never innerHTML, so even the help texts
// of the API cannot inject markup.

import { element } from "./dom.js";

export class ClassificationView {
  constructor(root) {
    this.form = root.querySelector("#settings");
    this.algorithmSelect = root.querySelector("#algorithm");
    this.parameters = root.querySelector("#parameters");
    this.validationSelect = this.form.elements.validation;
    this.holdoutSettings = root.querySelector("#holdout-settings");
    this.status = root.querySelector(".status");
  }

  renderAlgorithms(algorithms) {
    this.algorithmSelect.replaceChildren(
      ...algorithms.map((algorithm) => {
        const option = element("option", algorithm.label);
        option.value = algorithm.key;
        return option;
      }),
    );
  }

  /** One input per parameter: a number input with its range, or a select of its choices. */
  renderParameterInputs(algorithm) {
    this.parameters.replaceChildren(
      ...algorithm.parameters.map((spec) => {
        const label = element("label", spec.label);
        const input = spec.kind === "choice" ? choiceInput(spec) : numberInput(spec);
        input.name = spec.name;
        input.value = String(spec.default);
        label.append(input);
        if (spec.help) {
          label.append(element("small", spec.help));
        }
        return label;
      }),
    );
  }

  onAlgorithmChange(handler) {
    this.algorithmSelect.addEventListener("change", handler);
  }

  onValidationChange(handler) {
    this.validationSelect.addEventListener("change", handler);
  }

  /**
   * Shows the settings of hold-out only when it is chosen. Disabled, they are also left
   * out of the browser's checks, so a leave-one-out run is never blocked by them.
   */
  showValidationSettings() {
    const holdout = this.validationSelect.value === "holdout";
    this.holdoutSettings.hidden = !holdout;
    this.holdoutSettings.disabled = !holdout;
  }

  showStatus(message, { isError = false } = {}) {
    this.status.textContent = message;
    this.status.classList.toggle("error", isError);
  }
}

function choiceInput(spec) {
  const select = element("select");
  select.append(...spec.choices.map((choice) => element("option", choice)));
  return select;
}

function numberInput(spec) {
  const input = element("input");
  input.type = "number";
  input.step = spec.kind === "int" ? "1" : "any";
  // Only real limits: min = null would become the text "null".
  if (spec.minimum !== null) {
    input.min = String(spec.minimum);
  }
  if (spec.maximum !== null) {
    input.max = String(spec.maximum);
  }
  input.required = true;
  return input;
}
