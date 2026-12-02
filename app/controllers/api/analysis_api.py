"""REST controller: the statistics of the analysis page, each with its Plotly figure.

``GET /api/analysis/relationship?x=EG.CFT.ACCS.ZS&y=SH.STA.AIRP.P5&control=NY.GDP.PCAP.CD``
only reads data, so it is a GET request, and the query string says what to compute. The
answer holds the numbers and the figure, which the browser draws as it is.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.controllers.api import figures
from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import RelationshipResponse
from app.dependencies import get_analysis_service
from app.domain import RelationshipQuery
from app.services.analysis_service import (
    DEFAULT_FIRST_YEAR,
    DEFAULT_LAST_YEAR,
    AnalysisService,
)

router = APIRouter(prefix="/api/analysis", tags=["analysis"])

Service = Annotated[AnalysisService, Depends(get_analysis_service)]


@router.get(
    "/relationship",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Unknown indicator code"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Invalid query, e.g. x equal to y, or fewer than 5 countries"
        },
    },
)
def get_relationship(
    service: Service,
    x: Annotated[str, Query(description="Indicator code on the x axis")],
    y: Annotated[str, Query(description="Indicator code on the y axis")],
    control: Annotated[
        str | None, Query(description="Optional control indicator code")
    ] = None,
    first_year: int = DEFAULT_FIRST_YEAR,
    last_year: int = DEFAULT_LAST_YEAR,
) -> RelationshipResponse:
    """How y goes with x across countries, each country by its mean over the years:
    Pearson r and Spearman rho with their p-values, the OLS slope of y on x with its
    95% interval, and, with a control, the slope of x among countries with the same
    value of the control. GDP per capita enters as log10."""
    query = RelationshipQuery(
        x_code=x,
        y_code=y,
        first_year=first_year,
        last_year=last_year,
        control_code=control or None,  # an empty form field means "no control"
    )
    with domain_errors_as_http():
        relationship = service.relationship(query)
    return RelationshipResponse.from_domain(
        relationship, figures.scatter_with_line(relationship)
    )
