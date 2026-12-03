// View (client) of the classification page: builds the inputs of the parameters from
// the descriptions the API gives, and draws the result of a run, the runs of this visit
// and the chart that compares them. It never fetches data and decides nothing. Text is
// set with textContent, never innerHTML, so even the help texts of the API cannot
// inject markup.

import { METRICS, formatMetric, misclassified } from "./classification-model.js";
import { PLOT_CONFIG, element } from "./dom.js";

/* global Plotly */

// The comparison chart, styled like the figures the server builds (figures.py): a
// transparent background, so the page's own background shows through, and the petrol
// blue of the pages and a gray, both with a contrast above 4:1 on it. The models are
// blue; the baseline, the reference they are compared with, is gray.
const MODEL_COLOR = "#0b6e8a";
const NEUTRAL = "#767571";
const FONT_FAMILY = '"Atkinson Hyperlegible Next", system-ui, sans-serif';
const GRID = "rgba(128, 128, 128, 0.25)";
const TRANSPARENT = "rgba(0,0,0,0)";
// One row per run: a bar of about 20 px (never more than 24) and the air around it.
const ROW_PX = 28;
const BAR_GAP = 0.3;
const MARGIN = { l: 10, r: 20, t: 34, b: 30 };
const CORNER_RADIUS_PX = 4; // the rounded end of a bar; the base stays square

export class ClassificationView {
  constructor(root) {
    this.form = root.querySelector("#settings");
    this.algorithmSelect = root.querySelector("#algorithm");
    this.parameters = root.querySelector("#parameters");
    this.validationSelect = this.form.elements.validation;
    this.holdoutSettings = root.querySelector("#holdout-settings");
    this.runButton = this.form.querySelector('button[type="submit"]');
    this.status = root.querySelector(".status");
    this.result = root.querySelector("#result");
    this.runsTable = root.querySelector("#runs");
    this.chart = root.querySelector("#comparison");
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

  onSubmit(handler) {
    this.form.addEventListener("submit", (event) => {
      event.preventDefault();
      handler();
    });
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

  /** The raw form values: strings, and booleans for the checkboxes. */
  readForm() {
    const fields = this.form.elements;
    const parameters = {};
    for (const input of this.parameters.querySelectorAll("input, select")) {
      parameters[input.name] = input.value;
    }
    return {
      algorithm: fields.algorithm.value,
      parameters,
      threshold: fields.threshold.value,
      scale: fields.scale.checked,
      imputerStrategy: fields.imputer_strategy.value,
      validation: fields.validation.value,
      testSize: fields.test_size.value,
      randomState: fields.random_state.value,
      stratify: fields.stratify.checked,
    };
  }

  setRunning(running) {
    this.runButton.disabled = running;
    this.runButton.setAttribute("aria-busy", String(running));
  }

  showStatus(message, { isError = false } = {}) {
    this.status.textContent = message;
    this.status.classList.toggle("error", isError);
  }

  /** The confusion matrix, the metrics and the countries the model got wrong. */
  renderResult(result, threshold) {
    const { metrics } = result;
    const confusion = element("table");
    headed(confusion, ["", "Predicted: fell", "Predicted: did not fall"], [
      row([element("th", "Actually fell"), `TP ${metrics.tp}`, `FN ${metrics.fn}`]),
      row([element("th", "Actually did not fall"), `FP ${metrics.fp}`, `TN ${metrics.tn}`]),
    ]);
    const metricsTable = element("table");
    headed(
      metricsTable,
      ["Metric", "Value"],
      METRICS.map(([key, label]) => row([label, numberCell(formatMetric(metrics[key]))])),
    );
    const grid = element("div");
    grid.className = "grid";
    grid.append(confusion, metricsTable);

    const facts = [
      `${result.n_evaluated} of ${result.n_countries} countries evaluated.`,
      `${result.n_positive} of the ${result.n_countries} fell by at least ${threshold}%.`,
      `Computed in ${result.duration_ms} ms.`,
    ];
    const wrong = misclassified(result);
    const details = element("details");
    details.append(
      element("summary", `Countries the model got wrong (${wrong.length})`),
      element("p", wrong.map(describePrediction).join("; ") || "None."),
    );
    this.result.replaceChildren(element("p", facts.join(" ")), grid, details);
  }

  /**
   * The runs of this visit. ``changes`` maps the id of a ticked run to the names of the
   * settings to mark; ``onToggle(id, selected)`` is called when a run is ticked or
   * unticked.
   */
  renderRuns(runs, changes, onToggle) {
    const rows = runs.map((run) => {
      const changed = changes.get(run.id) ?? new Set();
      const checkbox = element("input");
      checkbox.type = "checkbox";
      checkbox.checked = run.selected;
      checkbox.setAttribute("aria-label", `Compare run ${run.id}`);
      checkbox.addEventListener("change", () => onToggle(run.id, checkbox.checked));
      const settings = element("td");
      for (const [name, value] of Object.entries(run.settings)) {
        settings.append(element(changed.has(name) ? "mark" : "span", `${name}=${value}`), " ");
      }
      return row([
        checkbox,
        `#${run.id}`,
        settings,
        ...METRICS.map(([key]) => numberCell(formatMetric(run.result.metrics[key]))),
      ]);
    });
    headed(this.runsTable, ["", "Run", "Settings", ...METRICS.map(([, label]) => label)], rows);
  }

  /** One panel per metric, one bar per ticked run; nothing when no run is ticked. */
  renderComparison(data) {
    if (data.labels.length === 0) {
      Plotly.purge(this.chart);
      return;
    }
    const colors = data.baseline.map((isBaseline) => (isBaseline ? NEUTRAL : MODEL_COLOR));
    const traces = data.metrics.map((metric, index) => ({
      type: "bar",
      orientation: "h",
      x: metric.values,
      y: data.labels,
      xaxis: axisId("x", index),
      yaxis: "y",
      name: metric.label,
      marker: { color: colors, cornerradius: CORNER_RADIUS_PX },
      hovertemplate: `%{y}<br>${metric.label}: %{x:.1%}<extra></extra>`,
    }));
    Plotly.react(this.chart, traces, comparisonLayout(data), PLOT_CONFIG);
  }
}

// --- the comparison chart ------------------------------------------------------------

/** "x", "x2", "x3"…: the id of the axis of panel ``index``. */
function axisId(letter, index) {
  return index === 0 ? letter : `${letter}${index + 1}`;
}

function comparisonLayout(data) {
  const panels = data.metrics.length;
  const layout = {
    height: MARGIN.t + MARGIN.b + data.labels.length * ROW_PX,
    margin: MARGIN,
    bargap: BAR_GAP,
    showlegend: false,
    paper_bgcolor: TRANSPARENT,
    plot_bgcolor: TRANSPARENT,
    font: { color: NEUTRAL, family: FONT_FAMILY },
    // Side by side, sharing the axis of the runs, so each run is one row across them.
    grid: {
      rows: 1,
      columns: panels,
      subplots: [data.metrics.map((_, index) => `${axisId("x", index)}y`)],
      xgap: 0.2,
    },
    yaxis: { type: "category", autorange: "reversed", automargin: true, fixedrange: true },
    annotations: [],
  };
  data.metrics.forEach((metric, index) => {
    const x = axisId("x", index);
    layout[`xaxis${index === 0 ? "" : index + 1}`] = {
      range: [0, 1],
      dtick: 0.5,
      tickformat: ".0%",
      gridcolor: GRID,
      zeroline: false,
      fixedrange: true,
    };
    // The name of the metric above its panel.
    layout.annotations.push({
      text: metric.label,
      xref: `${x} domain`,
      yref: "paper",
      x: 0,
      y: 1,
      xanchor: "left",
      yanchor: "bottom",
      showarrow: false,
    });
    // A metric that is not defined (a division by zero) has no bar: say so, so the
    // missing bar is not read as 0%.
    metric.values.forEach((value, runIndex) => {
      if (value === null) {
        layout.annotations.push({
          text: "— not defined",
          xref: x,
          yref: "y",
          x: 0,
          y: data.labels[runIndex],
          xanchor: "left",
          showarrow: false,
        });
      }
    });
  });
  return layout;
}

// --- tables --------------------------------------------------------------------------

function row(cells, cellTag = "td") {
  const tr = element("tr");
  tr.append(...cells.map((cell) => (cell instanceof Node ? cell : element(cellTag, cell))));
  return tr;
}

function headed(table, head, rows) {
  const thead = element("thead");
  thead.append(row(head, "th"));
  const tbody = element("tbody");
  tbody.append(...rows);
  table.replaceChildren(thead, tbody);
}

function numberCell(text) {
  const cell = element("td", text);
  cell.className = "number";
  return cell;
}

function classLabel(fell) {
  return fell ? "fell" : "did not fall";
}

/** "Chad (fell, predicted did not fall)". */
function describePrediction(prediction) {
  return `${prediction.country_name} (${classLabel(prediction.actual)}, ` +
    `predicted ${classLabel(prediction.predicted)})`;
}

// --- the inputs of the parameters ----------------------------------------------------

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
