"""
Retry decorator v3 with exponential backoff and jitter.

A robust, configurable retry mechanism following defensive programming principles:
- Validates all inputs at decoration time (fail fast)
- Provides detailed logging for debugging and monitoring
- Supports configurable exception filtering
- Implements exponential backoff with optional jitter

Author: Claude (cognitive-coder agent)
"""
import functools
import logging
import random
import time
from typing import Callable, Optional, Tuple, Type, TypeVar, Union

# Configure module logger following Logging Discipline (Principle #18)
logger = logging.getLogger(__name__)

# Type variable for preserving function return types
T = TypeVar('T')

# Type alias for exception specification
ExceptionTypes = Union[Type[BaseException], Tuple[Type[BaseException], ...]]


class RetryError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(self, message: str, attempts: int, last_exception: Optional[Exception] = None):
        super().__init__(message)
        self.attempts = attempts
        self.last_exception = last_exception


def retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    jitter: float = 0.5,
    exceptions: ExceptionTypes = Exception,
    on_retry: Optional[Callable[[int, Exception, float], None]] = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator that retries a function with exponential backoff and jitter.

    Implements exponential backoff with formula: delay = base_delay * (2 ^ attempt) + random_jitter

    Args:
        max_retries: Maximum number of retry attempts after initial failure (default: 3).
                     Total attempts = max_retries + 1. Must be >= 0.
        base_delay: Base delay in seconds for exponential backoff (default: 1.0).
                    Must be > 0.
        jitter: Maximum random jitter added to delay (default: 0.5).
                Jitter is uniformly distributed in [0, jitter].
                Must be >= 0.
        exceptions: Exception type(s) to catch and retry on.
                    Can be a single exception class or tuple of classes.
                    Default: Exception (catches all standard exceptions).
        on_retry: Optional callback invoked before each retry.
                  Signature: on_retry(attempt: int, exception: Exception, delay: float) -> None
                  Useful for custom logging or metrics.

    Returns:
        Decorated function with retry behavior.

    Raises:
        ValueError: If parameters are invalid (fail-fast at decoration time).
        RetryError: If all retry attempts fail (wraps last exception).

    Example:
        @retry(max_retries=3, base_delay=1.0, jitter=0.5)
        def fetch_data(url: str) -> dict:
            return requests.get(url).json()

        @retry(max_retries=5, exceptions=(ConnectionError, TimeoutError))
        def connect_to_database():
            return create_connection()
    """
    # ==========================================================================
    # VALIDATION PHASE (Principle #1: Defensive Programming - fail fast)
    # ==========================================================================

    # Validate max_retries
    if not isinstance(max_retries, int):
        raise ValueError(
            f"max_retries must be an integer, got {type(max_retries).__name__}: {max_retries!r}"
        )
    if max_retries < 0:
        raise ValueError(f"max_retries must be >= 0, got {max_retries}")

    # Validate base_delay
    if not isinstance(base_delay, (int, float)):
        raise ValueError(
            f"base_delay must be a number, got {type(base_delay).__name__}: {base_delay!r}"
        )
    if base_delay <= 0:
        raise ValueError(f"base_delay must be > 0, got {base_delay}")

    # Validate jitter
    if not isinstance(jitter, (int, float)):
        raise ValueError(
            f"jitter must be a number, got {type(jitter).__name__}: {jitter!r}"
        )
    if jitter < 0:
        raise ValueError(f"jitter must be >= 0, got {jitter}")

    # Validate exceptions
    if isinstance(exceptions, tuple):
        for exc in exceptions:
            if not isinstance(exc, type) or not issubclass(exc, BaseException):
                raise ValueError(
                    f"exceptions tuple must contain exception classes, "
                    f"got {type(exc).__name__}: {exc!r}"
                )
    elif not isinstance(exceptions, type) or not issubclass(exceptions, BaseException):
        raise ValueError(
            f"exceptions must be an exception class or tuple of classes, "
            f"got {type(exceptions).__name__}: {exceptions!r}"
        )

    # Validate on_retry callback
    if on_retry is not None and not callable(on_retry):
        raise ValueError(
            f"on_retry must be callable or None, got {type(on_retry).__name__}: {on_retry!r}"
        )

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception: Optional[Exception] = None

            # Logging: Beginning of narrative (Principle #18)
            logger.debug(
                "Starting execution of '%s' with max_retries=%d, base_delay=%.2f, jitter=%.2f",
                func.__name__,
                max_retries,
                base_delay,
                jitter,
            )

            # Total attempts = initial attempt + max_retries
            total_attempts = max_retries + 1

            for attempt in range(total_attempts):
                try:
                    result = func(*args, **kwargs)

                    # Logging: Successful milestone
                    if attempt > 0:
                        logger.info(
                            "Function '%s' succeeded on attempt %d/%d after %d retries",
                            func.__name__,
                            attempt + 1,
                            total_attempts,
                            attempt,
                        )
                    else:
                        logger.debug(
                            "Function '%s' succeeded on first attempt",
                            func.__name__,
                        )

                    return result

                except exceptions as e:
                    last_exception = e

                    # Check if this was the final attempt
                    is_final_attempt = (attempt == max_retries)

                    if is_final_attempt:
                        # Logging: End of narrative - failure (Principle #18)
                        logger.error(
                            "Function '%s' failed permanently after %d attempt(s). "
                            "Error type: %s, Message: %s",
                            func.__name__,
                            total_attempts,
                            type(e).__name__,
                            str(e),
                        )
                        raise RetryError(
                            f"Function '{func.__name__}' failed after {total_attempts} attempt(s): {e}",
                            attempts=total_attempts,
                            last_exception=e,
                        ) from e

                    # Calculate exponential backoff delay
                    exponential_delay = base_delay * (2 ** attempt)

                    # Add random jitter to prevent thundering herd
                    random_jitter = random.uniform(0, jitter) if jitter > 0 else 0
                    total_delay = exponential_delay + random_jitter

                    # Logging: Retry milestone (Principle #18)
                    logger.warning(
                        "Retry %d/%d for '%s': %s - %s. "
                        "Sleeping %.3fs (base=%.2f, exp_factor=%d, jitter=%.3f)",
                        attempt + 1,
                        max_retries,
                        func.__name__,
                        type(e).__name__,
                        str(e),
                        total_delay,
                        base_delay,
                        2 ** attempt,
                        random_jitter,
                    )

                    # Invoke optional retry callback
                    if on_retry is not None:
                        try:
                            on_retry(attempt + 1, e, total_delay)
                        except Exception as callback_error:
                            logger.warning(
                                "on_retry callback raised an exception: %s",
                                callback_error,
                            )

                    # Sleep before next attempt
                    time.sleep(total_delay)

            # Defensive: This should be unreachable (we either return or raise above)
            # But explicit handling prevents silent failures (Principle #1)
            if last_exception is not None:
                raise RetryError(
                    f"Unexpected state: loop completed without return/raise for '{func.__name__}'",
                    attempts=total_attempts,
                    last_exception=last_exception,
                )
            raise RuntimeError(
                f"Unexpected state in retry decorator: no exception captured for '{func.__name__}'"
            )

        return wrapper

    return decorator


def configure_retry_logging(level: int = logging.INFO) -> None:
    """
    Configure logging for the retry module.

    Useful for testing or when the calling application hasn't set up logging.

    Args:
        level: Logging level (default: logging.INFO)
    """
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger.setLevel(level)
