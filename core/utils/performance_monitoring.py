"""
Utilities for performance monitoring and profiling.
"""

import logging
import time
from contextlib import contextmanager
from functools import wraps

from django.db import connection

performance_logger = logging.getLogger("performance")


class PerformanceTimer:
    """Context manager for timing code blocks"""

    def __init__(self, name, log_slow_threshold=None):
        self.name = name
        self.log_slow_threshold = log_slow_threshold
        self.start_time = None
        self.end_time = None
        self.duration = None

    def __enter__(self):
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time

        # Log if duration exceeds threshold
        if self.log_slow_threshold and self.duration > self.log_slow_threshold:
            performance_logger.warning(
                f"Slow operation: {self.name}",
                extra={
                    "type": "slow_operation",
                    "operation": self.name,
                    "duration": self.duration,
                },
            )
        else:
            performance_logger.debug(
                f"Operation completed: {self.name}",
                extra={
                    "type": "operation",
                    "operation": self.name,
                    "duration": self.duration,
                },
            )


def log_performance(operation_name=None, log_slow_threshold=1.0):
    """
    Decorator to log function performance.

    Usage:
        @log_performance('user_registration')
        def register_user(email, password):
            ...
    """

    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            name = operation_name or f"{func.__module__}.{func.__name__}"

            start_time = time.time()
            start_queries = len(connection.queries)

            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start_time
                query_count = len(connection.queries) - start_queries

                log_level = logging.INFO
                if duration > log_slow_threshold:
                    log_level = logging.WARNING

                performance_logger.log(
                    log_level,
                    f"Function executed: {name}",
                    extra={
                        "type": "function_execution",
                        "function": name,
                        "duration": duration,
                        "query_count": query_count,
                    },
                )

        return wrapper

    return decorator


@contextmanager
def track_queries():
    """
    Context manager to track database queries.

    Usage:
        with track_queries() as tracker:
            # your code here
            pass

        print(f"Queries: {tracker.query_count}")
        print(f"Duration: {tracker.total_time}")
    """

    class QueryTracker:
        def __init__(self):
            self.start_count = len(connection.queries)
            self.query_count = 0
            self.total_time = 0
            self.queries = []

        def finalize(self):
            self.query_count = len(connection.queries) - self.start_count
            self.queries = connection.queries[self.start_count :]
            self.total_time = sum(float(q["time"]) for q in self.queries)

    tracker = QueryTracker()
    yield tracker
    tracker.finalize()

    # Log if too many queries
    if tracker.query_count > 10:
        performance_logger.warning(
            f"High query count detected: {tracker.query_count} queries",
            extra={
                "type": "high_query_count",
                "query_count": tracker.query_count,
                "total_time": tracker.total_time,
            },
        )
