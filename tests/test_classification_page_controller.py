"""Presentation layer (client-side rendering): the classification page shell and its
scripts.

The page needs no database: the ``client`` fixture fails any test that touches one. The
browser lists the algorithms and builds the inputs of their parameters from
GET /api/ml/algorithms.
"""

import pytest
from fastapi.testclient import TestClient
from plotly.offline import get_plotlyjs_version

from app.domain import ImputerStrategy, Validation
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    FEATURES,
    MAX_TEST_SIZE,
    MIN_TEST_SIZE,
)

SCRIPTS = [
    "api-client.js",
    "dom.js",
    "format.js",
    "classification-model.js",
    "classification-view.js",
    "classification-page.js",
]


def test_page_shell_with_the_settings(client: TestClient) -> None:
    response = client.get("/classification")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    # Empty: the browser fills them in from GET /api/ml/algorithms.
    assert '<select id="algorithm" name="algorithm"></select>' in html
    assert '<div id="parameters" class="grid"></div>' in html
    assert (
        '<script type="module" src="http://testserver/static/js/classification-page.js">'
        in html
    )


def test_the_question_names_the_periods_and_the_features(client: TestClient) -> None:
    html = client.get("/classification").text

    assert "in 2000–2004" in html
    assert "by 2015–2019" in html
    for label in FEATURES.values():
        assert label in html


def test_the_form_shows_the_defaults_and_choices_of_the_service(
    client: TestClient,
) -> None:
    html = client.get("/classification").text

    # The service accepts a threshold above 0 and below 100%.
    assert 'name="threshold" value="10" min="1" max="99" step="1"' in html
    assert (
        f'name="test_size" value="{DEFAULT_TEST_SIZE}" '
        f'min="{MIN_TEST_SIZE}" max="{MAX_TEST_SIZE}"'
    ) in html
    assert f'name="random_state" value="{DEFAULT_RANDOM_STATE}"' in html
    for choice in (*Validation, *ImputerStrategy):
        assert f'<option value="{choice}">' in html


def test_the_result_and_the_runs_have_their_place(client: TestClient) -> None:
    html = client.get("/classification").text

    assert '<button type="submit">Run</button>' in html
    assert '<div id="result"><p>No run yet.</p></div>' in html
    # Filled in by the browser after each run.
    assert '<table id="runs" class="striped"></table>' in html
    assert '<div id="comparison"></div>' in html


def test_every_metric_is_explained(client: TestClient) -> None:
    html = client.get("/classification").text

    for term in ("TP, FN", "FP, TN", "Accuracy", "Sensitivity", "Specificity",
                 "Precision (PPV)", "NPV", "Hold-out or leave-one-out"):
        assert f"<dt>{term}</dt>" in html
    assert "TP / (TP + FN)" in html


def test_plotly_js_comes_before_the_page_module(client: TestClient) -> None:
    html = client.get("/classification").text

    plotly_js = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
    assert html.index(f'<script src="{plotly_js}"') < html.index("classification-page.js")


@pytest.mark.parametrize("script", SCRIPTS)
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_navigation_marks_the_classification_page(client: TestClient) -> None:
    html = client.get("/classification").text

    assert '<a href="/classification" aria-current="page">Classification</a>' in html
    assert '<a href="/analysis">Analysis</a>' in html
