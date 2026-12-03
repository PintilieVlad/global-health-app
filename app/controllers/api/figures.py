"""Presentation: the analysis results as Plotly figures.

A Plotly figure is a JSON document with two parts: ``data``, a list of traces (here,
scatter traces), and ``layout`` (axes, legend). The Python library builds it on the
server; plotly.js draws it in the browser, and adds zoom, hover and the export to PNG.
The service computes the numbers and knows nothing about colors or axes.
"""

import json
import textwrap
from typing import Any

import plotly.graph_objects as go

from app.domain import IndicatorInfo, Relationship

# One color for every country: the figure is about the relationship, and seven region
# colors would be hard to tell apart, above all with a color vision deficiency. The
# region of each country is in its hover text. The petrol blue of the pages
# (app/static/css/app.css) and the gray keep a contrast above 4:1 with the page
# background (#f3f6f8); the figure background is transparent, so the page's own
# background shows through.
POINT_COLOR = "#0b6e8a"
NEUTRAL = "#767571"  # the line, the text and the axes
# The typeface of the pages, so the figure reads like the rest of the page.
FONT_FAMILY = '"Atkinson Hyperlegible Next", system-ui, sans-serif'
# 10 px, so that a dot of 8 px remains inside the 2 px ring that the analysis page
# draws around each point.
POINT_SIZE_PX = 10
GRID = "rgba(128, 128, 128, 0.25)"
CHART_HEIGHT_PX = 520
LAYOUT: dict[str, Any] = {
    "height": CHART_HEIGHT_PX,
    "margin": {"l": 70, "r": 20, "t": 20, "b": 70},
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "font": {"color": NEUTRAL, "family": FONT_FAMILY},
    "legend": {"orientation": "h", "y": -0.22},
    "xaxis": {"gridcolor": GRID, "zeroline": False},
    "yaxis": {"gridcolor": GRID, "zeroline": False},
}
# Axis titles longer than this are broken into lines, so they are not cut off.
X_TITLE_WIDTH = 90
Y_TITLE_WIDTH = 55


def to_json(figure: go.Figure) -> dict[str, Any]:
    # to_json() converts the NumPy values; json.loads() gives plain dicts and lists.
    return json.loads(figure.to_json())


def axis_title(indicator: IndicatorInfo, log: bool = False, width: int = X_TITLE_WIDTH) -> str:
    title = f"{indicator.name} ({indicator.unit})" if indicator.unit else indicator.name
    if log:
        title = f"log10 of {title}"
    return "<br>".join(textwrap.wrap(title, width))


def scatter_with_line(relationship: Relationship) -> dict[str, Any]:
    """One point per country and the OLS line of the service, so that the chart and the
    table always show the same model."""
    points = relationship.points
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=[point.x for point in points],
            y=[point.y for point in points],
            mode="markers",
            name="Countries",
            marker={"color": POINT_COLOR, "size": POINT_SIZE_PX},
            text=[point.country_name for point in points],
            customdata=[point.region for point in points],
            hovertemplate=(
                "%{text} (%{customdata})<br>x = %{x:.2f}<br>y = %{y:.2f}<extra></extra>"
            ),
        )
    )
    x_values = [point.x for point in points]
    smallest_and_largest_x = [min(x_values), max(x_values)]
    intercept, slope = relationship.intercept, relationship.slope.value
    figure.add_trace(
        go.Scatter(
            x=smallest_and_largest_x,
            y=[intercept + slope * x for x in smallest_and_largest_x],
            mode="lines",
            line={"color": NEUTRAL, "width": 2},
            name=f"OLS line: y = {intercept:.2f} {'+' if slope >= 0 else '−'} {abs(slope):.2f}·x",
            hoverinfo="skip",
        )
    )
    figure.update_layout(
        **LAYOUT,
        xaxis_title=axis_title(relationship.x_indicator, relationship.log_x),
        yaxis_title=axis_title(relationship.y_indicator, relationship.log_y, Y_TITLE_WIDTH),
    )
    return to_json(figure)
