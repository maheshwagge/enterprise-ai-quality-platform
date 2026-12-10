from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from ai_quality.core.exceptions import (
    DataValidationError,
)

ModelType = TypeVar(
    "ModelType",
    bound=BaseModel,
)


class ResponseValidator:
    """Reusable API response validation utilities."""

    @staticmethod
    def parse_json(
        response: httpx.Response,
    ) -> Any:

        content_type = (
            response.headers.get(
                "Content-Type",
                "",
            )
            .split(";")[0]
            .strip()
            .lower()
        )

        if not (content_type == "application/json" or content_type.endswith("+json")):
            raise DataValidationError(
                "Response content type is not JSON",
                details={
                    "status_code": response.status_code,
                },
            )

        try:
            return response.json()

        except ValueError:
            raise DataValidationError("Response contains invalid JSON") from None

    @classmethod
    def validate_schema(
        cls,
        response: httpx.Response,
        schema: type[ModelType],
    ) -> ModelType:

        payload = cls.parse_json(response)

        try:
            return schema.model_validate(
                payload,
                strict=True,
            )

        except ValidationError as exc:
            errors = [
                {
                    "location": list(error["loc"]),
                    "type": error["type"],
                }
                for error in exc.errors(
                    include_input=False,
                    include_context=False,
                    include_url=False,
                )
            ]

            raise DataValidationError(
                "Response schema validation failed",
                details={
                    "schema": schema.__name__,
                    "errors": errors,
                },
            ) from None

    @classmethod
    def validate_list_schema(
        cls,
        response: httpx.Response,
        schema: type[ModelType],
    ) -> list[ModelType]:

        payload = cls.parse_json(response)

        if not isinstance(payload, list):
            raise DataValidationError("Expected a JSON array")

        results: list[ModelType] = []

        for index, item in enumerate(payload):
            try:
                results.append(
                    schema.model_validate(
                        item,
                        strict=True,
                    )
                )

            except ValidationError as exc:
                errors = [
                    {
                        "location": list(error["loc"]),
                        "type": error["type"],
                    }
                    for error in exc.errors(
                        include_input=False,
                        include_context=False,
                        include_url=False,
                    )
                ]

                raise DataValidationError(
                    "Array item schema validation failed",
                    details={
                        "schema": schema.__name__,
                        "index": index,
                        "errors": errors,
                    },
                ) from None

        return results
