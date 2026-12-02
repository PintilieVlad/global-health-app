"""Presentation layer (REST): the algorithms and the evaluations of the classifiers.

The classification service runs on the 180 synthetic countries, set through
``app.dependency_overrides``, so these tests need no database.
"""

import pytest
from fastapi.testclient import TestClient
from synthetic_countries import N_COUNTRIES, SyntheticRepository

from app.dependencies import get_classification_service
from app.main import app
from app.services.classification_service import ClassificationService

ALGORITHMS_URL = "/api/ml/algorithms"
EVALUATIONS_URL = "/api/ml/classification/evaluations"


@pytest.fixture
def api(client: TestClient) -> TestClient:
    service = ClassificationService(SyntheticRepository())
    app.dependency_overrides[get_classification_service] = lambda: service
    return client


def test_algorithms_with_the_description_of_their_parameters(api: TestClient) -> None:
    response = api.get(ALGORITHMS_URL)

    assert response.status_code == 200
    algorithms = {algorithm["key"]: algorithm for algorithm in response.json()}
    assert list(algorithms) == ["dummy", "knn", "svm"]
    k = algorithms["knn"]["parameters"][0]
    assert k == {
        "name": "n_neighbors",
        "label": "k (neighbours)",
        "kind": "int",
        "default": 5,
        "minimum": 1.0,
        "maximum": 50.0,
        "choices": [],
        "help": "small k follows noise, large k smooths too much",
    }
    kernel = algorithms["svm"]["parameters"][1]
    assert (kernel["kind"], kernel["choices"]) == ("choice", ["rbf", "linear"])


def test_the_algorithm_alone_is_a_complete_request(api: TestClient) -> None:
    response = api.post(EVALUATIONS_URL, json={"algorithm": "knn"})

    assert response.status_code == 200
    body = response.json()
    # The defaults: hold-out with 20% of the countries for the test.
    assert body["validation"] == "holdout"
    assert body["n_countries"] == N_COUNTRIES
    assert body["n_evaluated"] == 36
    assert body["parameters"] == {"n_neighbors": 5, "weights": "uniform", "metric": "euclidean"}
    metrics = body["metrics"]
    assert metrics["tp"] + metrics["tn"] + metrics["fp"] + metrics["fn"] == 36
    assert len(body["predictions"]) == 36
    assert set(body["predictions"][0]) == {"country_iso3", "country_name", "actual", "predicted"}


def test_the_baseline_has_no_precision(api: TestClient) -> None:
    body = api.post(EVALUATIONS_URL, json={"algorithm": "dummy", "validation": "loo"}).json()

    # It never flags a country: the precision would divide by zero, so it is null.
    assert body["metrics"]["precision"] is None
    assert body["metrics"]["sensitivity"] == 0
    assert body["n_evaluated"] == N_COUNTRIES


@pytest.mark.parametrize(
    ("body", "status_code"),
    [
        ({"algorithm": "forest"}, 404),  # service
        ({"algorithm": "knn", "parameters": {"n_neighbors": 0}}, 422),  # service
        ({"algorithm": "knn", "parameters": {"C": 1}}, 422),  # service
        ({"algorithm": "knn", "feature_codes": ["SH.PRV.SMOK"]}, 422),  # service
        ({"algorithm": "knn", "test_size": 0.9}, 422),  # pydantic
        ({"algorithm": "knn", "validation": "kfold"}, 422),  # pydantic
        ({"algorithm": "knn", "threshold": 0}, 422),  # pydantic
        ({}, 422),  # pydantic: the algorithm is required
    ],
)
def test_bad_requests_are_rejected(api: TestClient, body: dict, status_code: int) -> None:
    response = api.post(EVALUATIONS_URL, json=body)

    assert response.status_code == status_code


def test_the_service_message_reaches_the_client(api: TestClient) -> None:
    response = api.post(EVALUATIONS_URL, json={"algorithm": "knn", "parameters": {"n_neighbors": 0}})

    assert response.json() == {"detail": "n_neighbors must be between 1 and 50"}


def test_an_evaluation_is_not_read_with_get(api: TestClient) -> None:
    assert api.get(EVALUATIONS_URL).status_code == 405
