"""
Performance and Import Logger
Comprehensive logging system for debugging import issues and performance bottlenecks
"""

import logging
import os
import time
import traceback
from datetime import datetime
from functools import wraps
from pathlib import Path


class PerformanceLogger:
    """Centralized logger for performance tracking and debugging"""

    _instance = None
    _loggers = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        # Create logs directory
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)

        # Setup loggers
        self._setup_loggers()

    def _setup_loggers(self):
        """Setup specialized loggers for different components"""

        # Main import logger
        self.import_logger = self._create_logger(
            'import',
            'import_process.log',
            level=logging.DEBUG
        )

        # Performance logger
        self.performance_logger = self._create_logger(
            'performance',
            'performance.log',
            level=logging.INFO
        )

        # Database logger
        self.db_logger = self._create_logger(
            'database',
            'database.log',
            level=logging.DEBUG
        )

        # Error logger
        self.error_logger = self._create_logger(
            'error',
            'errors.log',
            level=logging.ERROR
        )

    def _create_logger(self, name, filename, level=logging.INFO):
        """Create a logger with file and console handlers"""

        if name in self._loggers:
            return self._loggers[name]

        logger = logging.getLogger(f'cashbook.{name}')
        logger.setLevel(level)
        logger.handlers = []  # Clear existing handlers

        # File handler
        log_file = self.log_dir / filename
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(level)

        # Console handler (only for errors and critical)
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.ERROR)

        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)-8s | %(funcName)-25s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

        self._loggers[name] = logger
        return logger

    def log_import_start(self, filename, file_size, row_count):
        """Log the start of an import process"""
        self.import_logger.info("=" * 80)
        self.import_logger.info(f"IMPORT STARTED: {filename}")
        self.import_logger.info(f"File size: {file_size:,} bytes")
        self.import_logger.info(f"Transaction count: {row_count:,}")
        self.import_logger.info("=" * 80)

    def log_import_stage(self, stage, status="started", **kwargs):
        """Log import stage progress"""
        msg = f"Stage: {stage.upper()} - {status}"
        if kwargs:
            details = " | ".join(f"{k}={v}" for k, v in kwargs.items())
            msg += f" | {details}"
        self.import_logger.info(msg)

    def log_import_complete(self, imported_count, skipped_count, duration):
        """Log import completion"""
        self.import_logger.info("=" * 80)
        self.import_logger.info(f"IMPORT COMPLETED in {duration:.2f}s")
        self.import_logger.info(f"Imported: {imported_count:,} transactions")
        self.import_logger.info(f"Skipped: {skipped_count:,} duplicates")
        self.import_logger.info(f"Throughput: {imported_count/duration:.1f} transactions/sec")
        self.import_logger.info("=" * 80)

    def log_performance(self, operation, duration, count=None, **metrics):
        """Log performance metrics"""
        msg = f"{operation}: {duration:.3f}s"
        if count:
            msg += f" | {count:,} items | {count/duration:.1f} items/sec"
        if metrics:
            details = " | ".join(f"{k}={v}" for k, v in metrics.items())
            msg += f" | {details}"
        self.performance_logger.info(msg)

    def log_db_query(self, query, params=None, duration=None, rows=None):
        """Log database query execution"""
        msg = f"Query: {query[:100]}..."
        if params:
            msg += f" | Params: {params}"
        if duration is not None:
            msg += f" | Duration: {duration:.3f}s"
        if rows is not None:
            msg += f" | Rows: {rows:,}"
        self.db_logger.debug(msg)

    def log_error(self, error, context=None, **kwargs):
        """Log error with full traceback"""
        self.error_logger.error("=" * 80)
        if context:
            self.error_logger.error(f"Context: {context}")
        self.error_logger.error(f"Error: {type(error).__name__}: {str(error)}")
        if kwargs:
            for key, value in kwargs.items():
                self.error_logger.error(f"{key}: {value}")
        self.error_logger.error(traceback.format_exc())
        self.error_logger.error("=" * 80)

    def get_session_summary(self):
        """Get summary of current logging session"""
        summary = {
            'log_dir': str(self.log_dir),
            'log_files': [
                str(f) for f in self.log_dir.glob('*.log')
            ]
        }
        return summary


# Singleton instance
logger = PerformanceLogger()


def log_performance(operation_name):
    """Decorator to log function performance"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                logger.log_performance(
                    f"{operation_name}.{func.__name__}",
                    duration
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.log_error(
                    e,
                    context=f"{operation_name}.{func.__name__}",
                    duration=duration,
                    args=str(args)[:200],
                    kwargs=str(kwargs)[:200]
                )
                raise
        return wrapper
    return decorator


def log_db_operation(func):
    """Decorator to log database operations"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            duration = time.time() - start_time

            # Try to extract query info
            query = None
            if len(args) > 0:
                if isinstance(args[0], str):
                    query = args[0]

            logger.log_db_query(
                query if query else func.__name__,
                duration=duration
            )
            return result
        except Exception as e:
            duration = time.time() - start_time
            logger.log_error(
                e,
                context=f"DB Operation: {func.__name__}",
                duration=duration
            )
            raise
    return wrapper


# Convenience functions
def log_import_start(filename, file_size, row_count):
    """Log import start"""
    logger.log_import_start(filename, file_size, row_count)


def log_import_stage(stage, status="started", **kwargs):
    """Log import stage"""
    logger.log_import_stage(stage, status, **kwargs)


def log_import_complete(imported_count, skipped_count, duration):
    """Log import completion"""
    logger.log_import_complete(imported_count, skipped_count, duration)


def log_error(error, context=None, **kwargs):
    """Log error"""
    logger.log_error(error, context, **kwargs)


def log_performance_metric(operation, duration, count=None, **metrics):
    """Log performance metric"""
    logger.log_performance(operation, duration, count, **metrics)
