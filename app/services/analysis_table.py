"""Service layer: the table that the statistics start from.

The database stores the data in long format: one row per country, indicator, year and
sex. Statistics need a wide table: one row per country (the unit of analysis) and one
column per indicator (the variables).
"""

import numpy as np
import pandas as pd

from app.domain import CountryValue

NO_REGION = "(no region)"
# Skewed indicators, always used as log10. GDP per capita goes from a few hundred to
# more than 100,000 US$, so a few rich countries would decide a line on their own; in
# log10, one unit means ten times richer.
LOG10_INDICATORS = frozenset({"NY.GDP.PCAP.CD"})


def analysis_table(rows: list[CountryValue]) -> pd.DataFrame:
    """Long rows -> one row per country, one column per indicator, indexed by ISO3
    code, name and region. A country without a value for an indicator gets NaN there.
    """
    long = pd.DataFrame(
        rows,
        columns=["country_iso3", "country_name", "region", "indicator_code", "value"],
    )
    # pandas leaves out the rows whose index contains None, so a country without a
    # region (Kosovo, in my data) would silently disappear from the table.
    long = long.fillna({"region": NO_REGION})
    return long.pivot(
        index=["country_iso3", "country_name", "region"],
        columns="indicator_code",
        values="value",
    )


def log10(values: pd.Series) -> pd.Series:
    """log10 of the values. It is defined only above 0, so other values become NaN,
    like a missing value."""
    return np.log10(values.where(values > 0))
