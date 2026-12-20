"""Logging configuration for CMT Dashboard."""
import logging
import json


class JsonFormatter(logging.Formatter):
    """Format log records as JSON lines."""

    def format(self, record):
        log_data = {
            "event": getattr(record, "event", record.name),
            "message": record.getMessage(),
            "level": record.levelname,
            "logger": record.name,
        }
        # Add any extra attributes
        for key, value in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "created", "filename", "funcName",
                "levelname", "levelno", "lineno", "module", "msecs",
                "message", "msg", "name", "pathname", "process", "processName",
                "relativeCreated", "thread", "threadName", "exc_info", "exc_text",
                "stack_info"
            }:
                log_data[key] = value
        return json.dumps(log_data)


def configure() -> None:
    """Configure application logging with JSON formatter."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root_logger = logging.getLogger()
    root_logger.handlers = [handler]
    root_logger.setLevel(logging.INFO)