import logging
import logging.config


def configure_logging(level: str = "INFO") -> None:
    """Configure application logging."""
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "default": {
                "level": level.upper(),
                "class": "logging.StreamHandler",
                "formatter": "standard",
            },
        },
        "loggers": {
            "": {"handlers": ["default"], "level": level.upper()},
            "uvicorn.error": {"handlers": ["default"], "level": level.upper()},
            "uvicorn.access": {"handlers": ["default"], "level": level.upper()},
        },
    }
    logging.config.dictConfig(logging_config)
