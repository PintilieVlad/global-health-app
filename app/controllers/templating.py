"""The Jinja2 templates of the presentation layer (autoescaping is on for .html files)."""

from pathlib import Path

from fastapi.templating import Jinja2Templates
from plotly.offline import get_plotlyjs_version

templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "templates")

# The plotly.js version that matches the installed Python package, so the figures built
# on the server are always drawn by a compatible library.
PLOTLY_JS = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
