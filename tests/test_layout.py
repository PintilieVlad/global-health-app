"""Presentation layer: the look shared by every page (base.html and app.css).

The page shells need no database: the ``client`` fixture fails any test that touches one.
"""

import pytest
from fastapi.testclient import TestClient

PAGES = ["/period-averages", "/analysis", "/classification"]
AIR_QUALITY_CATEGORIES = [
    "good",
    "moderate",
    "sensitive",
    "unhealthy",
    "very-unhealthy",
    "hazardous",
]


@pytest.mark.parametrize("path", PAGES)
def test_every_page_has_the_light_theme_and_the_stylesheet(
    client: TestClient, path: str
) -> None:
    html = client.get(path).text

    assert '<html lang="en" data-theme="light">' in html
    # Pico first, then the typeface, then app.css, so that the values of app.css win.
    pico = html.index("pico.min.css")
    typeface = html.index("family=Atkinson+Hyperlegible+Next")
    own = html.index('href="http://testserver/static/css/app.css"')
    assert pico < typeface < own


def test_the_header_names_the_topic(client: TestClient) -> None:
    html = client.get("/analysis").text

    assert (
        "<strong>Global Health Data Platform</strong>"
        '<span class="topic">Air pollution and respiratory disease</span>'
    ) in html


def test_the_stylesheet_is_served(client: TestClient) -> None:
    response = client.get("/static/css/app.css")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/css")
    css = response.text
    # The petrol blue of the links and buttons, and the band of the air quality index.
    assert "--pico-primary: #0b6e8a;" in css
    for category in AIR_QUALITY_CATEGORIES:
        assert f"--aqi-{category}:" in css
        assert f"var(--aqi-{category})" in css
