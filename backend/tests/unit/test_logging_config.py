import logging

import pytest

from app.settings.logging_config import configure_logging


def test_configure_logging_sets_levels_and_handler() -> None:
    """configure_logging should set root and uvicorn loggers to the requested level."""
    configure_logging("WARNING")

    root = logging.getLogger()
    uvicorn_error = logging.getLogger("uvicorn.error")
    uvicorn_access = logging.getLogger("uvicorn.access")

    assert root.level == logging.WARNING
    assert uvicorn_error.level == logging.WARNING
    assert uvicorn_access.level == logging.WARNING

    assert any(isinstance(h, logging.StreamHandler) for h in root.handlers)


def test_logging_messages_are_emitted(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Ensure logging output is captured after configuration."""
    configure_logging("INFO")
    message = "log capture test"

    logger = logging.getLogger("test_logger")
    logger.propagate = True
    caplog.set_level(logging.INFO, logger="test_logger")
    logger.addHandler(caplog.handler)
    logger.info(message)

    assert any(message in record.getMessage() for record in caplog.records)
