"""Data access layer: the values that the statistics start from.

PostgreSQL computes the mean of each indicator per country over the chosen years. As in
Lab 4, only both-sexes and whole-country values are used. Joining ``country`` keeps out
the regional and world aggregates, which are not in that table.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import CountryValue, IndicatorInfo
from app.models import Country, Indicator, Observation, ResidenceArea, Sex


class AnalysisRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_indicator(self, code: str) -> IndicatorInfo | None:
        query = select(Indicator.code, Indicator.name, Indicator.unit).where(
            Indicator.code == code
        )
        row = self._session.execute(query).mappings().one_or_none()
        return IndicatorInfo(**row) if row is not None else None

    def country_means(
        self, indicator_codes: tuple[str, ...], first_year: int, last_year: int
    ) -> list[CountryValue]:
        """One row per country and indicator: the mean over the years from
        ``first_year`` to ``last_year``, ordered by country name, then indicator code.
        A country without any value of an indicator in those years has no row for it.

        A mean over several years is more robust than a single year, because many
        countries miss some years.
        """
        statement = (
            select(
                Country.iso3,
                Country.name,
                Country.region,
                Indicator.code,
                func.avg(Observation.value).label("value"),
            )
            .join(Observation, Observation.country_iso3 == Country.iso3)
            .join(Indicator, Observation.indicator_id == Indicator.indicator_id)
            .where(
                Indicator.code.in_(indicator_codes),
                Observation.year.between(first_year, last_year),
                Observation.sex == Sex.BOTH,
                Observation.residence_area == ResidenceArea.TOTAL,
                Observation.value.is_not(None),
            )
            .group_by(Country.iso3, Country.name, Country.region, Indicator.code)
            .order_by(Country.name, Indicator.code)
        )
        return [
            CountryValue(
                country_iso3=row.iso3,
                country_name=row.name,
                region=row.region,
                indicator_code=row.code,
                value=float(row.value),
            )
            for row in self._session.execute(statement)
        ]
