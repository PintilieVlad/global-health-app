"""Data transfer objects (DTOs): the JSON shapes of the REST API, as pydantic models.

They are the API's public contract and belong to the presentation layer. Each one is
built from a service-layer type with ``from_option()`` or ``from_domain()``, so renaming
a field of a domain dataclass or a database column cannot silently change what the
clients receive; only that method changes. FastAPI also uses them to describe the
answers in the OpenAPI documentation.

The averages are sent as JSON numbers: pydantic would send a ``Decimal`` as a string
("71.01"), and a client could not chart it as it is. Internal fields, such as the number
of observations behind an average, stay on the server.
"""

from decimal import Decimal

from pydantic import BaseModel

from app.domain import IndicatorInfo, Option
from app.services.period_average_service import (
    CountrySeries,
    Period,
    PeriodAverageReport,
)


class CountryResponse(BaseModel):
    iso3: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "CountryResponse":
        return cls(iso3=option.value, name=option.label)


class IndicatorResponse(BaseModel):
    code: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "IndicatorResponse":
        return cls(code=option.value, name=option.label)


class SexResponse(BaseModel):
    code: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "SexResponse":
        return cls(code=option.value, name=option.label)


class IndicatorDetailResponse(BaseModel):
    code: str
    name: str
    unit: str | None

    @classmethod
    def from_domain(cls, indicator: IndicatorInfo) -> "IndicatorDetailResponse":
        return cls(code=indicator.code, name=indicator.name, unit=indicator.unit)


class PeriodResponse(BaseModel):
    start: int
    end: int
    label: str

    @classmethod
    def from_domain(cls, period: Period) -> "PeriodResponse":
        return cls(start=period.start, end=period.end, label=period.label)


class CountrySeriesResponse(BaseModel):
    country_iso3: str
    country_name: str
    averages: list[float | None]

    @classmethod
    def from_domain(cls, series: CountrySeries) -> "CountrySeriesResponse":
        return cls(
            country_iso3=series.country_iso3,
            country_name=series.country_name,
            averages=[_to_number(average) for average in series.averages],
        )


class PeriodAveragesResponse(BaseModel):
    indicator: IndicatorDetailResponse
    periods: list[PeriodResponse]
    series: list[CountrySeriesResponse]

    @classmethod
    def from_domain(cls, report: PeriodAverageReport) -> "PeriodAveragesResponse":
        return cls(
            indicator=IndicatorDetailResponse.from_domain(report.indicator),
            periods=[PeriodResponse.from_domain(period) for period in report.periods],
            series=[CountrySeriesResponse.from_domain(s) for s in report.series],
        )


def _to_number(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None
