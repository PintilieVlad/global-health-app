"""Controller for the classification page shell.

The browser fills the page from the REST API: it lists the algorithms and builds the
inputs of their parameters from GET /api/ml/algorithms, runs the evaluations and draws
the chart that compares them with plotly.js. This route sends only the settings that
are the same for every algorithm (the data and the validation), with the defaults of
the classification service, and needs no service or database.
"""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.controllers.templating import PLOTLY_JS, templates
from app.domain import ImputerStrategy, Validation
from app.services.classification_service import (
    DEFAULT_RANDOM_STATE,
    DEFAULT_TEST_SIZE,
    DEFAULT_THRESHOLD,
    END_PERIOD,
    FEATURES,
    MAX_TEST_SIZE,
    MAX_THRESHOLD,
    MIN_TEST_SIZE,
    START_PERIOD,
)

# An HTML page, so it is left out of the OpenAPI description of the JSON API.
router = APIRouter(include_in_schema=False)

# How the choices are shown in the form. The values come from the enums, so the form
# always offers what the API accepts.
VALIDATION_LABELS = {
    Validation.HOLDOUT: "Hold-out (one train/test split)",
    Validation.LOO: "Leave-one-out (each country, by a model trained on all the others)",
}
IMPUTER_LABELS = {
    ImputerStrategy.MEDIAN: "the median of the training countries",
    ImputerStrategy.MEAN: "the mean of the training countries",
}
# How far the number inputs move per click; only the form uses them.
THRESHOLD_STEP = 1  # percentage point
TEST_SIZE_STEP = 0.05


def _years(period: tuple[int, int]) -> str:
    """(2000, 2004) -> "2000–2004"."""
    return "–".join(map(str, period))


@router.get("/classification", response_class=HTMLResponse)
def show_classification(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "classification.html",
        {
            "plotly_js": PLOTLY_JS,
            "start_period": _years(START_PERIOD),
            "end_period": _years(END_PERIOD),
            "features": list(FEATURES.values()),
            "default_threshold": DEFAULT_THRESHOLD,
            # The service accepts a threshold above 0 and below 100%.
            "min_threshold": THRESHOLD_STEP,
            "max_threshold": MAX_THRESHOLD - THRESHOLD_STEP,
            "threshold_step": THRESHOLD_STEP,
            "imputer_labels": IMPUTER_LABELS,
            "validation_labels": VALIDATION_LABELS,
            "default_test_size": DEFAULT_TEST_SIZE,
            "min_test_size": MIN_TEST_SIZE,
            "max_test_size": MAX_TEST_SIZE,
            "test_size_step": TEST_SIZE_STEP,
            "default_random_state": DEFAULT_RANDOM_STATE,
        },
    )
