"""Presentation layer (REST): the lookup lists under /api, and the OpenAPI description.

The lookup tests run the full stack against the seeded test database; the OpenAPI
tests need no database.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

AIR_POLLUTION_DEATHS = "SDGAIRBODA"  # seeded in tests/conftest.py
PM25 = "EN.ATM.PM25.MC.M3"


@pytest.fixture
def api(client_with_db: TestClient, seeded: Session) -> TestClient:
    """The test client on the seeded test database."""
    return client_with_db


def test_regions(api: TestClient) -> None:
    response = api.get("/api/regions")

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == ["Europe & Central Asia", "Sub-Saharan Africa"]


def test_countries_sorted_by_name(api: TestClient) -> None:
    response = api.get("/api/countries")

    assert response.status_code == 200
    assert response.json() == [
        {"iso3": "FRA", "name": "France"},
        {"iso3": "KEN", "name": "Kenya"},
        {"iso3": "XKX", "name": "Kosovo"},
        {"iso3": "ROU", "name": "Romania"},
    ]


def test_countries_of_one_region(api: TestClient) -> None:
    # The client encodes the "&" in the region name as %26.
    response = api.get("/api/countries", params={"region": "Europe & Central Asia"})

    assert response.status_code == 200
    assert response.json() == [
        {"iso3": "FRA", "name": "France"},
        {"iso3": "ROU", "name": "Romania"},
    ]


def test_unknown_region_gives_an_empty_list(api: TestClient) -> None:
    # The query string only narrows the collection, so this is not a 404.
    response = api.get("/api/countries", params={"region": "Antarctica"})

    assert response.status_code == 200
    assert response.json() == []


def test_indicators_sorted_by_name(api: TestClient) -> None:
    assert api.get("/api/indicators").json() == [
        {
            "code": AIR_POLLUTION_DEATHS,
            "name": "Age-standardized death rate attributed to air pollution",
        },
        {"code": PM25, "name": "PM2.5 air pollution, mean annual exposure"},
    ]


def test_sexes(api: TestClient) -> None:
    response = api.get("/api/sexes")

    assert response.status_code == 200
    assert response.json() == [
        {"code": "BTSX", "name": "Both sexes"},
        {"code": "MLE", "name": "Male"},
        {"code": "FMLE", "name": "Female"},
    ]


def test_openapi_describes_only_the_json_api(client: TestClient) -> None:
    response = client.get("/api/openapi.json")

    assert response.status_code == 200
    assert sorted(response.json()["paths"]) == [
        "/api/analysis/relationship",
        "/api/countries",
        "/api/indicators",
        "/api/indicators/{indicator_code}",
        "/api/indicators/{indicator_code}/period-averages",
        "/api/ml/algorithms",
        "/api/ml/classification/evaluations",
        "/api/regions",
        "/api/sexes",
    ]


def test_interactive_docs_page(client: TestClient) -> None:
    response = client.get("/api/docs")

    assert response.status_code == 200
    assert "/api/openapi.json" in response.text
    assert client.get("/docs").status_code == 404
