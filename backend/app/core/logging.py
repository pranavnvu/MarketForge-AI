"""Structured application logging setup with secret redaction."""

import logging
import re
import sys


class _RedactQueryTokenFilter(logging.Filter):
    """Mask ?token=<jwt> query strings in Uvicorn access logs."""

    _PATTERN = re.compile(r"(token=)[^&\s\"']+", re.IGNORECASE)

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            message = record.getMessage()
        except Exception:
            return True
        if "token=" in message.lower():
            record.msg = self._PATTERN.sub(r"\1<REDACTED>", message)
            record.args = ()
        return True


def setup_logging(debug: bool = False) -> None:
    """Configure root and application loggers cleanly."""
    level = logging.DEBUG if debug else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(handler)

    # Reduce noisy third-party logs (prevents full prompt JSON dumps to stdout)
    for noisy_logger in (
        "httpx",
        "httpcore",
        "urllib3",
        "openai",
        "openai._base_client",
        "litellm",
        "LiteLLM",
        "asyncio",
    ):
        logging.getLogger(noisy_logger).setLevel(logging.WARNING)

    access_logger = logging.getLogger("uvicorn.access")
    access_logger.setLevel(logging.INFO)
    if not any(isinstance(f, _RedactQueryTokenFilter) for f in access_logger.filters):
        access_logger.addFilter(_RedactQueryTokenFilter())


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger."""
    return logging.getLogger(name)
