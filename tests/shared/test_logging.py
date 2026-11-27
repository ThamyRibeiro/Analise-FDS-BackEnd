import json
import logging
import sys

from app.shared.logging import JsonFormatter, configure_logging


def test_json_formatter_produces_structured_log() -> None:
    record = logging.LogRecord(
        name="app.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Serviço iniciado",
        args=(),
        exc_info=None,
    )
    record.request_id = "request-123"

    payload = json.loads(JsonFormatter().format(record))

    assert payload["level"] == "INFO"
    assert payload["logger"] == "app.test"
    assert payload["message"] == "Serviço iniciado"
    assert payload["context"] == {"request_id": "request-123"}
    assert "timestamp" in payload


def test_json_formatter_serializes_exception() -> None:
    try:
        raise ValueError("falha controlada")
    except ValueError:
        record = logging.LogRecord(
            name="app.test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="Operação falhou",
            args=(),
            exc_info=sys.exc_info(),
        )

    payload = json.loads(JsonFormatter().format(record))

    assert "ValueError: falha controlada" in payload["exception"]


def test_configure_logging_disables_document_library_logs() -> None:
    for logger_name in ("fontTools", "pypdf"):
        logging.getLogger(logger_name).disabled = False

    configure_logging("INFO")

    assert logging.getLogger("fontTools").disabled is True
    assert logging.getLogger("pypdf").disabled is True
