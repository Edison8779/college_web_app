from app.core.logging import configure_logging, get_logger


def test_configure_logging_does_not_raise():
    configure_logging(debug=True, json_logs=False, log_level="DEBUG")


def test_get_logger_returns_bound_logger():
    configure_logging(debug=True, json_logs=False, log_level="DEBUG")
    logger = get_logger("test")
    assert callable(getattr(logger, "info", None))
    logger.info("test_event", key="value")
j