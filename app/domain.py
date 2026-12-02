"""Plain data types passed between the repository, service and controller layers.

They keep SQLAlchemy rows out of the services and templates, and HTTP request objects
out of the services and repositories. frozen=True makes them read-only, so no layer can
change what another layer sent it.
"""

from dataclasses import dataclass
from decimal import Decimal

from app.models import ResidenceArea, Sex


@dataclass(frozen=True)
class ObservationCriteria:
    """Filters for observations; ``None`` means "do not filter on this"."""

    country_iso3: str | None = None
    indicator_code: str | None = None
    region: str | None = None
    year_from: int | None = None
    year_to: int | None = None
    sex: Sex | None = None


@dataclass(frozen=True)
class ObservationListItem:
    """One entry of the observations list: an observation joined with its country
    and indicator details, ready to show."""

    country_name: str
    country_iso3: str
    region: str | None
    indicator_code: str
    indicator_name: str
    unit: str | None
    year: int
    sex: Sex
    residence_area: ResidenceArea
    value: Decimal | None


@dataclass(frozen=True)
class Option:
    """One choice in a filter drop-down list."""

    value: str
    label: str


@dataclass(frozen=True)
class FilterOptions:
    """All the lists of the filter form."""

    countries: tuple[Option, ...]
    indicators: tuple[Option, ...]
    regions: tuple[str, ...]
    sexes: tuple[Option, ...]


@dataclass(frozen=True)
class IndicatorInfo:
    """An indicator's code, name and unit of measure."""

    code: str
    name: str
    unit: str | None


@dataclass(frozen=True)
class PeriodAverageQuery:
    """Which values to average: one indicator, some countries, and the years from
    ``first_year`` to ``last_year`` split into periods of ``period_years`` years (the
    last period may be shorter). Only the values of ``sex`` are averaged."""

    indicator_code: str
    country_iso3s: tuple[str, ...]
    first_year: int
    last_year: int
    period_years: int
    sex: Sex = Sex.BOTH


@dataclass(frozen=True)
class PeriodAverage:
    """The average of one country's values over the period that starts in
    ``period_start``, as computed by the database."""

    country_iso3: str
    country_name: str
    period_start: int
    average: Decimal
    observation_count: int


@dataclass(frozen=True)
class CountryValue:
    """The mean of one indicator for one country over the chosen years."""

    country_iso3: str
    country_name: str
    region: str | None
    indicator_code: str
    value: float


@dataclass(frozen=True)
class SlopeEstimate:
    """The slope of a regression line fitted by ordinary least squares (OLS), with its
    95% confidence interval: if the interval does not contain 0, the effect is clear."""

    value: float
    ci_low: float
    ci_high: float


@dataclass(frozen=True)
class Correlation:
    """A correlation coefficient, from -1 through 0 (no relation) to 1, and its
    p-value: the chance of a coefficient at least this far from 0 if there were no
    relation at all."""

    coefficient: float
    p_value: float


@dataclass(frozen=True)
class RelationshipQuery:
    """How y goes with x across countries, each country by its mean over the years;
    optionally with a control variable."""

    x_code: str
    y_code: str
    first_year: int
    last_year: int
    control_code: str | None = None


@dataclass(frozen=True)
class RelationshipPoint:
    country_iso3: str
    country_name: str
    region: str
    x: float
    y: float


@dataclass(frozen=True)
class Relationship:
    x_indicator: IndicatorInfo
    y_indicator: IndicatorInfo
    control_indicator: IndicatorInfo | None
    # Which variables entered as log10 (GDP per capita does).
    log_x: bool
    log_y: bool
    log_control: bool
    pearson: Correlation
    spearman: Correlation
    intercept: float
    slope: SlopeEstimate
    # The slope of x when the control is in the model too: y ~ x + control.
    controlled_slope: SlopeEstimate | None
    points: tuple[RelationshipPoint, ...]


# A value of an algorithm parameter, for example k = 5 or kernel = "rbf".
ParameterValue = int | float | str


@dataclass(frozen=True)
class BinaryMetrics:
    """The confusion matrix of a binary classifier and its ratios; ``None`` where a
    ratio would divide by zero (for example, the precision of a model that flags no
    country)."""

    tp: int
    tn: int
    fp: int
    fn: int
    sensitivity: float | None
    specificity: float | None
    precision: float | None
    npv: float | None
    accuracy: float | None
