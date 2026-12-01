"""Data access layer: per-period averages of an indicator, computed by PostgreSQL.

The database averages the values and returns one row per country and period, instead of
sending every observation to Python.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import IndicatorInfo, PeriodAverage, PeriodAverageQuery
from app.models import Country, Indicator, Observation, ResidenceArea, Sex


class PeriodAverageRepository:
    """Reads indicators and averages their observations per country and period."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        query = select(Indicator.code, Indicator.name, Indicator.unit).where(
            Indicator.code == code
        )
        row = self._session.execute(query).mappings().one_or_none()
        return IndicatorInfo(**row) if row is not None else None

    def average_by_period(
        self, query: PeriodAverageQuery, *, sex: Sex, residence_area: ResidenceArea
    ) -> list[PeriodAverage]:
        """One average per country and period that has at least one value, ordered by
        country name, then period. Missing values are skipped, not counted as zero."""
        # Every year gets the first year of its period: with first_year=2000 and
        # period_years=5, the year 2013 gets 2000 + (13 // 5) * 5 = 2010. The WHERE
        # clause keeps only years from first_year on, so the division is never negative.
        period_start = (
            query.first_year
            + (Observation.year - query.first_year)
            // query.period_years
            * query.period_years
        )
        # The period is computed in a subquery and grouped outside it: PostgreSQL cannot
        # tell that the same expression, with fresh bound parameters in GROUP BY, is the
        # one in SELECT.
        bucketed = (
            select(
                Observation.country_iso3,
                period_start.label("period_start"),
                Observation.value,
            )
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code == query.indicator_code,
                Observation.country_iso3.in_(query.country_iso3s),
                Observation.year.between(query.first_year, query.last_year),
                Observation.sex == sex,
                Observation.residence_area == residence_area,
                Observation.value.is_not(None),
            )
            .subquery()
        )
        averages = (
            select(
                Country.iso3.label("country_iso3"),
                Country.name.label("country_name"),
                bucketed.c.period_start,
                func.avg(bucketed.c.value).label("average"),
                func.count().label("observation_count"),
            )
            .select_from(bucketed)
            .join(Country, Country.iso3 == bucketed.c.country_iso3)
            .group_by(Country.iso3, Country.name, bucketed.c.period_start)
            .order_by(Country.name, bucketed.c.period_start)
        )
        return [
            PeriodAverage(**row) for row in self._session.execute(averages).mappings()
        ]
