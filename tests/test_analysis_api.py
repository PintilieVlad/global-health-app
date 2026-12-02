"""Presentation layer (REST): GET /api/analysis/relationship.

A fake service, set through ``app.dependency_overrides``, checks the JSON shape, the
Plotly figure, the query parameters and the status codes without a database. The last
test runs the full stack on the seeded test database.
"""

import pytest
from fastapi.testclient import TestClient

from app.controllers.api import figures
from app.dependencies import get_analysis_service
from app.domain import (
    Correlation,
    IndicatorInfo,
    Relationship,
    RelationshipPoint,
    RelationshipQuery,
    SlopeEstimate,
)
from app.errors import InvalidQueryError, UnknownIndicatorError
from app.main import app

URL = "/api/analysis/relationship"
CLEAN_COOKING = IndicatorInfo(
    "EG.CFT.ACCS.ZS", "Access to clean fuels and technologies for cooking", "% of population"
)
DEATHS = IndicatorInfo(
    "SH.STA.AIRP.P5",
    "Mortality rate attributed to household and ambient air pollution, age-standardized",
    "per 100,000 population",
)
GDP = IndicatorInfo("NY.GDP.PCAP.CD", "GDP per capita", "current US$")

RELATIONSHIP = Relationship(
    x_indicator=CLEAN_COOKING,
    y_indicator=DEATHS,
    control_indicator=GDP,
    log_x=False,
    log_y=False,
    log_control=True,
    pearson=Correlation(-0.88, 1.2e-58),
    spearman=Correlation(-0.83, 6.3e-48),
    intercept=200.0,
    slope=SlopeEstimate(-1.8, -1.95, -1.65),
    controlled_slope=SlopeEstimate(-1.2, -1.43, -0.97),
    points=(
        RelationshipPoint("FRA", "France", "Europe & Central Asia", 100.0, 10.0),
        RelationshipPoint("ROU", "Romania", "Europe & Central Asia", 90.0, 30.0),
        RelationshipPoint("KEN", "Kenya", "Sub-Saharan Africa", 10.0, 160.0),
    ),
)


class FakeService:
    """Returns a fixed relationship, or raises ``error``; records the queries."""

    def __init__(self, error: Exception | None = None) -> None:
        self._error = error
        self.queries: list[RelationshipQuery] = []

    def relationship(self, query: RelationshipQuery) -> Relationship:
        self.queries.append(query)
        if self._error is not None:
            raise self._error
        return RELATIONSHIP


def _use(service: FakeService) -> FakeService:
    app.dependency_overrides[get_analysis_service] = lambda: service
    return service


def test_statistics_as_json(client: TestClient) -> None:
    _use(FakeService())

    response = client.get(URL, params={"x": "EG.CFT.ACCS.ZS", "y": "SH.STA.AIRP.P5"})

    assert response.status_code == 200
    body = response.json()
    assert body["x_indicator"]["code"] == "EG.CFT.ACCS.ZS"
    assert body["control_indicator"]["name"] == "GDP per capita"
    assert (body["log_x"], body["log_y"], body["log_control"]) == (False, False, True)
    assert body["n"] == 3
    assert body["pearson"] == {"coefficient": -0.88, "p_value": 1.2e-58}
    assert body["spearman"] == {"coefficient": -0.83, "p_value": 6.3e-48}
    assert body["slope"] == {"value": -1.8, "ci_low": -1.95, "ci_high": -1.65}
    assert body["controlled_slope"] == {"value": -1.2, "ci_low": -1.43, "ci_high": -0.97}


def test_the_figure_has_the_countries_and_the_line(client: TestClient) -> None:
    _use(FakeService())

    figure = client.get(URL, params={"x": "X", "y": "Y"}).json()["figure"]

    points, line = figure["data"]
    assert [points["name"], line["name"]] == ["Countries", "OLS line: y = 200.00 − 1.80·x"]
    # One color for every country; the region is in the hover text.
    assert points["marker"]["color"] == figures.POINT_COLOR
    assert list(zip(points["text"], points["customdata"])) == [
        ("France", "Europe & Central Asia"),
        ("Romania", "Europe & Central Asia"),
        ("Kenya", "Sub-Saharan Africa"),
    ]
    # The line spans the smallest and the largest x: 200 - 1.8 * x.
    assert line["x"] == [10.0, 100.0]
    assert line["y"] == pytest.approx([182.0, 20.0])
    # Long axis titles are broken into lines.
    assert "<br>" in figure["layout"]["yaxis"]["title"]["text"]


def test_query_string_becomes_the_service_query(client: TestClient) -> None:
    service = _use(FakeService())

    client.get(
        URL,
        params={"x": "X", "y": "Y", "control": "Z", "first_year": 2010, "last_year": 2014},
    )
    client.get(URL, params={"x": "X", "y": "Y", "control": ""})

    assert service.queries == [
        RelationshipQuery("X", "Y", 2010, 2014, control_code="Z"),
        # The defaults are 2015-2019; an empty control field means no control.
        RelationshipQuery("X", "Y", 2015, 2019, control_code=None),
    ]


@pytest.mark.parametrize(
    ("error", "status_code"),
    [
        (UnknownIndicatorError("unknown indicator 'NOPE'"), 404),
        (InvalidQueryError("x and y must be different indicators"), 422),
    ],
)
def test_service_errors_become_http_errors(
    client: TestClient, error: Exception, status_code: int
) -> None:
    _use(FakeService(error))

    response = client.get(URL, params={"x": "X", "y": "Y"})

    assert response.status_code == status_code
    assert response.json() == {"detail": str(error)}


@pytest.mark.parametrize(
    "params", [{"y": "Y"}, {"x": "X"}, {"x": "X", "y": "Y", "first_year": "soon"}]
)
def test_missing_or_malformed_parameters(client: TestClient, params: dict) -> None:
    service = _use(FakeService())

    assert client.get(URL, params=params).status_code == 422
    assert service.queries == []


@pytest.mark.usefixtures("seeded")
def test_full_stack_against_the_database(client_with_db: TestClient) -> None:
    # Only France and Romania have both indicators in 2015-2019: too few for a line.
    too_few = client_with_db.get(URL, params={"x": "EN.ATM.PM25.MC.M3", "y": "SDGAIRBODA"})
    unknown = client_with_db.get(URL, params={"x": "NOPE", "y": "SDGAIRBODA"})

    assert too_few.status_code == 422
    assert too_few.json() == {
        "detail": "only 2 countries have all the values; at least 5 are needed"
    }
    assert unknown.status_code == 404
