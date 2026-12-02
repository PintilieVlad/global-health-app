"""Machine learning: the description of the parameters, their checks and the pipeline.
No database."""

import pytest

from app.errors import InvalidQueryError
from app.ml.algorithms import ALGORITHMS, ParameterSpec, build_pipeline

KNN = ALGORITHMS["knn"]
SVM = ALGORITHMS["svm"]


def test_the_baseline_and_two_algorithms() -> None:
    assert list(ALGORITHMS) == ["dummy", "knn", "svm"]


@pytest.mark.parametrize("key", list(ALGORITHMS))
def test_defaults_are_valid_parameters(key: str) -> None:
    algorithm = ALGORITHMS[key]

    parameters = algorithm.parse({})

    assert parameters == {spec.name: spec.default for spec in algorithm.parameters}
    # Every default fits its own description.
    for spec in algorithm.parameters:
        assert spec.parse(spec.default) == spec.default


def test_given_values_are_converted_and_the_others_take_their_defaults() -> None:
    assert KNN.parse({"n_neighbors": 7.0, "weights": "distance"}) == {
        "n_neighbors": 7,
        "weights": "distance",
        "metric": "euclidean",
    }
    assert SVM.parse({"C": 10})["C"] == 10.0


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"n_neighbors": 0}, "n_neighbors must be between 1 and 50"),
        ({"n_neighbors": 2.5}, "n_neighbors must be a whole number"),
        ({"n_neighbors": "5"}, "n_neighbors must be a number"),
        ({"n_neighbors": True}, "n_neighbors must be a number"),
        ({"weights": "closest"}, "weights must be one of: uniform, distance"),
        ({"C": 1.0}, "k-nearest neighbours \\(KNN\\) has no parameter 'C'"),
    ],
)
def test_wrong_values_are_rejected(values: dict, message: str) -> None:
    with pytest.raises(InvalidQueryError, match=message):
        KNN.parse(values)


def test_a_range_with_one_limit_only() -> None:
    spec = ParameterSpec(name="tolerance", label="Tolerance", kind="float", default=1.0,
                         minimum=0.0)

    with pytest.raises(InvalidQueryError, match="tolerance must be at least 0"):
        spec.parse(-1)


def test_pipeline_imputes_scales_then_classifies() -> None:
    scaled = build_pipeline(KNN, KNN.parse({}), imputer_strategy="median", scale=True)
    unscaled = build_pipeline(SVM, SVM.parse({}), imputer_strategy="mean", scale=False)

    assert [name for name, _ in scaled.steps] == ["imputer", "scaler", "model"]
    assert [name for name, _ in unscaled.steps] == ["imputer", "model"]
    assert scaled.named_steps["model"].n_neighbors == 5
    assert unscaled.named_steps["imputer"].strategy == "mean"
    assert unscaled.named_steps["model"].gamma == 0.3


def test_a_pipeline_learns_with_missing_values() -> None:
    X = [[1.0, 10.0], [2.0, None], [3.0, 30.0], [10.0, 100.0], [11.0, None], [12.0, 120.0]]
    y = [0, 0, 0, 1, 1, 1]
    pipeline = build_pipeline(KNN, KNN.parse({"n_neighbors": 1}), imputer_strategy="median",
                              scale=True)

    pipeline.fit(X, y)

    assert list(pipeline.predict([[1.5, 15.0], [11.5, 110.0]])) == [0, 1]
