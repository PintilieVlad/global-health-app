"""Service layer: the wide table (one row per country, one column per indicator) and
the log10 of the skewed indicators. No database."""

import math

import pandas as pd

from app.domain import CountryValue
from app.services.analysis_table import NO_REGION, analysis_table, log10


def test_long_rows_become_one_row_per_country() -> None:
    table = analysis_table(
        [
            CountryValue("FRA", "France", "Europe & Central Asia", "PM25", 11.2),
            CountryValue("FRA", "France", "Europe & Central Asia", "DEATHS", 18.3),
            CountryValue("KEN", "Kenya", "Sub-Saharan Africa", "DEATHS", 69.1),
        ]
    )

    assert list(table.index) == [
        ("FRA", "France", "Europe & Central Asia"),
        ("KEN", "Kenya", "Sub-Saharan Africa"),
    ]
    assert table.loc[("FRA", "France", "Europe & Central Asia"), "PM25"] == 11.2
    assert table.loc[("KEN", "Kenya", "Sub-Saharan Africa"), "DEATHS"] == 69.1
    # Kenya has no PM2.5 value: NaN, not 0.
    assert math.isnan(table.loc[("KEN", "Kenya", "Sub-Saharan Africa"), "PM25"])


def test_a_country_without_a_region_keeps_its_row() -> None:
    table = analysis_table([CountryValue("XKX", "Kosovo", None, "PM25", 20.0)])

    assert list(table.index) == [("XKX", "Kosovo", NO_REGION)]


def test_log10_turns_values_that_are_not_positive_into_nan() -> None:
    logged = log10(pd.Series([100.0, 1000.0, 0.0, -5.0]))

    assert list(logged[:2]) == [2.0, 3.0]
    assert logged[2:].isna().all()
