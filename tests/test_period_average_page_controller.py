"""Presentation layer (client-side rendering): the page shell and its scripts.

The page itself needs no database: the ``client`` fixture fails any test that touches
one. What the page shows comes later from the REST API, in the browser.
"""

import pytest
from fastapi.testclient import TestClient

SCRIPTS = [
    "api-client.js",
    "period-averages-model.js",
    "period-averages-view.js",
    "period-averages-page.js",
]


def test_page_shell_loads_the_client_side_code(client: TestClient) -> None:
    response = client.get("/period-averages")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    html = response.text
    assert (
        '<script type="module" '
        'src="http://testserver/static/js/period-averages-page.js"></script>'
    ) in html
    assert '<a href="/api/docs">REST API</a>' in html
    assert "(2000–2024)" in html
    assert "Countries (at most 8)" in html
    # Empty: the browser fills them in.
    assert '<select id="indicator"></select>' in html
    assert '<select id="region"></select>' in html
    assert '<select id="sex"></select>' in html
    assert '<select id="period-years"></select>' in html
    assert '<ul id="country-list" aria-labelledby="countries-label"></ul>' in html
    assert '<table id="averages-table" class="striped"></table>' in html
    assert '<canvas id="averages-chart" role="img"' in html
    # Chart.js comes from a CDN, before the page module that uses it.
    chart_js = html.index("cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js")
    assert chart_js < html.index("period-averages-page.js")


@pytest.mark.parametrize("script", SCRIPTS)
def test_scripts_are_served_as_javascript(client: TestClient, script: str) -> None:
    response = client.get(f"/static/js/{script}")

    assert response.status_code == 200
    assert "javascript" in response.headers["content-type"]


def test_unknown_static_file_is_not_found(client: TestClient) -> None:
    assert client.get("/static/js/missing.js").status_code == 404


def test_navigation_links_both_pages(client: TestClient) -> None:
    html = client.get("/period-averages").text

    assert '<a href="/">Observations</a>' in html
    assert '<a href="/period-averages" aria-current="page">Averages per period</a>' in html
