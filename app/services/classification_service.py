"""Service layer: classify countries by how much their exposure to PM2.5 fell.

The cases are countries. The question: from a country's PM2.5 exposure, access to clean
cooking and wealth at the start (2000-2004), can we tell whether its PM2.5 exposure fell
by at least a threshold (10% by default) by 2015-2019? The target y is 1 when the mean
exposure of the end period is at least that much lower than the mean of the start
period. The features X are averaged over the start period only, so no information from
the future leaks in. Averaging each period is more robust than a single year, because
many countries miss some years.

One evaluation uses one of the validation methods of the course:
- hold-out: one train/test split;
- leave-one-out (LOO): every country, predicted by a model trained on all the others.
"""

from enum import StrEnum
from time import perf_counter
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.model_selection import LeaveOneOut, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline

from app.domain import (
    ClassificationRequest,
    ClassificationResult,
    CountryPrediction,
    ImputerStrategy,
    Validation,
)
from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.ml.algorithms import ALGORITHMS, Algorithm, build_pipeline
from app.ml.metrics import binary_metrics
from app.repositories.analysis_repository import AnalysisRepository
from app.services.analysis_table import LOG10_INDICATORS, analysis_table, log10

PM25_CODE = "EN.ATM.PM25.MC.M3"  # PM2.5 air pollution, mean annual exposure (µg/m³)
START_PERIOD = (2000, 2004)
END_PERIOD = (2015, 2019)
FEATURES = {  # code -> label shown on the page; all averaged over START_PERIOD
    PM25_CODE: "PM2.5 exposure (µg/m³)",
    "EG.CFT.ACCS.ZS": "Access to clean cooking fuels (% of population)",
    "NY.GDP.PCAP.CD": "GDP per capita (log10)",
}
# The threshold: the drop of the exposure, in % of its start value. 10% splits the
# countries about in half (94 of 200 in my data). A drop cannot reach 100%.
DEFAULT_THRESHOLD = 10.0
MAX_THRESHOLD = 100.0
# Hold-out: the share of the countries kept for the test, enough to test on and enough
# left to learn from.
DEFAULT_TEST_SIZE = 0.2
MIN_TEST_SIZE = 0.1
MAX_TEST_SIZE = 0.5
DEFAULT_RANDOM_STATE = 42  # any fixed number gives the same split on every run
NUMBER_OF_CLASSES = 2  # fell by at least the threshold, or not
PERCENT = 100
MILLISECONDS_PER_SECOND = 1000


class _Outcome(NamedTuple):
    """What one validation method gives back: the real class of each evaluated country
    and the predicted class."""

    actual: pd.Series
    predicted: np.ndarray


class ClassificationService:
    def __init__(self, repository: AnalysisRepository) -> None:
        self._repository = repository

    def algorithms(self) -> tuple[Algorithm, ...]:
        return tuple(ALGORITHMS.values())

    def evaluate(self, request: ClassificationRequest) -> ClassificationResult:
        """Runs one evaluation; raises UnknownAlgorithmError or InvalidQueryError."""
        algorithm = ALGORITHMS.get(request.algorithm)
        if algorithm is None:
            raise UnknownAlgorithmError(f"unknown algorithm {request.algorithm!r}")
        parameters = algorithm.parse(request.parameters)
        _validate(request)
        X, y, names = self.dataset(request)
        pipeline = build_pipeline(
            algorithm,
            parameters,
            imputer_strategy=request.imputer_strategy,
            scale=request.scale,
        )

        started = perf_counter()
        try:
            if request.validation == Validation.HOLDOUT:
                outcome = _holdout(pipeline, X, y, request)
            else:  # Validation.LOO
                outcome = _leave_one_out(pipeline, X, y)
        except ValueError as error:
            # scikit-learn refuses data it cannot split or learn from: for example a
            # class with a single country, which a stratified split cannot divide and
            # which leaves a training part with one class only.
            raise InvalidQueryError(f"cannot evaluate with these settings: {error}") from error
        duration_ms = round((perf_counter() - started) * MILLISECONDS_PER_SECOND)

        return ClassificationResult(
            algorithm=algorithm.key,
            parameters=parameters,
            validation=request.validation,
            n_countries=len(y),
            n_positive=int(y.sum()),
            n_evaluated=len(outcome.actual),
            metrics=binary_metrics(outcome.actual, outcome.predicted),
            predictions=tuple(
                CountryPrediction(iso3, names[iso3], int(actual), int(predicted))
                for iso3, actual, predicted in zip(
                    outcome.actual.index, outcome.actual, outcome.predicted
                )
            ),
            duration_ms=duration_ms,
        )

    def dataset(
        self, request: ClassificationRequest
    ) -> tuple[pd.DataFrame, pd.Series, dict[str, str]]:
        """Features X, target y (1 = the exposure fell by at least the threshold) and the
        country names, all indexed by ISO3 code.

        Countries without the target (no PM2.5 exposure in one of the periods) are
        dropped: there is nothing to learn from or to check against. Countries with some
        missing features are kept: the imputer of the pipeline fills them in. Imputing
        here, before the split, would also use the test countries: a quiet leakage.
        """
        feature_codes = _feature_codes(request)
        start = self._period_table(tuple(dict.fromkeys((*feature_codes, PM25_CODE))),
                                   START_PERIOD)
        end = self._period_table((PM25_CODE,), END_PERIOD)
        # A start value of 0 would divide by zero: no target for that country.
        start_exposure = start[PM25_CODE].where(start[PM25_CODE] > 0)
        drop = (start_exposure - end[PM25_CODE]) / start_exposure * PERCENT
        countries = start.assign(drop=drop).dropna(subset=["drop"])

        X = countries[list(feature_codes)].dropna(how="all")
        for code in LOG10_INDICATORS & set(X.columns):
            X[code] = log10(X[code])
        y = (countries.loc[X.index, "drop"] >= request.threshold).astype(int)
        names = countries["country_name"].to_dict()
        if y.nunique() < NUMBER_OF_CLASSES:
            raise InvalidQueryError(
                f"threshold {request.threshold:g}% leaves only one class"
            )
        return X, y, names

    def _period_table(
        self, codes: tuple[str, ...], period: tuple[int, int]
    ) -> pd.DataFrame:
        """The country names and the given indicators averaged over the period, one row
        per country indexed by ISO3 code (NaN when missing)."""
        first_year, last_year = period
        country_means = self._repository.country_means(codes, first_year, last_year)
        return (
            analysis_table(country_means)
            .reset_index()
            .set_index("country_iso3")
            .reindex(columns=["country_name", *codes])
        )


# --- the validation methods: each returns an _Outcome -----------------------------


def _holdout(
    pipeline: Pipeline, X: pd.DataFrame, y: pd.Series, request: ClassificationRequest
) -> _Outcome:
    """One split: train on most countries, predict the others."""
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=request.test_size,
        random_state=request.random_state,
        stratify=y if request.stratify else None,
    )
    pipeline.fit(X_train, y_train)
    return _Outcome(actual=y_test, predicted=pipeline.predict(X_test))


def _leave_one_out(pipeline: Pipeline, X: pd.DataFrame, y: pd.Series) -> _Outcome:
    """Every country, predicted by a model trained on all the others."""
    predicted = cross_val_predict(pipeline, X, y, cv=LeaveOneOut())
    return _Outcome(actual=y, predicted=predicted)


# --- the request ---------------------------------------------------------------------


def _feature_codes(request: ClassificationRequest) -> tuple[str, ...]:
    """Each requested feature once, in the order asked."""
    return tuple(dict.fromkeys(request.feature_codes))


def _validate(request: ClassificationRequest) -> None:
    """The checks of the request, before any data is read. The REST layer already
    checks the shape and the fixed ranges; the service checks again for any other
    caller."""
    if not request.feature_codes:
        raise InvalidQueryError("choose at least one feature")
    unknown = [code for code in request.feature_codes if code not in FEATURES]
    if unknown:
        raise InvalidQueryError(f"unknown features: {', '.join(unknown)}")
    if not 0 < request.threshold < MAX_THRESHOLD:
        raise InvalidQueryError(
            f"threshold must be above 0 and below {MAX_THRESHOLD:g}%"
        )
    _check_choice("validation", request.validation, Validation)
    _check_choice("imputer_strategy", request.imputer_strategy, ImputerStrategy)
    if request.validation == Validation.HOLDOUT and not (
        MIN_TEST_SIZE <= request.test_size <= MAX_TEST_SIZE
    ):
        raise InvalidQueryError(
            f"test_size must be between {MIN_TEST_SIZE} and {MAX_TEST_SIZE}"
        )


def _check_choice(name: str, value: str, choices: type[StrEnum]) -> None:
    if value not in choices:
        raise InvalidQueryError(f"{name} must be one of: {', '.join(choices)}")
