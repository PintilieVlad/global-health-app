"""Data access layer: per-period averages computed by PostgreSQL (seeded test schema)."""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import IndicatorInfo, PeriodAverage, PeriodAverageQuery
from app.models import Indicator, Observation, ResidenceArea, Sex
from app.repositories.period_average_repository import PeriodAverageRepository

AIR_POLLUTION_DEATHS = "SDGAIRBODA"  # seeded in tests/conftest.py
WHOLE_COUNTRY = {"residence_area": ResidenceArea.TOTAL}


@pytest.fixture
def repository(seeded: Session) -> PeriodAverageRepository:
    """The seed has Romanian both-sexes values for 2016 (70.3) and 2019 (67.8), plus
    male and female values for 2019. This adds 2012 with a value, 2013 without one, and
    an urban-area value for 2019."""
    indicator_id = seeded.scalar(
        select(Indicator.indicator_id).where(Indicator.code == AIR_POLLUTION_DEATHS)
    )
    seeded.add_all(
        Observation(
            country_iso3="ROU",
            indicator_id=indicator_id,
            year=year,
            sex=Sex.BOTH,
            residence_area=area,
            value=value,
        )
        for year, area, value in [
            (2012, ResidenceArea.TOTAL, Decimal("72.4")),
            (2013, ResidenceArea.TOTAL, None),
            (2019, ResidenceArea.URBAN, Decimal("80.0")),
        ]
    )
    seeded.flush()
    return PeriodAverageRepository(seeded)


def _query(
    countries: tuple[str, ...], sex: Sex = Sex.BOTH, **years: int
) -> PeriodAverageQuery:
    years = {"first_year": 2000, "last_year": 2024, "period_years": 5} | years
    return PeriodAverageQuery(
        indicator_code=AIR_POLLUTION_DEATHS, country_iso3s=countries, sex=sex, **years
    )


def test_find_indicator(repository: PeriodAverageRepository) -> None:
    assert repository.find_indicator(AIR_POLLUTION_DEATHS) == IndicatorInfo(
        AIR_POLLUTION_DEATHS,
        "Age-standardized death rate attributed to air pollution",
        "per 100,000 population",
    )
    assert repository.find_indicator("NOPE") is None


def test_averages_per_country_and_period(repository: PeriodAverageRepository) -> None:
    averages = repository.average_by_period(_query(("ROU", "FRA")), **WHOLE_COUNTRY)

    # Ordered by country name, then period. The 2013 row has no value; the male,
    # female and urban rows are not part of the both-sexes, whole-country average.
    assert [
        (a.country_iso3, a.country_name, a.period_start, a.observation_count)
        for a in averages
    ] == [
        ("FRA", "France", 2015, 1),
        ("ROU", "Romania", 2010, 1),
        ("ROU", "Romania", 2015, 2),
    ]
    # (70.3 + 67.8) / 2 = 69.05
    assert [a.average for a in averages] == [
        Decimal("18.3"),
        Decimal("72.4"),
        Decimal("69.05"),
    ]


def test_periods_start_at_first_year(repository: PeriodAverageRepository) -> None:
    averages = repository.average_by_period(
        _query(("ROU",), first_year=2011, period_years=4), **WHOLE_COUNTRY
    )

    # 2012 is in 2011-2014, 2016 in 2015-2018, 2019 in 2019-2022.
    assert [(a.period_start, a.average) for a in averages] == [
        (2011, Decimal("72.4")),
        (2015, Decimal("70.3")),
        (2019, Decimal("67.8")),
    ]


def test_years_outside_the_range_are_ignored(
    repository: PeriodAverageRepository,
) -> None:
    averages = repository.average_by_period(
        _query(("ROU",), first_year=2013, last_year=2018), **WHOLE_COUNTRY
    )

    assert averages == [PeriodAverage("ROU", "Romania", 2013, Decimal("70.3"), 1)]


def test_only_the_requested_countries_sex_and_area(
    repository: PeriodAverageRepository,
) -> None:
    assert repository.average_by_period(_query(()), **WHOLE_COUNTRY) == []

    female = repository.average_by_period(
        _query(("ROU", "KEN"), sex=Sex.FEMALE), **WHOLE_COUNTRY
    )
    urban = repository.average_by_period(
        _query(("ROU",)), residence_area=ResidenceArea.URBAN
    )

    assert [(a.country_iso3, a.average) for a in female] == [("ROU", Decimal("52.1"))]
    assert [(a.country_iso3, a.average) for a in urban] == [("ROU", Decimal("80.0"))]
