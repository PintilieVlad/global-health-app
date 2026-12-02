"""About 180 synthetic countries for the classification tests (no database).

As in the real data, poorer countries start with more PM2.5, and richer countries, and
countries where more people cook with clean fuels, cut their exposure more; there is
noise on top. Somewhat fewer than half of them cut it by at least 10%. A model can learn
which ones, but not perfectly.
"""

import random

from app.domain import CountryValue
from app.services.classification_service import END_PERIOD, PM25_CODE, START_PERIOD

N_COUNTRIES = 180
CLEAN_COOKING_CODE = "EG.CFT.ACCS.ZS"
GDP_CODE = "NY.GDP.PCAP.CD"
# Every MISSING_EVERY-th country has no clean-cooking value, for the imputer.
MISSING_EVERY = 25


def synthetic_countries(
    n: int = N_COUNTRIES, seed: int = 1
) -> dict[tuple[int, int], list[CountryValue]]:
    """The country means of each period: the features at the start, and PM2.5 at the
    start and at the end."""
    rng = random.Random(seed)
    start_rows, end_rows = [], []
    for i in range(n):
        log_gdp = rng.uniform(2.6, 5.0)
        clean_cooking = min(100.0, max(0.0, 10 + 38 * (log_gdp - 2.6) + rng.gauss(0, 12)))
        start_pm25 = min(100.0, max(5.0, 50 - 12 * (log_gdp - 2.6) + rng.gauss(0, 8)))
        drop_percent = -8 + 10 * (log_gdp - 2.6) + 0.15 * (clean_cooking - 50) + rng.gauss(0, 6)
        start = {GDP_CODE: 10**log_gdp, CLEAN_COOKING_CODE: clean_cooking, PM25_CODE: start_pm25}
        if i % MISSING_EVERY == 0:
            del start[CLEAN_COOKING_CODE]
        iso3, name = f"C{i:03}", f"Country {i}"
        start_rows += [CountryValue(iso3, name, "R", code, value) for code, value in start.items()]
        end_rows.append(
            CountryValue(iso3, name, "R", PM25_CODE, start_pm25 * (1 - drop_percent / 100))
        )
    return {START_PERIOD: start_rows, END_PERIOD: end_rows}


class SyntheticRepository:
    """Stands in for AnalysisRepository.country_means(): the rows of the asked period."""

    def __init__(self, rows_by_period=None) -> None:
        self._rows_by_period = synthetic_countries() if rows_by_period is None else rows_by_period

    def country_means(self, indicator_codes, first_year, last_year):
        rows = self._rows_by_period[(first_year, last_year)]
        return [row for row in rows if row.indicator_code in indicator_codes]
