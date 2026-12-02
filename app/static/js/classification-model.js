// Model (client) of the classification page: turns the form into the JSON body of the
// API, keeps the runs of this visit, finds the settings that differ between runs and
// prepares the data of the comparison chart. No DOM, no fetch, no colors.

import { MISSING, isMissing } from "./format.js";

// The metrics of a run, in the order of the tables and of the chart.
export const METRICS = [
  ["accuracy", "Accuracy"],
  ["sensitivity", "Sensitivity"],
  ["specificity", "Specificity"],
  ["precision", "Precision (PPV)"],
  ["npv", "NPV"],
];

// The key of the baseline in GET /api/ml/algorithms: the reference every model is
// compared with.
export const BASELINE = "dummy";

const percent = new Intl.NumberFormat("en", {
  style: "percent",
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});

/** 0.685 -> "68.5%"; null (a division by zero on the server) -> "—". */
export function formatMetric(value) {
  return isMissing(value) ? MISSING : percent.format(value);
}

/**
 * One parameter value from the text of its input, checked against its description.
 * The browser checks for convenience; the server checks again.
 */
export function parseParameter(spec, text) {
  if (spec.kind === "choice") {
    if (!spec.choices.includes(text)) {
      throw new Error(`${spec.label} must be one of: ${spec.choices.join(", ")}`);
    }
    return text;
  }
  const value = Number(text);
  if (text.trim() === "" || !Number.isFinite(value)) {
    throw new Error(`${spec.label} must be a number`);
  }
  if (spec.kind === "int" && !Number.isInteger(value)) {
    throw new Error(`${spec.label} must be a whole number`);
  }
  // A missing limit arrives as null, and `value > null` would compare with 0.
  const tooSmall = spec.minimum !== null && value < spec.minimum;
  const tooLarge = spec.maximum !== null && value > spec.maximum;
  if (tooSmall || tooLarge) {
    throw new Error(`${spec.label} must be ${allowedRange(spec)}`);
  }
  return value;
}

/** The limits in words; a parameter may have only one of them. */
function allowedRange(spec) {
  if (spec.minimum !== null && spec.maximum !== null) {
    return `between ${spec.minimum} and ${spec.maximum}`;
  }
  return spec.minimum !== null ? `at least ${spec.minimum}` : `at most ${spec.maximum}`;
}

/**
 * The JSON body of POST /api/ml/classification/evaluations from the raw form values
 * (strings, and booleans for the checkboxes). Throws an Error with a message for the
 * user when a value is wrong. The settings of hold-out are sent only with hold-out.
 */
export function buildRequest(algorithm, form) {
  const parameters = Object.fromEntries(
    algorithm.parameters.map((spec) => [spec.name, parseParameter(spec, form.parameters[spec.name])]),
  );
  const request = {
    algorithm: algorithm.key,
    parameters,
    threshold: Number(form.threshold),
    scale: form.scale,
    imputer_strategy: form.imputerStrategy,
    validation: form.validation,
  };
  if (form.validation === "holdout") {
    Object.assign(request, {
      test_size: Number(form.testSize),
      random_state: Number(form.randomState),
      stratify: form.stratify,
    });
  }
  return request;
}

/** The settings of a request as one flat {name: value} object, for the runs table. */
export function settingsOf(request) {
  const { algorithm, parameters, ...otherSettings } = request;
  return { algorithm, ...parameters, ...otherSettings };
}

/** The runs of this visit, in memory only: reloading the page starts a new list. */
export class RunHistory {
  constructor() {
    this.runs = [];
    this.nextId = 1;
  }

  add(request, result) {
    const run = { id: this.nextId++, request, result, selected: true, settings: settingsOf(request) };
    this.runs.push(run);
    return run;
  }

  toggle(id, selected) {
    const run = this.runs.find((candidate) => candidate.id === id);
    if (run) {
      run.selected = selected;
    }
  }

  selected() {
    return this.runs.filter((run) => run.selected);
  }
}

/**
 * For each run (by id), the names of the settings that changed since the run before it
 * in ``runs``; none for the first. The view marks them, so it is clear what each run
 * changed. A setting the run before did not have (k after the baseline) counts as
 * changed.
 */
export function changedSettings(runs) {
  return new Map(
    runs.map((run, index) => {
      const before = runs[index - 1];
      const changed = before
        ? Object.keys(run.settings).filter(
          (name) => String(run.settings[name]) !== String(before.settings[name] ?? MISSING),
        )
        : [];
      return [run.id, new Set(changed)];
    }),
  );
}

/** "#2 knn": how a run is named in the chart. */
export function runLabel(run) {
  return `#${run.id} ${run.settings.algorithm}`;
}

/**
 * The data of the comparison chart: one row per run, one panel per metric. The view
 * decides how it looks.
 */
export function comparisonData(runs) {
  return {
    labels: runs.map(runLabel),
    baseline: runs.map((run) => run.settings.algorithm === BASELINE),
    metrics: METRICS.map(([key, label]) => ({
      label,
      values: runs.map((run) => run.result.metrics[key]),
    })),
  };
}

/** The countries the model got wrong. */
export function misclassified(result) {
  return result.predictions.filter((prediction) => prediction.actual !== prediction.predicted);
}
