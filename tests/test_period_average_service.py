"""Service layer: periods, validation, rounding and the per-country series, with an
in-memory repository (no database)."""

from decimal import Decimal

import pytest

from app.domain import IndicatorInfo, PeriodAverage, PeriodAverageQuery
from app.models import ResidenceArea, Sex
from app.services.period_average_service import (
    MAX_COUNTRIES,
    MAX_PERIODS,
    CountrySeries,
    InvalidQueryError,
    Period,
    PeriodAverageService,
    UnknownIndicatorError,
)

CRD_DEATH_RATE = IndicatorInfo(
    "OWID_CRD_DEATH_RATE",
    "Chronic respiratory diseases death rate, age-standardized (WHO Mortality Database)",
    "deaths per 100,000 people",
)


class FakeRepository:
    """Knows one indicator, returns fixed averages and records the calls it receives."""

    def __init__(self, averages: list[PeriodAverage]) -> None:
        self._averages = averages
        self.indicator_lookups: list[str] = []
        self.average_calls: list[tuple[PeriodAverageQuery, ResidenceArea]] = []

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        self.indicator_lookups.append(code)
        return CRD_DEATH_RATE if code == CRD_DEATH_RATE.code else None

    def average_by_period(
        self, query: PeriodAverageQuery, *, residence_area: ResidenceArea
    ) -> list[PeriodAverage]:
        self.average_calls.append((query, residence_area))
        return self._averages


def _query(**overrides) -> PeriodAverageQuery:
    values = {
        "indicator_code": CRD_DEATH_RATE.code,
        "country_iso3s": ("FRA", "ROU"),
        "first_year": 2000,
        "last_year": 2024,
        "period_years": 5,
    } | overrides
    return PeriodAverageQuery(**values)


def test_report_has_one_series_per_country_aligned_with_the_periods() -> None:
    repository = FakeRepository(
        [
            PeriodAverage("FRA", "France", 2000, Decimal("14.3275"), 5),
            PeriodAverage("ROU", "Romania", 2005, Decimal("25.6"), 5),
            PeriodAverage("ROU", "Romania", 2020, Decimal("22.365"), 3),
        ]
    )

    report = PeriodAverageService(repository).get_report(_query())

    assert report.indicator == CRD_DEATH_RATE
    assert report.periods == (
        Period(2000, 2004),
        Period(2005, 2009),
        Period(2010, 2014),
        Period(2015, 2019),
        Period(2020, 2024),
    )
    # Rounded to 2 decimals, half up (22.365 -> 22.37); None where a country has no
    # value in a period, so every series has one value per period.
    assert report.series == (
        CountrySeries("FRA", "France", (Decimal("14.33"), None, None, None, None)),
        CountrySeries(
            "ROU", "Romania", (None, Decimal("25.60"), None, None, Decimal("22.37"))
        ),
    )


@pytest.mark.parametrize("sex", [Sex.BOTH, Sex.MALE, Sex.FEMALE])
def test_the_chosen_sex_and_whole_country_values_are_averaged(sex: Sex) -> None:
    repository = FakeRepository([])
    query = _query(sex=sex)

    PeriodAverageService(repository).get_report(query)

    assert repository.average_calls == [(query, ResidenceArea.TOTAL)]
    assert repository.average_calls[0][0].sex is sex


def test_both_sexes_by_default() -> None:
    assert _query().sex is Sex.BOTH


@pytest.mark.parametrize(
    ("first_year", "last_year", "period_years", "expected"),
    [
        (2000, 2009, 5, [(2000, 2004), (2005, 2009)]),
        (2000, 2001, 5, [(2000, 2001)]),
        (2020, 2020, 1, [(2020, 2020)]),
        (2000, 2006, 3, [(2000, 2002), (2003, 2005), (2006, 2006)]),
        (2000, 2024, 10, [(2000, 2009), (2010, 2019), (2020, 2024)]),
    ],
)
def test_periods_cover_the_years_and_the_last_one_may_be_shorter(
    first_year: int, last_year: int, period_years: int, expected: list[tuple[int, int]]
) -> None:
    query = _query(first_year=first_year, last_year=last_year, period_years=period_years)

    report = PeriodAverageService(FakeRepository([])).get_report(query)

    assert [(period.start, period.end) for period in report.periods] == expected
    assert report.series == ()


@pytest.mark.parametrize(
    ("period", "label"),
    [(Period(2000, 2004), "2000–2004"), (Period(2020, 2020), "2020")],
)
def test_period_label(period: Period, label: str) -> None:
    assert period.label == label


def test_get_indicator() -> None:
    repository = FakeRepository([])

    assert PeriodAverageService(repository).get_indicator(CRD_DEATH_RATE.code) == (
        CRD_DEATH_RATE
    )
    assert repository.indicator_lookups == [CRD_DEATH_RATE.code]


def test_get_unknown_indicator() -> None:
    with pytest.raises(UnknownIndicatorError, match="unknown indicator 'NOPE'"):
        PeriodAverageService(FakeRepository([])).get_indicator("NOPE")


def test_unknown_indicator() -> None:
    repository = FakeRepository([])

    with pytest.raises(UnknownIndicatorError, match="unknown indicator 'NOPE'"):
        PeriodAverageService(repository).get_report(_query(indicator_code="NOPE"))
    assert repository.average_calls == []


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"period_years": 0}, "period_years must be at least 1, got 0"),
        (
            {"first_year": 2010, "last_year": 2009},
            "first_year 2010 is after last_year 2009",
        ),
        (
            {"country_iso3s": tuple(f"C{n:02}" for n in range(MAX_COUNTRIES + 1))},
            f"at most {MAX_COUNTRIES} countries, got {MAX_COUNTRIES + 1}",
        ),
        (
            {"first_year": 1900, "last_year": 2024, "period_years": 1},
            f"at most {MAX_PERIODS} periods, got 125",
        ),
    ],
)
def test_invalid_queries_never_reach_the_repository(
    overrides: dict, message: str
) -> None:
    repository = FakeRepository([])

    with pytest.raises(InvalidQueryError, match=message):
        PeriodAverageService(repository).get_report(_query(**overrides))
    assert repository.indicator_lookups == []
    assert repository.average_calls == []
