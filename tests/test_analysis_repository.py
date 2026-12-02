"""Data access layer: the means per country and indicator, computed by PostgreSQL
(seeded test schema)."""

from decimal import Decimal

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.domain import CountryValue, IndicatorInfo
from app.models import Indicator, Observation, ResidenceArea, Sex
from app.repositories.analysis_repository import AnalysisRepository

AIR_POLLUTION_DEATHS = "SDGAIRBODA"  # seeded in tests/conftest.py
PM25 = "EN.ATM.PM25.MC.M3"
EUROPE = "Europe & Central Asia"


@pytest.fixture
def repository(seeded: Session) -> AnalysisRepository:
    """The seed, plus a PM2.5 value for Kosovo (a country without a region) and an
    urban PM2.5 value for Romania, which is not a whole-country value."""
    pm25_id = seeded.scalar(select(Indicator.indicator_id).where(Indicator.code == PM25))
    seeded.add_all(
        [
            Observation(
                country_iso3="XKX", indicator_id=pm25_id, year=2017, sex=Sex.BOTH,
                value=Decimal("20.0"),
            ),
            Observation(
                country_iso3="ROU", indicator_id=pm25_id, year=2018, sex=Sex.BOTH,
                residence_area=ResidenceArea.URBAN, value=Decimal("40.0"),
            ),
        ]
    )
    seeded.flush()
    return AnalysisRepository(seeded)


def test_find_indicator(repository: AnalysisRepository) -> None:
    assert repository.find_indicator(PM25) == IndicatorInfo(
        PM25, "PM2.5 air pollution, mean annual exposure", "µg/m³"
    )
    assert repository.find_indicator("NOPE") is None


def test_one_mean_per_country_and_indicator(repository: AnalysisRepository) -> None:
    means = repository.country_means((AIR_POLLUTION_DEATHS, PM25), 2015, 2019)

    # Ordered by country name, then indicator code. Romania's deaths: (70.3 + 67.8) / 2;
    # its male, female and urban values are left out, and Kenya's PM2.5 has no value.
    assert means == [
        CountryValue("FRA", "France", EUROPE, PM25, pytest.approx(11.2)),
        CountryValue("FRA", "France", EUROPE, AIR_POLLUTION_DEATHS, pytest.approx(18.3)),
        CountryValue("KEN", "Kenya", "Sub-Saharan Africa", AIR_POLLUTION_DEATHS,
                     pytest.approx(69.1)),
        CountryValue("XKX", "Kosovo", None, PM25, pytest.approx(20.0)),
        CountryValue("ROU", "Romania", EUROPE, PM25, pytest.approx(16.4)),
        CountryValue("ROU", "Romania", EUROPE, AIR_POLLUTION_DEATHS,
                     pytest.approx(69.05)),
    ]


def test_only_the_chosen_years_and_indicators(repository: AnalysisRepository) -> None:
    means = repository.country_means((AIR_POLLUTION_DEATHS,), 2016, 2016)

    assert means == [
        CountryValue("ROU", "Romania", EUROPE, AIR_POLLUTION_DEATHS, pytest.approx(70.3))
    ]
    assert repository.country_means(("NOPE",), 2000, 2024) == []
