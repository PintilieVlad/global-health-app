// Shared by the views (client): building elements and drawing Plotly charts.

/**
 * A new element with its text. The text is set with textContent, never with
 * innerHTML, so data from the API cannot inject markup or scripts.
 */
export function element(tag, text = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

// How every Plotly chart of the pages behaves: it follows the width of the page,
// and the Plotly logo is left out of its toolbar.
export const PLOT_CONFIG = { responsive: true, displaylogo: false };
