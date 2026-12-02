"""The domain errors as HTTP status codes, in one place for every REST controller: an
unknown resource is 404 Not Found, and a query that cannot be answered is 422
Unprocessable Content."""

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import HTTPException, status

from app.errors import InvalidQueryError, UnknownAlgorithmError, UnknownIndicatorError


@contextmanager
def domain_errors_as_http() -> Iterator[None]:
    """``with domain_errors_as_http(): result = service.method(query)``"""
    try:
        yield
    except (UnknownIndicatorError, UnknownAlgorithmError) as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except InvalidQueryError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
