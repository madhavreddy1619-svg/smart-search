
from pydantic import BaseModel, Field, field_validator


class SearchRequest(BaseModel):

    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        strict=True
    )

    @field_validator("query", mode="before")
    @classmethod
    def validate_query(cls, value):

        if not isinstance(value, str):
            raise ValueError(
                "Search query must be a string."
            )

        if len(value) > 500:
            raise ValueError(
                "Search query cannot exceed 500 characters."
            )

        value = value.strip()

        if not value:
            raise ValueError(
                "Search query cannot be empty."
            )

        if "\x00" in value:
            raise ValueError(
                "Search query contains invalid characters."
            )

        return value
