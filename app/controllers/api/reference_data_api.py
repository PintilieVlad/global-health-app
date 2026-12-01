"""REST controller for the lookup lists a client needs to build its filters.

The resources are read-only, so every route is a GET: safe (it changes nothing on the
server) and idempotent, so browsers and proxies may repeat or cache it. The lists come
from the same ObservationService as the filters of the server-side page.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.controllers.api.schemas import CountryResponse, IndicatorResponse, SexResponse
from app.dependencies import get_observation_service
from app.services.observation_service import ObservationService

router = APIRouter(prefix="/api", tags=["reference data"])

Service = Annotated[ObservationService, Depends(get_observation_service)]


@router.get("/regions")
def list_regions(service: Service) -> list[str]:
    """The World Bank region names, sorted."""
    return list(service.list_regions())


@router.get("/countries")
def list_countries(
    service: Service,
    region: Annotated[
        str | None, Query(description="Exact region name, e.g. Europe & Central Asia")
    ] = None,
) -> list[CountryResponse]:
    """All countries sorted by name, or only those in ``region``. An unknown region
    gives an empty list."""
    return [CountryResponse.from_option(c) for c in service.list_countries(region)]


@router.get("/indicators")
def list_indicators(service: Service) -> list[IndicatorResponse]:
    """The indicators, sorted by name."""
    return [IndicatorResponse.from_option(i) for i in service.list_indicators()]


@router.get("/sexes")
def list_sexes(service: Service) -> list[SexResponse]:
    """The sex codes an average can be asked for, with their labels."""
    return [SexResponse.from_option(s) for s in service.list_sexes()]
