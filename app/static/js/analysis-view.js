// View (client) of the analysis page: fills the forms and draws each result, a table
// and the Plotly figure of the server. It never fetches data and decides nothing.

import { PLOT_CONFIG, element } from "./dom.js";

/* global Plotly */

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

  onSubmit(panel, handler) {
    panel.querySelector("form").addEventListener("submit", (event) => {
      event.preventDefault();
      handler();
    });
  }

  /** The form's fields; their names are the query parameters of the API. */
  formParams(panel) {
    return new URLSearchParams(new FormData(panel.querySelector("form")));
  }

  setRunning(panel, running) {
    const button = panel.querySelector('button[type="submit"]');
    button.disabled = running;
    button.setAttribute("aria-busy", String(running));
  }

  showStatus(panel, message, { isError = false } = {}) {
    const status = panel.querySelector(".status");
    status.textContent = message;
    status.classList.toggle("error", isError);
  }

  showResult(panel, table, figure) {
    this.showStatus(panel, table.summary);
    renderTable(panel.querySelector("table"), table);
    // The figure was built on the server with plotly.py: it is drawn as it is.
    Plotly.react(panel.querySelector(".chart"), figure.data, figure.layout, PLOT_CONFIG);
  }

  clearResult(panel) {
    panel.querySelector("table").replaceChildren();
    Plotly.purge(panel.querySelector(".chart"));
  }
}

function renderTable(table, { head, rows }) {
  const headRow = element("tr");
  headRow.append(...head.map((name) => element("th", name)));
  const thead = element("thead");
  thead.append(headRow);
  const tbody = element("tbody");
  tbody.append(
    ...rows.map((cells) => {
      const row = element("tr");
      row.append(
        ...cells.map((cell, index) => {
          const td = element("td", cell);
          if (index > 0) {
            td.className = "number";
          }
          return td;
        }),
      );
      return row;
    }),
  );
  table.replaceChildren(thead, tbody);
}
