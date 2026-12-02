"""Service layer: the relationship between two indicators, with a fake repository and
data whose answer is known in advance. No database."""

import math

import pytest

from app.domain import CountryValue, IndicatorInfo, RelationshipQuery
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.services.analysis_service import AnalysisService

GDP = "NY.GDP.PCAP.CD"  # always used as log10
INDICATORS = {
    code: IndicatorInfo(code, f"Indicator {code}", "units")
    for code in ("X", "Y", "Z", GDP)
}


class FakeRepository:
    """Returns the given rows of the asked indicators, and records the calls."""

    def __init__(self, rows: list[CountryValue]) -> None:
        self._rows = rows
        self.calls: list[tuple[tuple[str, ...], int, int]] = []

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        return INDICATORS.get(code)

    def country_means(
        self, indicator_codes: tuple[str, ...], first_year: int, last_year: int
    ) -> list[CountryValue]:
        self.calls.append((indicator_codes, first_year, last_year))
        return [row for row in self._rows if row.indicator_code in indicator_codes]


def _rows(code: str, values: list[float], region: str = "R") -> list[CountryValue]:
    """One value per country C0, C1, ... of one indicator."""
    return [
        CountryValue(f"C{i}", f"Country {i}", region, code, value)
        for i, value in enumerate(values)
    ]


def _relationship(rows: list[CountryValue], **query_fields):
    fields = {"x_code": "X", "y_code": "Y", "first_year": 2015, "last_year": 2019}
    return AnalysisService(FakeRepository(rows)).relationship(
        RelationshipQuery(**(fields | query_fields))
    )


def test_a_clear_falling_relationship() -> None:
    xs = [10, 20, 30, 40, 50, 60, 70, 80]
    noise = [0.4, -0.3, 0.2, -0.1, 0.3, -0.4, 0.1, -0.2]
    rows = _rows("X", xs) + _rows("Y", [100 - 1.5 * x + e for x, e in zip(xs, noise)])

    result = _relationship(rows)

    assert result.pearson.coefficient < -0.99
    assert result.pearson.p_value < 0.001
    assert result.spearman.coefficient == pytest.approx(-1.0)
    assert result.slope.value == pytest.approx(-1.5, abs=0.02)
    # The 95% interval of the slope does not contain 0: a clear relation.
    assert result.slope.ci_low < result.slope.value < result.slope.ci_high < 0
    assert result.controlled_slope is None
    assert len(result.points) == len(xs)


def test_the_control_removes_a_confounded_slope() -> None:
    # y depends only on z; x also follows z. The simple slope of y on x is large, but
    # among countries with the same z, x says nothing about y.
    rows = []
    for i in range(30):
        z = i / 3
        rows += [
            CountryValue(f"C{i}", "n", "R", "X", z + (i % 3) * 0.5),
            CountryValue(f"C{i}", "n", "R", "Y", 2 * z + ((i * 7) % 5) * 0.1),
            CountryValue(f"C{i}", "n", "R", "Z", z),
        ]

    result = _relationship(rows, control_code="Z")

    assert result.slope.value > 1.5
    assert abs(result.controlled_slope.value) < 0.2
    assert result.control_indicator == INDICATORS["Z"]


def test_gdp_per_capita_enters_as_log10() -> None:
    gdp = [500, 1_000, 5_000, 10_000, 50_000, 100_000]
    rows = _rows(GDP, gdp) + _rows("Y", [10 + 5 * math.log10(value) for value in gdp])

    result = _relationship(rows, x_code=GDP)

    # Exactly linear in log10(GDP): 5 more per ten times richer.
    assert result.log_x is True
    assert result.log_y is False
    assert result.slope.value == pytest.approx(5.0)
    assert result.points[0].x == pytest.approx(math.log10(500))


def test_countries_without_all_the_values_are_left_out() -> None:
    rows = _rows("X", [1, 2, 3, 4, 5, 6, 7]) + _rows("Y", [2, 4, 5, 9, 11, 12])

    result = _relationship(rows)

    # C6 has x but no y.
    assert [point.country_iso3 for point in result.points] == [f"C{i}" for i in range(6)]


def test_the_years_and_the_indicators_reach_the_repository() -> None:
    repository = FakeRepository(
        _rows("X", [1, 2, 3, 4, 5]) + _rows("Y", [1, 3, 2, 5, 4]) + _rows("Z", [1, 1, 2, 3, 2])
    )

    AnalysisService(repository).relationship(RelationshipQuery("X", "Y", 2010, 2014, "Z"))

    assert repository.calls == [(("X", "Y", "Z"), 2010, 2014)]


@pytest.mark.parametrize(
    ("query_fields", "message"),
    [
        ({"first_year": 2020, "last_year": 2019}, "first_year 2020 is after last_year 2019"),
        ({"y_code": "X"}, "x and y must be different indicators"),
        ({"control_code": "Y"}, "the control must differ from x and y"),
    ],
)
def test_invalid_queries(query_fields: dict, message: str) -> None:
    with pytest.raises(InvalidQueryError, match=message):
        _relationship(_rows("X", [1, 2, 3, 4, 5]) + _rows("Y", [1, 2, 3, 4, 5]), **query_fields)


def test_too_few_countries() -> None:
    rows = _rows("X", [1, 2, 3, 4]) + _rows("Y", [2, 4, 6, 8])

    with pytest.raises(InvalidQueryError, match="only 4 countries have all the values"):
        _relationship(rows)


def test_an_indicator_with_one_value_everywhere() -> None:
    rows = _rows("X", [5, 5, 5, 5, 5]) + _rows("Y", [1, 2, 3, 4, 5])

    with pytest.raises(InvalidQueryError, match="x has the same value in every country"):
        _relationship(rows)


def test_unknown_indicator() -> None:
    with pytest.raises(UnknownIndicatorError, match="unknown indicator 'NOPE'"):
        _relationship([], y_code="NOPE")
