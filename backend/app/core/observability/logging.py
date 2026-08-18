from __future__ import annotations

import logging
import sys

import structlog

from app.core.observability.context import get_request_id, get_trace_id


def add_request_context(logger, method_name, event_dict):
    """
    Add request-scoped correlation fields to every log entry.
    """

    request_id = get_request_id()
    trace_id = get_trace_id()

    if request_id is not None:
        event_dict["request_id"] = request_id

    if trace_id is not None:
        event_dict["trace_id"] = trace_id

    return event_dict


def configure_logging() -> None:
    """
    Configure application-wide structured logging.

    Structlog produces structured JSON logs while keeping
    standard-library logging compatible with third-party
    libraries such as SQLAlchemy and Uvicorn.
    """

    timestamper = structlog.processors.TimeStamper(
        fmt="iso",
        utc=True,
    )

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        timestamper,
        add_request_context,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    formatter = structlog.stdlib.ProcessorFormatter(
        foreign_pre_chain=shared_processors,
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            structlog.processors.JSONRenderer(),
        ],
    )

    handler = logging.StreamHandler(sys.stdout)

    handler.setFormatter(formatter)

    root_logger = logging.getLogger()

    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(logging.INFO)

    # Keep noisy libraries under control.
    logging.getLogger("uvicorn.access").setLevel(
        logging.INFO
    )

    logging.getLogger("uvicorn.error").setLevel(
        logging.INFO
    )

    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.WARNING
    )