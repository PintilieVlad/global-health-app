// Model (client) of the analysis page: the defaults of the forms, and the shaping of
// each API answer into a table and a summary line. No DOM and no fetch.

import { MISSING, isMissing } from "./format.js";

// The question of the plan (docs/lab5_results.md): clean cooking fuels and the
// death rate attributed to air pollution, with GDP per capita as the control.
export const DEFAULT_X = "EG.CFT.ACCS.ZS";
export const DEFAULT_Y = "SH.STA.AIRP.P5";
export const DEFAULT_CONTROL = "NY.GDP.PCAP.CD";
export const NO_CONTROL = "";

// Decimals shown: correlations and slopes are often small numbers; p-values below
// 0.001 are shown as "< 0.001".
const COEFFICIENT_DECIMALS = 3;
const P_VALUE_DECIMALS = 3;
const SMALLEST_P_VALUE_SHOWN = 0.001;

/** ``code`` if the API lists it, otherwise the first indicator that is not ``other``. */
export function preferredIndicator(indicators, code, other = null) {
  if (indicators.some((indicator) => indicator.code === code)) {
    return code;
  }
  return indicators.find((indicator) => indicator.code !== other)?.code ?? null;
}

/** The selected x, y and control of the form when the page opens. */
export function defaultChoices(indicators) {
  const x = preferredIndicator(indicators, DEFAULT_X);
  const y = preferredIndicator(indicators, DEFAULT_Y, x);
  const hasControl = indicators.some((indicator) => indicator.code === DEFAULT_CONTROL);
  return { x, y, control: hasControl ? DEFAULT_CONTROL : NO_CONTROL };
}

export function formatCoefficient(value) {
  return isMissing(value) ? MISSING : value.toFixed(COEFFICIENT_DECIMALS);
}

/** "p = 0.042", or "p < 0.001". */
export function formatPValue(pValue) {
  if (isMissing(pValue)) {
    return MISSING;
  }
  return pValue < SMALLEST_P_VALUE_SHOWN
    ? `p < ${SMALLEST_P_VALUE_SHOWN}`
    : `p = ${pValue.toFixed(P_VALUE_DECIMALS)}`;
}

/** "-1.810 (95%: -1.957 to -1.662)" */
export function formatSlope(slope) {
  const interval = `${formatCoefficient(slope.ci_low)} to ${formatCoefficient(slope.ci_high)}`;
  return `${formatCoefficient(slope.value)} (95%: ${interval})`;
}

/** The name of an indicator as it entered the model: GDP per capita as log10. */
function variableName(indicator, isLog) {
  return isLog ? `log10 of ${indicator.name}` : indicator.name;
}

/** Each analysis turns its answer into {head, rows, summary}. */
export function relationshipTable(answer) {
  const correlation = ({ coefficient, p_value: pValue }) =>
    `${formatCoefficient(coefficient)} (${formatPValue(pValue)})`;
  const rows = [
    ["Countries", String(answer.n)],
    ["Pearson r", correlation(answer.pearson)],
    ["Spearman ρ", correlation(answer.spearman)],
    ["Slope of y on x", formatSlope(answer.slope)],
  ];
  if (answer.controlled_slope) {
    const control = variableName(answer.control_indicator, answer.log_control);
    rows.push([`Slope of x, with the control (${control})`, formatSlope(answer.controlled_slope)]);
  }
  const x = variableName(answer.x_indicator, answer.log_x);
  const y = variableName(answer.y_indicator, answer.log_y);
  return {
    head: ["Statistic", "Value"],
    rows,
    summary: `${answer.n} countries with all the values. x: ${x}; y: ${y}.`,
  };
}
