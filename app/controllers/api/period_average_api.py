"""REST controller for one indicator and the averages of its values per period.

``GET /api/indicators/{indicator_code}`` reads one indicator: the code in the path
identifies the resource. ``GET /api/indicators/{indicator_code}/period-averages`` reads a
sub-resource of it, and its query string (``?country=ROU&country=FRA``) only narrows the
answer. The service's domain errors become HTTP status codes here, in the presentation
layer: an unknown indicator is 404 Not Found, and a query that cannot be answered is 422
Unprocessable Content.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.controllers.api.schemas import IndicatorDetailResponse, PeriodAveragesResponse
from app.dependencies import get_period_average_service
from app.domain import PeriodAverageQuery
from app.models import Sex
from app.services.period_average_service import (
    DEFAULT_FIRST_YEAR,
    DEFAULT_LAST_YEAR,
    DEFAULT_PERIOD_YEARS,
    InvalidQueryError,
    PeriodAverageService,
    UnknownIndicatorError,
)

# No router-wide tag: the OpenAPI page lists the single indicator with the other
# reference data, and the averages under their own heading.
router = APIRouter(prefix="/api")

Service = Annotated[PeriodAverageService, Depends(get_period_average_service)]

UNKNOWN_INDICATOR = {status.HTTP_404_NOT_FOUND: {"description": "Unknown indicator code"}}


def period_average_query(
    indicator_code: str,
    country: Annotated[
        list[str] | None, Query(description="ISO3 code; repeat it for more countries")
    ] = None,
    first_year: int = DEFAULT_FIRST_YEAR,
    last_year: int = DEFAULT_LAST_YEAR,
    period_years: Annotated[int, Query(ge=1)] = DEFAULT_PERIOD_YEARS,
    sex: Annotated[
        Sex, Query(description="BTSX (both sexes), MLE (male) or FMLE (female)")
    ] = Sex.BOTH,
) -> PeriodAverageQuery:
    """The query string as a domain query. FastAPI already answers 422 for malformed
    values (text where a year is expected, period_years below 1, an unknown sex code)."""
    return PeriodAverageQuery(
        indicator_code=indicator_code,
        # A country repeated in the URL is still one series; the order is kept.
        country_iso3s=tuple(dict.fromkeys(country or ())),
        first_year=first_year,
        last_year=last_year,
        period_years=period_years,
        sex=sex,
    )


@router.get(
    "/indicators/{indicator_code}",
    tags=["reference data"],
    responses=UNKNOWN_INDICATOR,
)
def get_indicator(indicator_code: str, service: Service) -> IndicatorDetailResponse:
    """One indicator: its code, name and unit of measure."""
    try:
        indicator = service.get_indicator(indicator_code)
    except UnknownIndicatorError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return IndicatorDetailResponse.from_domain(indicator)


@router.get(
    "/indicators/{indicator_code}/period-averages",
    tags=["period averages"],
    responses={
        **UNKNOWN_INDICATOR,
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Invalid query, e.g. first_year after last_year"
        },
    },
)
def get_period_averages(
    query: Annotated[PeriodAverageQuery, Depends(period_average_query)],
    service: Service,
) -> PeriodAveragesResponse:
    """The indicator's average per country for each period of ``period_years`` years
    (values of one sex, both sexes by default, for the whole country; rounded to 2
    decimals; ``null`` where a country has no value in a period). Countries without any
    value are left out."""
    try:
        report = service.get_report(query)
    except UnknownIndicatorError as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except InvalidQueryError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)
        ) from error
    return PeriodAveragesResponse.from_domain(report)
