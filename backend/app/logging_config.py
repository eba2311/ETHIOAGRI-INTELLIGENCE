"""
Logging Configuration

Centralized logging setup for the ETHIOAGRI INTELLIGENCE backend.
Supports JSON and text format output with file and console logging.
"""

import logging
import logging.handlers
import sys
import json
from pathlib import Path
from datetime import datetime

from app.config import settings


def setup_logging() -> logging.Logger:
    """
    Configure application logging.

    Supports:
    - JSON and text formatted logs
    - Console and file output
    - Rotating file handlers
    - Custom formatter with timestamps

    Returns:
        logging.Logger: Configured logger instance
    """
    logger = logging.getLogger("ethioagri")
    logger.setLevel(getattr(logging, settings.log_level.upper()))

    # Remove any existing handlers
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    # Create formatters
    if settings.log_format.lower() == "json":
        formatter = JSONFormatter()
    else:
        formatter = TextFormatter()

    # Console handler (always added)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.log_level.upper()))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler (if enabled)
    if settings.log_to_file:
        log_dir = Path(settings.log_file_path).parent
        log_dir.mkdir(parents=True, exist_ok=True)

        file_handler = logging.handlers.RotatingFileHandler(
            settings.log_file_path,
            maxBytes=settings.log_file_max_bytes,
            backupCount=10,
        )
        file_handler.setLevel(getattr(logging, settings.log_level.upper()))
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.info(f"Logging initialized - Level: {settings.log_level}, Format: {settings.log_format}")

    return logger


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.

        Args:
            record: Log record to format

        Returns:
            str: JSON formatted log line
        """
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id

        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id

        return json.dumps(log_data, default=str)


class TextFormatter(logging.Formatter):
    """Custom text formatter with colors (if TTY) and structured output."""

    # ANSI color codes
    COLORS = {
        "DEBUG": "\033[36m",    # Cyan
        "INFO": "\033[32m",     # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",    # Red
        "CRITICAL": "\033[41m", # Red background
    }
    RESET = "\033[0m"

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as colored text (if TTY).

        Args:
            record: Log record to format

        Returns:
            str: Formatted log line
        """
        timestamp = datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S")
        level = record.levelname

        # Add color if TTY
        if sys.stderr.isatty():
            level_colored = f"{self.COLORS.get(level, '')}{level}{self.RESET}"
        else:
            level_colored = level

        message = record.getMessage()

        # Add exception info if present
        if record.exc_info:
            message += f"\n{self.formatException(record.exc_info)}"

        return f"[{timestamp}] {level_colored:10} {record.module:20} - {message}"


# Create module-level logger for easy import
logger = setup_logging()


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance for a module.

    Args:
        name: Module name (__name__)

    Returns:
        logging.Logger: Logger instance for the module
    """
    return logging.getLogger(f"ethioagri.{name}")
