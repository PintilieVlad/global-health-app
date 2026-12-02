"""Service layer: the data set without leakage, and the evaluations, on about 180
synthetic countries (no database)."""

import pytest
from synthetic_countries import (
    CLEAN_COOKING_CODE,
    MISSING_EVERY,
    N_COUNTRIES,
    SyntheticRepository,
    synthetic_countries,
)

from app.domain import ClassificationRequest, ImputerStrategy, Validation
from app.errors import InvalidQueryError, UnknownAlgorithmError
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    DEFAULT_THRESHOLD,
    END_PERIOD,
    FEATURES,
    PM25_CODE,
    START_PERIOD,
    ClassificationService,
)

# The defaults of the REST body, for a KNN run.
DEFAULT_SETTINGS = {
    "algorithm": "knn",
    "parameters": {},
    "feature_codes": tuple(FEATURES),
    "threshold": DEFAULT_THRESHOLD,
    "scale": True,
    "imputer_strategy": ImputerStrategy.MEDIAN,
    "validation": Validation.HOLDOUT,
    "test_size": DEFAULT_TEST_SIZE,
    "random_state": DEFAULT_RANDOM_STATE,
    "stratify": True,
}


@pytest.fixture(scope="module")
def service() -> ClassificationService:
    return ClassificationService(SyntheticRepository())


def _request(**settings) -> ClassificationRequest:
    return ClassificationRequest(**(DEFAULT_SETTINGS | settings))


def _evaluate(service: ClassificationService, **settings):
    return service.evaluate(_request(**settings))


def test_dataset_has_the_features_and_a_binary_target(
    service: ClassificationService,
) -> None:
    X, y, names = service.dataset(_request())

    assert list(X.columns) == list(FEATURES)
    assert len(X) == len(y) == N_COUNTRIES
    assert set(y) == {0, 1}
    # GDP per capita enters as log10, between 2.6 and 5 here.
    assert X["NY.GDP.PCAP.CD"].between(2.6, 5.0).all()
    # Missing features stay NaN: the pipeline imputes them, after the split.
    assert X[CLEAN_COOKING_CODE].isna().sum() == N_COUNTRIES // MISSING_EVERY + 1
    assert names["C000"] == "Country 0"


def _drops_percent() -> dict[str, float]:
    """The drop of PM2.5 exposure of each synthetic country, in %."""
    rows_by_period = synthetic_countries()
    start = {row.country_iso3: row.value for row in rows_by_period[START_PERIOD]
             if row.indicator_code == PM25_CODE}
    end = {row.country_iso3: row.value for row in rows_by_period[END_PERIOD]}
    return {iso3: (start[iso3] - end[iso3]) / start[iso3] * 100 for iso3 in start}


def test_the_target_is_a_drop_of_at_least_the_threshold(
    service: ClassificationService,
) -> None:
    _, y, _ = service.dataset(_request(threshold=15))

    expected = {iso3: int(drop >= 15) for iso3, drop in _drops_percent().items()}
    assert y.to_dict() == expected


def test_the_target_needs_pm25_even_when_it_is_not_a_feature(
    service: ClassificationService,
) -> None:
    X, y, _ = service.dataset(_request(feature_codes=(CLEAN_COOKING_CODE,)))

    assert list(X.columns) == [CLEAN_COOKING_CODE]
    # The countries without a clean-cooking value have no feature left at all.
    assert len(y) == N_COUNTRIES - (N_COUNTRIES // MISSING_EVERY + 1)


def test_countries_without_the_target_are_dropped() -> None:
    rows_by_period = synthetic_countries()
    # No PM2.5 at the end for C001: whether it fell is unknown.
    rows_by_period[END_PERIOD] = [
        row for row in rows_by_period[END_PERIOD] if row.country_iso3 != "C001"
    ]
    service = ClassificationService(SyntheticRepository(rows_by_period))

    X, y, _ = service.dataset(_request())

    assert "C001" not in X.index
    assert len(y) == N_COUNTRIES - 1


def test_holdout_evaluates_the_test_share(service: ClassificationService) -> None:
    result = _evaluate(service, test_size=0.2)

    assert result.validation == "holdout"
    assert result.n_countries == N_COUNTRIES
    assert result.n_evaluated == 36
    metrics = result.metrics
    assert metrics.tp + metrics.tn + metrics.fp + metrics.fn == 36
    assert len(result.predictions) == 36
    assert result.parameters == {"n_neighbors": 5, "weights": "uniform",
                                 "metric": "euclidean"}


def test_same_random_state_same_result(service: ClassificationService) -> None:
    first = _evaluate(service, random_state=7)
    second = _evaluate(service, random_state=7)

    assert first.metrics == second.metrics
    assert first.predictions == second.predictions


def test_loo_evaluates_every_country(service: ClassificationService) -> None:
    result = _evaluate(service, validation="loo")

    assert result.n_evaluated == N_COUNTRIES
    assert {prediction.country_iso3 for prediction in result.predictions} == {
        f"C{i:03}" for i in range(N_COUNTRIES)
    }


def test_knn_beats_the_baseline(service: ClassificationService) -> None:
    baseline = _evaluate(service, algorithm="dummy", validation="loo")
    knn = _evaluate(service, validation="loo")

    # The baseline always predicts the larger class, "did not fall": no positive found.
    assert baseline.metrics.sensitivity == 0
    assert baseline.metrics.precision is None
    assert knn.metrics.accuracy > baseline.metrics.accuracy + 0.1


def test_the_svm_beats_the_baseline_too(service: ClassificationService) -> None:
    baseline = _evaluate(service, algorithm="dummy", validation="loo")
    svm = _evaluate(service, algorithm="svm", validation="loo")

    assert svm.metrics.accuracy > baseline.metrics.accuracy + 0.1
    assert svm.parameters == {"C": 1.0, "kernel": "rbf", "gamma": 0.3}


def test_a_threshold_that_leaves_one_class(service: ClassificationService) -> None:
    with pytest.raises(InvalidQueryError, match="threshold 99% leaves only one class"):
        _evaluate(service, threshold=99)


def test_a_class_of_one_country_cannot_be_split(service: ClassificationService) -> None:
    drops = sorted(_drops_percent().values())
    # Between the two largest drops: only one country fell by at least the threshold.
    threshold = (drops[-1] + drops[-2]) / 2

    # A stratified split needs at least two countries in each class.
    with pytest.raises(InvalidQueryError, match="cannot evaluate with these settings"):
        _evaluate(service, threshold=threshold)


def test_unknown_algorithm(service: ClassificationService) -> None:
    with pytest.raises(UnknownAlgorithmError, match="unknown algorithm 'forest'"):
        _evaluate(service, algorithm="forest")


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"parameters": {"n_neighbors": 0}}, "n_neighbors must be between 1 and 50"),
        ({"feature_codes": ()}, "choose at least one feature"),
        ({"feature_codes": ("SH.PRV.SMOK",)}, "unknown features: SH.PRV.SMOK"),
        ({"threshold": 0}, "threshold must be above 0 and below 100%"),
        ({"threshold": 100}, "threshold must be above 0 and below 100%"),
        ({"test_size": 0.9}, "test_size must be between 0.1 and 0.5"),
        ({"validation": "kfold"}, "validation must be one of: holdout, loo"),
    ],
)
def test_invalid_requests(
    service: ClassificationService, settings: dict, message: str
) -> None:
    with pytest.raises(InvalidQueryError, match=message):
        _evaluate(service, **settings)
