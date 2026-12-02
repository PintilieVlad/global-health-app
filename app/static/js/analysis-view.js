// View (client) of the analysis page: fills the forms. It never fetches data and
// decides nothing.

import { element } from "./dom.js";

export class AnalysisView {
  constructor(root) {
    this.root = root;
    // One <section> per analysis, each with its form, status, chart and table.
    this.panels = [...root.querySelectorAll("section[data-analysis]")];
  }

  /** The options [[value, label], ...] of every select named ``name``. */
  renderOptions(name, options, selectedValue) {
    for (const select of this.root.querySelectorAll(`select[name="${name}"]`)) {
      select.replaceChildren(
        ...options.map(([value, label]) => {
          const option = element("option", label);
          option.value = value;
          option.selected = value === selectedValue;
          return option;
        }),
      );
    }
  }

  showStatus(panel, message, { isError = false } = {}) {
    const status = panel.querySelector(".status");
    status.textContent = message;
    status.classList.toggle("error", isError);
  }
}
