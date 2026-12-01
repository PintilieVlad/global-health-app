"""Presentation layer (REST): GET /api/indicators/{code} and
GET /api/indicators/{code}/period-averages.

Most tests replace the service with a fake through ``app.dependency_overrides``, so
they check the JSON shape, the query parameters and the status codes without a
database. The last test runs the full stack on the seeded test database.
"""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_period_average_service
from app.domain import IndicatorInfo, PeriodAverageQuery
from app.main import app
from app.models import Sex
from app.services.period_average_service import (
    CountrySeries,
    InvalidQueryError,
    Period,
    PeriodAverageReport,
    UnknownIndicatorError,
)

CRD_DEATH_RATE = "OWID_CRD_DEATH_RATE"
INDICATOR_URL = f"/api/indicators/{CRD_DEATH_RATE}"
URL = f"{INDICATOR_URL}/period-averages"

REPORT = PeriodAverageReport(
    indicator=IndicatorInfo(
        CRD_DEATH_RATE,
        "Chronic respiratory diseases death rate, age-standardized "
        "(WHO Mortality Database)",
        "deaths per 100,000 people",
    ),
    periods=(Period(2000, 2004), Period(2005, 2005)),
    series=(CountrySeries("ROU", "Romania", (Decimal("24.80"), None)),),
)


class FakeService:
    """Returns a fixed indicator and report, or raises ``error``; records the calls."""

    def __init__(self, error: Exception | None = None) -> None:
        self._error = error
        self.indicator_codes: list[str] = []
        self.queries: list[PeriodAverageQuery] = []

    def get_indicator(self, code: str) -> IndicatorInfo:
        self.indicator_codes.append(code)
        if self._error is not None:
            raise self._error
        return REPORT.indicator

    def get_report(self, query: PeriodAverageQuery) -> PeriodAverageReport:
        self.queries.append(query)
        if self._error is not None:
            raise self._error
        return REPORT


def _use(service: FakeService) -> FakeService:
    app.dependency_overrides[get_period_average_service] = lambda: service
    return service


def test_one_indicator_as_json(client: TestClient) -> None:
    service = _use(FakeService())

    response = client.get(INDICATOR_URL)

    assert response.status_code == 200
    assert response.json() == {
        "code": CRD_DEATH_RATE,
        "name": "Chronic respiratory diseases death rate, age-standardized "
        "(WHO Mortality Database)",
        "unit": "deaths per 100,000 people",
    }
    assert service.indicator_codes == [CRD_DEATH_RATE]


def test_unknown_indicator_is_not_found(client: TestClient) -> None:
    _use(FakeService(UnknownIndicatorError("unknown indicator 'NOPE'")))

    response = client.get("/api/indicators/NOPE")

    assert response.status_code == 404
    assert response.json() == {"detail": "unknown indicator 'NOPE'"}


def test_report_as_json(client: TestClient) -> None:
    _use(FakeService())

    response = client.get(URL)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "indicator": {
            "code": CRD_DEATH_RATE,
            "name": "Chronic respiratory diseases death rate, age-standardized "
            "(WHO Mortality Database)",
            "unit": "deaths per 100,000 people",
        },
        "periods": [
            {"start": 2000, "end": 2004, "label": "2000–2004"},
            {"start": 2005, "end": 2005, "label": "2005"},
        ],
        "series": [
            {"country_iso3": "ROU", "country_name": "Romania", "averages": [24.8, None]}
        ],
    }


def test_averages_are_json_numbers_not_strings(client: TestClient) -> None:
    _use(FakeService())

    averages = client.get(URL).json()["series"][0]["averages"]

    # A Decimal would arrive as the string "24.80"; the chart needs a number.
    assert isinstance(averages[0], float)


def test_query_string_becomes_the_service_query(client: TestClient) -> None:
    service = _use(FakeService())

    client.get(
        URL,
        params={
            "country": ["ROU", "FRA", "ROU"],
            "first_year": 2005,
            "last_year": 2019,
            "period_years": 3,
        },
    )

    # The repeated country is kept once, in its first place.
    assert service.queries == [
        PeriodAverageQuery(CRD_DEATH_RATE, ("ROU", "FRA"), 2005, 2019, 3)
    ]


def test_defaults_cover_2000_to_2024_in_5_year_periods_for_both_sexes(
    client: TestClient,
) -> None:
    service = _use(FakeService())

    client.get(URL)

    assert service.queries == [
        PeriodAverageQuery(CRD_DEATH_RATE, (), 2000, 2024, 5, sex=Sex.BOTH)
    ]


@pytest.mark.parametrize(
    ("code", "sex"), [("BTSX", Sex.BOTH), ("MLE", Sex.MALE), ("FMLE", Sex.FEMALE)]
)
def test_sex_code_becomes_the_query_sex(client: TestClient, code: str, sex: Sex) -> None:
    service = _use(FakeService())

    response = client.get(URL, params={"sex": code})

    assert response.status_code == 200
    assert service.queries[0].sex is sex


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (UnknownIndicatorError("unknown indicator 'OWID_CRD_DEATH_RATE'"), 404),
        (InvalidQueryError("first_year 2010 is after last_year 2009"), 422),
    ],
)
def test_service_errors_become_http_errors(
    client: TestClient, error: Exception, status_code: int
) -> None:
    _use(FakeService(error))

    response = client.get(URL)

    assert response.status_code == status_code
    assert response.json() == {"detail": str(error)}


@pytest.mark.parametrize(
    "params",
    [
        {"period_years": "0"},
        {"first_year": "abc"},
        {"last_year": "2024.5"},
        {"sex": "XYZ"},
    ],
)
def test_malformed_parameters_are_rejected_before_the_service(
    client: TestClient, params: dict[str, str]
) -> None:
    service = _use(FakeService())

    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert service.queries == []


@pytest.mark.usefixtures("seeded")
def test_full_stack_against_the_database(client_with_db: TestClient) -> None:
    response = client_with_db.get(
        "/api/indicators/SDGAIRBODA/period-averages",
        params={"country": ["ROU", "FRA", "KEN"], "first_year": 2010},
    )

    assert response.status_code == 200
    body = response.json()
    assert [period["label"] for period in body["periods"]] == [
        "2010–2014",
        "2015–2019",
        "2020–2024",
    ]
    # Romania: (70.3 + 67.8) / 2; its male and female values are not averaged.
    assert [(s["country_iso3"], s["averages"]) for s in body["series"]] == [
        ("FRA", [None, 18.3, None]),
        ("KEN", [None, 69.1, None]),
        ("ROU", [None, 69.05, None]),
    ]

    missing = client_with_db.get("/api/indicators/NOPE/period-averages")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "unknown indicator 'NOPE'"}


@pytest.mark.usefixtures("seeded")
def test_full_stack_for_one_sex(client_with_db: TestClient) -> None:
    response = client_with_db.get(
        "/api/indicators/SDGAIRBODA/period-averages",
        params={"country": ["ROU", "FRA", "KEN"], "first_year": 2010, "sex": "MLE"},
    )

    assert response.status_code == 200
    # Only Romania has a male value (2019); France and Kenya are left out.
    assert [(s["country_iso3"], s["averages"]) for s in response.json()["series"]] == [
        ("ROU", [None, 89.5, None]),
    ]


@pytest.mark.usefixtures("seeded")
def test_full_stack_for_one_indicator(client_with_db: TestClient) -> None:
    # The dots of a World Bank code are allowed in the path.
    response = client_with_db.get("/api/indicators/EN.ATM.PM25.MC.M3")

    assert response.status_code == 200
    assert response.json() == {
        "code": "EN.ATM.PM25.MC.M3",
        "name": "PM2.5 air pollution, mean annual exposure",
        "unit": "µg/m³",
    }
    missing = client_with_db.get("/api/indicators/NOPE")
    assert missing.status_code == 404
    assert missing.json() == {"detail": "unknown indicator 'NOPE'"}
