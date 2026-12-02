"""Presentation layer (client-side rendering): the analysis page shell and its scripts.

The page needs no database: the ``client`` fixture fails any test that touches one.
"""

import pytest
from fastapi.testclient import TestClient
from plotly.offline import get_plotlyjs_version

SCRIPTS = ["dom.js", "format.js", "analysis-model.js", "analysis-view.js", "analysis-page.js"]


def test_page_shell_with_the_relationship_form(client: TestClient) -> None:
    response = client.get("/analysis")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert '<section data-analysis="relationship">' in html
    # Empty: the browser fills them in from GET /api/indicators.
    for name in ("x", "y", "control"):
        assert f'<select name="{name}"></select>' in html
    # The default years of the service.
    assert 'name="first_year" value="2015"' in html
    assert 'name="last_year" value="2019"' in html
    assert '<script type="module" src="http://testserver/static/js/analysis-page.js">' in html


def test_every_number_is_explained(client: TestClient) -> None:
    html = client.get("/analysis").text

    for term in ("Pearson r", "Spearman ρ", "Slope of y on x", "95%: … to …",
                 "Slope of x, with the control"):
        assert f"<dt>{term}</dt>" in html


@pytest.mark.parametrize("script", SCRIPTS)
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_navigation_marks_the_analysis_page(client: TestClient) -> None:
    html = client.get("/analysis").text

    assert '<a href="/analysis" aria-current="page">Analysis</a>' in html
    assert '<a href="/period-averages">Averages per period</a>' in html


def test_plotly_js_matches_the_python_package(client: TestClient) -> None:
    html = client.get("/analysis").text

    plotly_js = f"https://cdn.plot.ly/plotly-{get_plotlyjs_version()}.min.js"
    # plotly.js first: the page module draws with it.
    assert html.index(f'<script src="{plotly_js}"') < html.index("analysis-page.js")
