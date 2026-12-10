import json

import pytest

from ai_quality.core.logger import (
    configure_logging,
    get_logger,
    redact_sensitive_data,
)


@pytest.mark.unit
class TestSensitiveDataRedaction:
    @pytest.mark.parametrize(
        "field",
        [
            "password",
            "api_key",
            "authorization",
            "access_token",
            "account_number",
            "card_number",
            "email",
            "phone",
        ],
    )
    def test_sensitive_field_redaction(
        self,
        field: str,
    ) -> None:

        result = redact_sensitive_data({field: "dummy_sensitive_value"})

        assert result[field] == "[REDACTED]"

    def test_non_sensitive_data_preserved(self):

        data = {
            "status": "success",
            "status_code": 200,
        }

        assert redact_sensitive_data(data) == data

    def test_nested_dictionary_redaction(self):

        data = {"request": {"headers": {"Authorization": "Bearer dummy"}}}

        result = redact_sensitive_data(data)

        assert result["request"]["headers"]["Authorization"] == "[REDACTED]"

    def test_list_redaction(self):

        data = [
            {"password": "dummy1"},
            {"password": "dummy2"},
        ]

        result = redact_sensitive_data(data)

        assert result == [
            {"password": "[REDACTED]"},
            {"password": "[REDACTED]"},
        ]

    def test_original_data_not_modified(self):

        data = {"password": "dummy"}

        redact_sensitive_data(data)

        assert data["password"] == "dummy"


@pytest.mark.unit
class TestStructuredLogger:
    def test_json_logging(self, capsys):

        configure_logging()

        logger = get_logger("test_component")

        logger.info(
            "test_event",
            status="success",
        )

        output = capsys.readouterr().out

        result = json.loads(output)

        assert result["event"] == "test_event"
        assert result["level"] == "info"
        assert result["component"] == "test_component"
        assert result["status"] == "success"
        assert "timestamp" in result

    def test_invalid_log_level(self):

        with pytest.raises(ValueError):
            configure_logging("INVALID")

    def test_log_level_filtering(self, capsys):

        configure_logging("WARNING")

        logger = get_logger("test_component")

        logger.info("hidden_event")
        logger.warning("visible_event")

        output = capsys.readouterr().out

        assert "hidden_event" not in output
        assert "visible_event" in output

    def test_sensitive_log_redaction(self, capsys):

        configure_logging()

        logger = get_logger("security")

        logger.info(
            "security_test",
            password="dummy_secret",
        )

        output = capsys.readouterr().out

        assert "dummy_secret" not in output
        assert "[REDACTED]" in output
