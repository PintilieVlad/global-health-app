// Model (client) of the analysis page: the defaults of the forms.
// No DOM and no fetch.

// The question of the plan (docs/lab5_results.md): clean cooking fuels and the
// death rate attributed to air pollution, with GDP per capita as the control.
export const DEFAULT_X = "EG.CFT.ACCS.ZS";
export const DEFAULT_Y = "SH.STA.AIRP.P5";
export const DEFAULT_CONTROL = "NY.GDP.PCAP.CD";
export const NO_CONTROL = "";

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
