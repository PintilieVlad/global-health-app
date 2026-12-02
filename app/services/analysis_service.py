"""Service layer: statistics on the countries' indicator values, each country counted
once, by its mean over the chosen years.

Relationship (SciPy and statsmodels): how y goes with x across countries. Pearson r and
Spearman rho measure how closely they go together; the slope of an ordinary least
squares (OLS) line says how much y changes when x grows by one unit. With a control
variable, the slope of x compares countries that have the same value of the control,
which shows how much of the simple relation came from the control (confounding).
"""

import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.regression.linear_model import RegressionResultsWrapper

from app.domain import (
    Correlation,
    IndicatorInfo,
    Relationship,
    RelationshipPoint,
    RelationshipQuery,
    SlopeEstimate,
)
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.repositories.analysis_repository import AnalysisRepository
from app.services.analysis_table import LOG10_INDICATORS, analysis_table, log10

# Each country counts once: by default, its mean over these years, the last five before
# COVID-19.
DEFAULT_FIRST_YEAR = 2015
DEFAULT_LAST_YEAR = 2019
# A line or a correlation through fewer countries says nothing.
MIN_COUNTRIES_PER_RELATIONSHIP = 5


class AnalysisService:
    def __init__(self, repository: AnalysisRepository) -> None:
        self._repository = repository

    def relationship(self, query: RelationshipQuery) -> Relationship:
        """Correlations of x and y, and the OLS slope of y on x, alone and with the
        control variable. Raises InvalidQueryError or UnknownIndicatorError."""
        _validate(query)
        x_indicator = self._indicator(query.x_code)
        y_indicator = self._indicator(query.y_code)
        control_indicator = (
            self._indicator(query.control_code) if query.control_code else None
        )

        pairs = self._pairs(query)
        if len(pairs) < MIN_COUNTRIES_PER_RELATIONSHIP:
            raise InvalidQueryError(
                f"only {len(pairs)} countries have all the values; "
                f"at least {MIN_COUNTRIES_PER_RELATIONSHIP} are needed"
            )
        for column in ("x", "y"):
            if pairs[column].nunique() < 2:
                raise InvalidQueryError(f"{column} has the same value in every country")

        pearson = stats.pearsonr(pairs["x"], pairs["y"])
        spearman = stats.spearmanr(pairs["x"], pairs["y"])
        # Written as in R: statsmodels adds the intercept and names the coefficients
        # after the columns.
        simple_fit = smf.ols("y ~ x", data=pairs).fit()
        controlled_fit = (
            smf.ols("y ~ x + control", data=pairs).fit() if query.control_code else None
        )
        return Relationship(
            x_indicator=x_indicator,
            y_indicator=y_indicator,
            control_indicator=control_indicator,
            log_x=query.x_code in LOG10_INDICATORS,
            log_y=query.y_code in LOG10_INDICATORS,
            log_control=query.control_code in LOG10_INDICATORS,
            pearson=Correlation(float(pearson.statistic), float(pearson.pvalue)),
            spearman=Correlation(float(spearman.statistic), float(spearman.pvalue)),
            intercept=float(simple_fit.params["Intercept"]),
            slope=_coefficient(simple_fit, "x"),
            controlled_slope=(
                _coefficient(controlled_fit, "x") if controlled_fit is not None else None
            ),
            points=tuple(
                RelationshipPoint(
                    country.country_iso3,
                    country.country_name,
                    country.region,
                    float(country.x),
                    float(country.y),
                )
                for country in pairs.itertuples()
            ),
        )

    def _pairs(self, query: RelationshipQuery) -> pd.DataFrame:
        """Columns x, y and, if asked, control: one row per country that has all of
        them. The indicators in LOG10_INDICATORS enter as log10."""
        column_names = {query.x_code: "x", query.y_code: "y"}
        if query.control_code:
            column_names[query.control_code] = "control"
        country_means = self._repository.country_means(
            tuple(column_names), query.first_year, query.last_year
        )
        pairs = (
            analysis_table(country_means)
            .reindex(columns=list(column_names))  # an indicator without data -> NaN
            .rename(columns=column_names)
            .reset_index()
        )
        for code, column in column_names.items():
            if code in LOG10_INDICATORS:
                pairs[column] = log10(pairs[column])
        # A country missing x, y or the control gives no point.
        return pairs.dropna(subset=list(column_names.values())).reset_index(drop=True)

    def _indicator(self, code: str) -> IndicatorInfo:
        indicator = self._repository.find_indicator(code)
        if indicator is None:
            raise UnknownIndicatorError(f"unknown indicator {code!r}")
        return indicator


def _validate(query: RelationshipQuery) -> None:
    if query.first_year > query.last_year:
        raise InvalidQueryError(
            f"first_year {query.first_year} is after last_year {query.last_year}"
        )
    if query.x_code == query.y_code:
        raise InvalidQueryError("x and y must be different indicators")
    if query.control_code in (query.x_code, query.y_code):
        raise InvalidQueryError("the control must differ from x and y")


def _coefficient(fit: RegressionResultsWrapper, name: str) -> SlopeEstimate:
    """One coefficient of a fitted regression with its 95% confidence interval."""
    ci_low, ci_high = fit.conf_int().loc[name]  # 95% by default
    return SlopeEstimate(
        value=float(fit.params[name]), ci_low=float(ci_low), ci_high=float(ci_high)
    )
