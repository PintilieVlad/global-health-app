"""Errors of the application's own rules, shared by all the services.

They know nothing about HTTP: ``app/controllers/api/errors.py`` turns them into status
codes, in one place for every REST controller.
"""


class UnknownIndicatorError(LookupError):
    """No indicator has the requested code."""


class InvalidQueryError(ValueError):
    """The query cannot be answered as asked (for example, the years are reversed)."""


class UnknownAlgorithmError(LookupError):
    """No classification algorithm has the requested key."""
