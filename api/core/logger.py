"""Logging utility with structured JSON output and error log separation."""

import json
import logging
import sys
import traceback
from datetime import datetime
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Any


class JsonFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs."""

    def format(self, record: logging.LogRecord) -> str:
        """
        Format log record as JSON.

        Args:
            record: Log record

        Returns:
            str: JSON formatted log string
        """
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info),
            }

        # Add extra fields if present
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)

        return json.dumps(log_data, ensure_ascii=False)


class Logger:
    """
    Custom logger with dual output modes.

    Provides methods for each log level with two variants:
    - logInfo, logDebug, etc.: Output to both console and file
    - logInfoC, logDebugC, etc.: Output to console only (C = Console)
    """

    def __init__(self, name: str = "knowledge-chat", log_dir: str = "logs") -> None:
        """
        Initialize logger with JSON formatting and error log separation.

        Args:
            name: Logger name
            log_dir: Directory for log files
        """
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # Create loggers
        self._file_logger = self._create_file_logger()
        self._console_logger = self._create_console_logger()
        self._error_logger = self._create_error_logger()

    def _create_file_logger(self) -> logging.Logger:
        """Create logger that outputs structured JSON to both console and file."""
        logger = logging.getLogger(f"{self.name}_file")
        logger.setLevel(logging.DEBUG)
        logger.handlers.clear()

        # Console handler - human readable format
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        console_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)

        # File handler - JSON format with daily rotation
        log_file = self.log_dir / "app.log"
        file_handler = TimedRotatingFileHandler(
            log_file,
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        file_handler.suffix = "%Y-%m-%d"
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(JsonFormatter())

        logger.addHandler(console_handler)
        logger.addHandler(file_handler)

        return logger

    def _create_console_logger(self) -> logging.Logger:
        """Create logger that outputs to console only."""
        logger = logging.getLogger(f"{self.name}_console")
        logger.setLevel(logging.DEBUG)
        logger.handlers.clear()

        # Console handler only
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.DEBUG)
        console_formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )
        console_handler.setFormatter(console_formatter)

        logger.addHandler(console_handler)

        return logger

    def _create_error_logger(self) -> logging.Logger:
        """Create logger that outputs errors to separate error.log file with daily rotation."""
        logger = logging.getLogger(f"{self.name}_error")
        logger.setLevel(logging.ERROR)
        logger.handlers.clear()

        # Error file handler - JSON format with daily rotation
        error_log_file = self.log_dir / "error.log"
        error_handler = TimedRotatingFileHandler(
            error_log_file,
            when="midnight",
            interval=1,
            backupCount=30,
            encoding="utf-8",
        )
        error_handler.suffix = "%Y-%m-%d"
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(JsonFormatter())

        logger.addHandler(error_handler)

        return logger

    # ========== Console + File Output ==========

    def logDebug(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log debug message to console and file."""
        self._file_logger.debug(message, *args, **kwargs)

    def logInfo(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log info message to console and file."""
        self._file_logger.info(message, *args, **kwargs)

    def logWarning(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log warning message to console and file."""
        self._file_logger.warning(message, *args, **kwargs)

    def logError(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log error message to console, file, and error.log."""
        self._file_logger.error(message, *args, **kwargs)
        self._error_logger.error(message, *args, **kwargs)

    def logCritical(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log critical message to console, file, and error.log."""
        self._file_logger.critical(message, *args, **kwargs)
        self._error_logger.critical(message, *args, **kwargs)

    # ========== Console Only Output ==========

    def logDebugC(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log debug message to console only."""
        self._console_logger.debug(message, *args, **kwargs)

    def logInfoC(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log info message to console only."""
        self._console_logger.info(message, *args, **kwargs)

    def logWarningC(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log warning message to console only."""
        self._console_logger.warning(message, *args, **kwargs)

    def logErrorC(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log error message to console only."""
        self._console_logger.error(message, *args, **kwargs)

    def logCriticalC(self, message: str, *args: Any, **kwargs: Any) -> None:
        """Log critical message to console only."""
        self._console_logger.critical(message, *args, **kwargs)

    # ========== Exception Logging ==========

    def logException(self, message: str, exc_info: bool = True) -> None:
        """
        Log exception with traceback to console, file, and error.log.

        Args:
            message: Error message
            exc_info: Include exception info (default: True)
        """
        self._file_logger.exception(message, exc_info=exc_info)
        self._error_logger.exception(message, exc_info=exc_info)

    def logExceptionC(self, message: str, exc_info: bool = True) -> None:
        """
        Log exception with traceback to console only.

        Args:
            message: Error message
            exc_info: Include exception info (default: True)
        """
        self._console_logger.exception(message, exc_info=exc_info)


# Global logger instance
_logger_instance: Logger | None = None


def get_logger() -> Logger:
    """
    Get global logger instance (singleton).

    Returns:
        Logger: Global logger instance
    """
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = Logger()
    return _logger_instance


# Convenience functions for direct import
def logDebug(message: str, *args: Any, **kwargs: Any) -> None:
    """Log debug message to console and file."""
    get_logger().logDebug(message, *args, **kwargs)


def logInfo(message: str, *args: Any, **kwargs: Any) -> None:
    """Log info message to console and file."""
    get_logger().logInfo(message, *args, **kwargs)


def logWarning(message: str, *args: Any, **kwargs: Any) -> None:
    """Log warning message to console and file."""
    get_logger().logWarning(message, *args, **kwargs)


def logError(message: str, *args: Any, **kwargs: Any) -> None:
    """Log error message to console and file."""
    get_logger().logError(message, *args, **kwargs)


def logCritical(message: str, *args: Any, **kwargs: Any) -> None:
    """Log critical message to console and file."""
    get_logger().logCritical(message, *args, **kwargs)


def logDebugC(message: str, *args: Any, **kwargs: Any) -> None:
    """Log debug message to console only."""
    get_logger().logDebugC(message, *args, **kwargs)


def logInfoC(message: str, *args: Any, **kwargs: Any) -> None:
    """Log info message to console only."""
    get_logger().logInfoC(message, *args, **kwargs)


def logWarningC(message: str, *args: Any, **kwargs: Any) -> None:
    """Log warning message to console only."""
    get_logger().logWarningC(message, *args, **kwargs)


def logErrorC(message: str, *args: Any, **kwargs: Any) -> None:
    """Log error message to console only."""
    get_logger().logErrorC(message, *args, **kwargs)


def logCriticalC(message: str, *args: Any, **kwargs: Any) -> None:
    """Log critical message to console only."""
    get_logger().logCriticalC(message, *args, **kwargs)


def logException(message: str, exc_info: bool = True) -> None:
    """Log exception with traceback to console and file."""
    get_logger().logException(message, exc_info=exc_info)


def logExceptionC(message: str, exc_info: bool = True) -> None:
    """Log exception with traceback to console only."""
    get_logger().logExceptionC(message, exc_info=exc_info)
