"""Application entry point: ``uvicorn app.main:app``.

Layers (dependencies point one way):
- presentation: ``app.controllers``
  - server-side rendering: FastAPI routes and ``app/templates`` (Jinja2 views)
  - REST API: ``app.controllers.api`` (JSON under ``/api``, DTOs in ``schemas.py``)
  - client-side rendering: a page shell (``period_average_page_controller``) and the
    JavaScript modules in ``app/static/js``, which call the REST API
- service: ``app.services`` (paging rules, per-period averages, statistics,
  classification, ETL orchestration), with ``app.ml`` (algorithms and metrics)
- data access: ``app.repositories`` (SQLAlchemy queries)
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.controllers import (
    analysis_page_controller,
    classification_page_controller,
    etl_controller,
    observation_controller,
    period_average_page_controller,
)
from app.controllers.api import (
    API_DOCS_URL,
    analysis_api,
    ml_api,
    period_average_api,
    reference_data_api,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


def create_app() -> FastAPI:
    # The OpenAPI description and its interactive page cover only the JSON API; the
    # HTML routers are left out of it with include_in_schema=False.
    app = FastAPI(
        title="Global Health Data Platform",
        description=(
            "REST API for air pollution and respiratory disease indicators from the "
            "World Bank, WHO and Our World in Data: lookups, averages per period, "
            "statistics and the evaluation of classifiers. No request changes the "
            "stored data."
        ),
        openapi_url="/api/openapi.json",
        docs_url=API_DOCS_URL,
        redoc_url=None,
    )
    # The JavaScript modules of the client-side page, sent as they are.
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(observation_controller.router)
    app.include_router(period_average_page_controller.router)
    app.include_router(analysis_page_controller.router)
    app.include_router(classification_page_controller.router)
    app.include_router(etl_controller.router)
    app.include_router(reference_data_api.router)
    app.include_router(period_average_api.router)
    app.include_router(analysis_api.router)
    app.include_router(ml_api.router)
    return app


app = create_app()
