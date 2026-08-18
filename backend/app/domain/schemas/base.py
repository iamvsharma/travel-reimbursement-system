
from pydantic import BaseModel, ConfigDict


class DomainSchema(BaseModel):
    """
    Base schema for all domain/API schemas.

    from_attributes=True allows Pydantic to serialize
    SQLAlchemy ORM models directly.
    """

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )