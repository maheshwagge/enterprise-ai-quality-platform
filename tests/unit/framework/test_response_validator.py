import httpx
import pytest
from pydantic import BaseModel, ConfigDict, Field

from ai_quality.core.exceptions import (
    DataValidationError,
)
from ai_quality.core.response_validator import (
    ResponseValidator,
)


class AccountSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    account_id: str

    balance: float = Field(ge=0)

    currency: str


@pytest.fixture
def valid_account():

    return {
        "account_id": "ACC001",
        "balance": 25000.0,
        "currency": "INR",
    }


@pytest.mark.unit
class TestResponseValidator:
    def test_valid_json(self, valid_account):

        response = httpx.Response(
            200,
            json=valid_account,
        )

        assert ResponseValidator.parse_json(response) == valid_account

    def test_invalid_json(self):

        response = httpx.Response(
            200,
            content=b"invalid json",
            headers={"Content-Type": "application/json"},
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.parse_json(response)

    def test_invalid_content_type(self):

        response = httpx.Response(
            200,
            text="<html>Error</html>",
            headers={"Content-Type": "text/html"},
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.parse_json(response)

    def test_valid_schema(self, valid_account):

        response = httpx.Response(
            200,
            json=valid_account,
        )

        result = ResponseValidator.validate_schema(
            response,
            AccountSchema,
        )

        assert result.account_id == "ACC001"

        assert result.balance == 25000

    @pytest.mark.parametrize(
        "missing_field",
        ["account_id", "balance", "currency"],
    )
    def test_missing_required_field(
        self,
        valid_account,
        missing_field,
    ):

        valid_account.pop(missing_field)

        response = httpx.Response(
            200,
            json=valid_account,
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.validate_schema(
                response,
                AccountSchema,
            )

    def test_invalid_field_type(self, valid_account):

        valid_account["balance"] = "25000"

        response = httpx.Response(
            200,
            json=valid_account,
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.validate_schema(
                response,
                AccountSchema,
            )

    def test_invalid_balance(self, valid_account):

        valid_account["balance"] = -100

        response = httpx.Response(
            200,
            json=valid_account,
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.validate_schema(
                response,
                AccountSchema,
            )

    def test_unexpected_field(self, valid_account):

        valid_account["unexpected"] = "value"

        response = httpx.Response(
            200,
            json=valid_account,
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.validate_schema(
                response,
                AccountSchema,
            )

    def test_valid_list_schema(self, valid_account):

        response = httpx.Response(
            200,
            json=[valid_account, valid_account],
        )

        results = ResponseValidator.validate_list_schema(
            response,
            AccountSchema,
        )

        assert len(results) == 2

    def test_invalid_list_schema(self, valid_account):

        response = httpx.Response(
            200,
            json=[valid_account, {}],
        )

        with pytest.raises(DataValidationError) as exc:
            ResponseValidator.validate_list_schema(
                response,
                AccountSchema,
            )

        assert exc.value.details["index"] == 1

    def test_expected_array(self, valid_account):

        response = httpx.Response(
            200,
            json=valid_account,
        )

        with pytest.raises(DataValidationError):
            ResponseValidator.validate_list_schema(
                response,
                AccountSchema,
            )

    def test_empty_array(self):

        response = httpx.Response(
            200,
            json=[],
        )

        result = ResponseValidator.validate_list_schema(
            response,
            AccountSchema,
        )

        assert result == []
