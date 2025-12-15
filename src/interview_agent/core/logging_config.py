"""
Logging configuration for the application.
Provides structured logging with rotating file handlers and console output.

Best Practices:
- Lazy initialization (no global state at import time)
- Configurable via environment variables
- Structured logging (JSON) for production
- Rotating file handlers to prevent disk space issues
- Separate error logs for critical issues
- Request ID tracking for debugging
"""

import logging
import logging.config
import sys
from pathlib import Path
from typing import Optional
import json
from datetime import datetime


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that outputs logs as JSON for production environments.
    Makes logs easier to parse and index in log management systems.
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, "request_id"):
            log_data["request_id"] = record.request_id
        
        if hasattr(record, "user_id"):
            log_data["user_id"] = record.user_id
        
        return json.dumps(log_data)


class LoggingConfig:
    """
    Centralized logging configuration.
    Lazy initialization prevents issues with multiprocessing/uvicorn workers.
    """
    
    _initialized = False
    
    @classmethod
    def setup(
        cls,
        log_level: str = "INFO",
        log_dir: Optional[Path] = None,
        enable_file_logging: bool = True,
        enable_json_logging: bool = False,
        app_name: str = "interview_agent"
    ) -> None:
        """
        Configure application logging.
        
        Args:
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            log_dir: Directory for log files (default: logs/)
            enable_file_logging: Whether to write logs to files
            enable_json_logging: Use JSON format (recommended for production)
            app_name: Application name for log files
        """
        if cls._initialized:
            logging.info("Logging already configured, skipping")
            return
        
        # Set log directory
        if log_dir is None:
            log_dir = Path("logs")
        else:
            log_dir = Path(log_dir)
        
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Define log file paths
        app_log_file = log_dir / f"{app_name}.log"
        error_log_file = log_dir / f"{app_name}_errors.log"
        
        # Choose formatter based on environment
        if enable_json_logging:
            formatter_class = StructuredFormatter
            format_string = None  # Not used by StructuredFormatter
        else:
            formatter_class = logging.Formatter
            format_string = (
                "%(asctime)s | %(levelname)-8s | %(name)-30s | "
                "%(funcName)-20s | %(message)s"
            )
        
        # Logging configuration dictionary
        config = {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "()": formatter_class,
                    "format": format_string,
                    "datefmt": "%Y-%m-%d %H:%M:%S",
                } if not enable_json_logging else {
                    "()": formatter_class,
                },
                "simple": {
                    "format": "%(levelname)s: %(message)s"
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "level": log_level,
                    "formatter": "default",
                    "stream": sys.stdout,
                },
            },
            "loggers": {
                # Root logger
                "": {
                    "level": log_level,
                    "handlers": ["console"],
                },
                # Application logger
                app_name: {
                    "level": log_level,
                    "handlers": ["console"],
                    "propagate": False,
                },
                # Silence noisy third-party loggers
                "uvicorn.access": {
                    "level": "WARNING",
                    "handlers": ["console"],
                    "propagate": False,
                },
                "uvicorn.error": {
                    "level": "INFO",
                    "handlers": ["console"],
                    "propagate": False,
                },
                "sqlalchemy.engine": {
                    "level": "WARNING",
                    "handlers": ["console"],
                    "propagate": False,
                },
            },
        }
        
        # Add file handlers if enabled
        if enable_file_logging:
            config["handlers"]["file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "level": log_level,
                "formatter": "default",
                "filename": str(app_log_file),
                "maxBytes": 10_485_760,  # 10MB
                "backupCount": 5,
                "encoding": "utf-8",
            }
            
            config["handlers"]["error_file"] = {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "ERROR",
                "formatter": "default",
                "filename": str(error_log_file),
                "maxBytes": 10_485_760,  # 10MB
                "backupCount": 5,
                "encoding": "utf-8",
            }
            
            # Add file handlers to loggers
            config["loggers"][""]["handlers"].extend(["file", "error_file"])
            config["loggers"][app_name]["handlers"].extend(["file", "error_file"])
        
        # Apply configuration
        logging.config.dictConfig(config)
        
        cls._initialized = True
        
        # Log configuration complete
        logger = logging.getLogger(app_name)
        logger.info(
            f"Logging configured: level={log_level}, "
            f"file_logging={enable_file_logging}, "
            f"json_format={enable_json_logging}"
        )
    
    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """
        Get a logger instance.
        
        Args:
            name: Logger name (typically __name__)
        
        Returns:
            Logger instance
        """
        return logging.getLogger(name)


def get_logger(name: str) -> logging.Logger:
    """
    Convenience function to get a logger.
    
    Usage:
        from core.logging_config import get_logger
        logger = get_logger(__name__)
    
    Args:
        name: Logger name (use __name__ for automatic module naming)
    
    Returns:
        Logger instance
    """
    return LoggingConfig.get_logger(name)