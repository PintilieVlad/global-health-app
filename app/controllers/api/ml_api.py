"""REST controller: the classification algorithms and their evaluation.

``GET /api/ml/algorithms`` lists the algorithms with the description of their
parameters, so that the page builds its inputs from them.
``POST /api/ml/classification/evaluations`` runs one evaluation. It is a POST because its
settings are a JSON document, not a few query parameters. It stores nothing on the
server, so the answer is 200 OK with the result, not 201 Created with a new resource.

The routes are plain ``def``: FastAPI runs them in a thread pool, so an evaluation that
takes a second or two does not block the other requests.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.controllers.api.errors import domain_errors_as_http
from app.controllers.api.schemas import (
    AlgorithmResponse,
    ClassificationRequestBody,
    ClassificationResultResponse,
)
from app.dependencies import get_classification_service
from app.services.classification_service import ClassificationService

router = APIRouter(prefix="/api/ml", tags=["machine learning"])

Service = Annotated[ClassificationService, Depends(get_classification_service)]


@router.get("/algorithms")
def list_algorithms(service: Service) -> list[AlgorithmResponse]:
    """The baseline and the classifiers, with the description of their parameters."""
    return [AlgorithmResponse.from_domain(algorithm) for algorithm in service.algorithms()]


@router.post(
    "/classification/evaluations",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Unknown algorithm"},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Invalid settings, e.g. a parameter out of its range"
        },
    },
)
def evaluate(body: ClassificationRequestBody, service: Service) -> ClassificationResultResponse:
    """Evaluates one algorithm on the countries: did their PM2.5 exposure fall by at
    least the threshold from 2000-2004 to 2015-2019? Every field except ``algorithm``
    has a default, so ``{"algorithm": "knn"}`` is a complete request."""
    with domain_errors_as_http():
        result = service.evaluate(body.to_domain())
    return ClassificationResultResponse.from_domain(result)
