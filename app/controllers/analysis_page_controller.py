"""Controller for the analysis page shell.

Like the Lab 4 page, the page is filled in the browser from the REST API: this route
sends only the forms, with the default years, and needs no service or database. The
figures are built on the server with plotly.py and drawn in the browser by plotly.js.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.templating import PLOTLY_JS, templates
from app.services.analysis_service import DEFAULT_FIRST_YEAR, DEFAULT_LAST_YEAR

# An HTML page, so it is left out of the OpenAPI description of the JSON API.
router = APIRouter(include_in_schema=False)


@router.get("/analysis", response_class=HTMLResponse)
def show_analysis(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "analysis.html",
        {
            "plotly_js": PLOTLY_JS,
            "first_year": DEFAULT_FIRST_YEAR,
            "last_year": DEFAULT_LAST_YEAR,
        },
    )
