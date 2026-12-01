"""Data transfer objects (DTOs): the JSON shapes of the REST API, as pydantic models.

They are the API's public contract and belong to the presentation layer. Each one is
built from a service-layer type with ``from_option()`` or ``from_domain()``, so renaming
a field of a domain dataclass or a database column cannot silently change what the
clients receive; only that method changes. FastAPI also uses them to describe the
answers in the OpenAPI documentation.
"""

from pydantic import BaseModel

from app.domain import Option


class CountryResponse(BaseModel):
    iso3: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "CountryResponse":
        return cls(iso3=option.value, name=option.label)


class IndicatorResponse(BaseModel):
    code: str
    name: str

    @classmethod
    def from_option(cls, option: Option) -> "IndicatorResponse":
        return cls(code=option.value, name=option.label)
