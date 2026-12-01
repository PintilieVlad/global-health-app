"""Service layer: averages of an indicator per period of years, per country.

Example: the chronic respiratory disease death rate averaged over 2000-2004, 2005-2009,
... for a few European countries, laid out so that a client can draw it as a table or a
chart. The service holds the rules; it knows nothing about HTTP, so its errors are plain
exceptions that a controller maps to status codes.
"""

import math
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain import IndicatorInfo, PeriodAverage, PeriodAverageQuery
from app.models import ResidenceArea
from app.repositories.period_average_repository import PeriodAverageRepository

# The years the ETL keeps (etl/clean.py drops the other years).
DEFAULT_FIRST_YEAR = 2000
DEFAULT_LAST_YEAR = 2024
DEFAULT_PERIOD_YEARS = 5
# Keep a chart readable and a request cheap.
MAX_COUNTRIES = 20
MAX_PERIODS = 100
AVERAGE_PRECISION = Decimal("0.01")
# Only the values of one sex (query.sex, both sexes by default) and of the whole country
# are averaged, so a male and a female value (or an urban and a rural one) never count
# as two observations of the same year.
AVERAGED_AREA = ResidenceArea.TOTAL


class UnknownIndicatorError(LookupError):
    """No indicator has the requested code."""


class InvalidQueryError(ValueError):
    """The query cannot be answered as asked (for example, the years are reversed)."""


@dataclass(frozen=True)
class Period:
    """The years from ``start`` to ``end``, both included."""

    start: int
    end: int

    @property
    def label(self) -> str:
        return str(self.start) if self.start == self.end else f"{self.start}–{self.end}"


@dataclass(frozen=True)
class CountrySeries:
    """One country's averages, one per period of the report, in the same order;
    ``None`` where the country has no value in that period."""

    country_iso3: str
    country_name: str
    averages: tuple[Decimal | None, ...]


@dataclass(frozen=True)
class PeriodAverageReport:
    indicator: IndicatorInfo
    periods: tuple[Period, ...]
    series: tuple[CountrySeries, ...]


class PeriodAverageService:
    def __init__(self, repository: PeriodAverageRepository) -> None:
        self._repository = repository

    def get_indicator(self, code: str) -> IndicatorInfo:
        """The indicator with this code. Raises UnknownIndicatorError if there is none."""
        indicator = self._repository.find_indicator(code)
        if indicator is None:
            raise UnknownIndicatorError(f"unknown indicator {code!r}")
        return indicator

    def get_report(self, query: PeriodAverageQuery) -> PeriodAverageReport:
        """Averages per period for the countries of ``query`` that have data, sorted by
        country name.

        Raises InvalidQueryError for a query that cannot be answered, and
        UnknownIndicatorError for an unknown indicator code.
        """
        _validate(query)
        indicator = self.get_indicator(query.indicator_code)

        periods = _periods(query)
        averages = self._repository.average_by_period(
            query, residence_area=AVERAGED_AREA
        )
        return PeriodAverageReport(
            indicator=indicator, periods=periods, series=_series(periods, averages)
        )


def _validate(query: PeriodAverageQuery) -> None:
    if query.period_years < 1:
        raise InvalidQueryError(
            f"period_years must be at least 1, got {query.period_years}"
        )
    if query.first_year > query.last_year:
        raise InvalidQueryError(
            f"first_year {query.first_year} is after last_year {query.last_year}"
        )
    if len(query.country_iso3s) > MAX_COUNTRIES:
        raise InvalidQueryError(
            f"at most {MAX_COUNTRIES} countries, got {len(query.country_iso3s)}"
        )
    period_count = math.ceil(
        (query.last_year - query.first_year + 1) / query.period_years
    )
    if period_count > MAX_PERIODS:
        raise InvalidQueryError(f"at most {MAX_PERIODS} periods, got {period_count}")


def _periods(query: PeriodAverageQuery) -> tuple[Period, ...]:
    """The periods from first_year to last_year; the last one may be shorter."""
    return tuple(
        Period(start, min(start + query.period_years - 1, query.last_year))
        for start in range(query.first_year, query.last_year + 1, query.period_years)
    )


def _series(
    periods: tuple[Period, ...], averages: list[PeriodAverage]
) -> tuple[CountrySeries, ...]:
    """Turns the (country, period) rows into one series per country, keeping the
    repository's order of the countries. Every series has one value per period, so all
    series have the same length."""
    names: dict[str, str] = {}
    by_country: dict[str, dict[int, Decimal]] = {}
    for row in averages:
        names[row.country_iso3] = row.country_name
        by_country.setdefault(row.country_iso3, {})[row.period_start] = row.average

    return tuple(
        CountrySeries(
            country_iso3=iso3,
            country_name=names[iso3],
            averages=tuple(_rounded(values.get(period.start)) for period in periods),
        )
        for iso3, values in by_country.items()
    )


def _rounded(average: Decimal | None) -> Decimal | None:
    if average is None:
        return None
    # Half up, as people round by hand (Decimal rounds half to even by default).
    return average.quantize(AVERAGE_PRECISION, rounding=ROUND_HALF_UP)
