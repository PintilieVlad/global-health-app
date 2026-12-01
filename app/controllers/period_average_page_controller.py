"""Controller for the client-side rendered page of averages per period.

It only sends the page shell: empty filters, and later an empty table and an empty chart.
The browser fills them in from the REST API (``app.controllers.api``), so this route needs
no service and no database.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.api import API_DOCS_URL
from app.controllers.templating import templates
from app.services.period_average_service import DEFAULT_FIRST_YEAR, DEFAULT_LAST_YEAR

# An HTML page, so it is left out of the OpenAPI description of the JSON API.
router = APIRouter(include_in_schema=False)

# One distinct line color per country keeps the chart readable; the palette has 8
# (MAX_SELECTED_COUNTRIES in app/static/js/period-averages-model.js).
MAX_CHART_COUNTRIES = 8


@router.get("/period-averages", response_class=HTMLResponse)
def show_period_averages(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "period_averages.html",
        {
            "first_year": DEFAULT_FIRST_YEAR,
            "last_year": DEFAULT_LAST_YEAR,
            "max_countries": MAX_CHART_COUNTRIES,
            "api_docs_url": API_DOCS_URL,
        },
    )
