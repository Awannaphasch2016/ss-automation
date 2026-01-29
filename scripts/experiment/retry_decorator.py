"""
Retry decorator with exponential backoff and jitter.

Provides a configurable retry mechanism for functions that may fail transiently.
Follows defensive programming principles: validates inputs, fails fast, logs clearly.
"""
import functools
import logging
import random
import time
from typing import Callable, Tuple, Type, TypeVar, Union

# Configure module logger
logger = logging.getLogger(__name__)

# Type variable for generic function return type
T = TypeVar('T')

# Type alias for exception specification
ExceptionSpec = Union[Type[Exception], Tuple[Type[Exception], ...]]


def retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    exceptions: ExceptionSpec = Exception,
    jitter_range: Tuple[float, float] = (0.0, 1.0),
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator that retries a function with exponential backoff and jitter.

    Args:
        max_retries: Maximum number of retry attempts (default 3).
                     Must be >= 0. If 0, no retries are attempted.
        base_delay: Base delay in seconds between retries (default 1.0).
                    Must be > 0. Actual delay = base_delay * 2^attempt + jitter.
        exceptions: Exception type(s) to catch and retry on.
                    Can be a single exception type or a tuple of types.
                    Default: Exception (catches all exceptions).
        jitter_range: Tuple of (min, max) for random jitter added to delay.
                      Default: (0.0, 1.0). Jitter helps prevent thundering herd.

    Returns:
        Decorated function that will retry on specified exceptions.

    Raises:
        ValueError: If max_retries < 0, base_delay <= 0, or jitter_range invalid.
        The original exception: If all retry attempts fail.

    Example:
        @retry(max_retries=3, base_delay=1.0)
        def fetch_data(url):
            return requests.get(url)

        @retry(max_retries=5, exceptions=(ConnectionError, TimeoutError))
        def connect_to_service():
            return establish_connection()
    """
    # Defensive Programming: Validate inputs at decoration time, not runtime
    if not isinstance(max_retries, int) or max_retries < 0:
        raise ValueError(f"max_retries must be a non-negative integer, got {max_retries!r}")

    if not isinstance(base_delay, (int, float)) or base_delay <= 0:
        raise ValueError(f"base_delay must be a positive number, got {base_delay!r}")

    if not isinstance(jitter_range, tuple) or len(jitter_range) != 2:
        raise ValueError(f"jitter_range must be a tuple of (min, max), got {jitter_range!r}")

    jitter_min, jitter_max = jitter_range
    if not (isinstance(jitter_min, (int, float)) and isinstance(jitter_max, (int, float))):
        raise ValueError(f"jitter_range values must be numbers, got {jitter_range!r}")

    if jitter_min < 0 or jitter_max < 0:
        raise ValueError(f"jitter_range values must be non-negative, got {jitter_range!r}")

    if jitter_min > jitter_max:
        raise ValueError(f"jitter_range min must be <= max, got {jitter_range!r}")

    # Validate exceptions parameter
    if isinstance(exceptions, tuple):
        if not all(isinstance(e, type) and issubclass(e, BaseException) for e in exceptions):
            raise ValueError(f"exceptions tuple must contain exception types, got {exceptions!r}")
    elif not (isinstance(exceptions, type) and issubclass(exceptions, BaseException)):
        raise ValueError(f"exceptions must be an exception type or tuple of types, got {exceptions!r}")

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> T:
            last_exception: Exception = None

            for attempt in range(max_retries + 1):  # +1 for initial attempt
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e

                    # Check if this was the last attempt
                    if attempt == max_retries:
                        logger.error(
                            "Function '%s' failed after %d attempts. Final error: %s",
                            func.__name__,
                            max_retries + 1,
                            str(e),
                        )
                        raise

                    # Calculate delay with exponential backoff
                    delay = base_delay * (2 ** attempt)

                    # Add jitter to prevent thundering herd
                    jitter = random.uniform(jitter_min, jitter_max)
                    total_delay = delay + jitter

                    logger.warning(
                        "Retry %d/%d for function '%s' after error: %s. "
                        "Waiting %.2fs (base: %.2fs, jitter: %.2fs)",
                        attempt + 1,
                        max_retries,
                        func.__name__,
                        str(e),
                        total_delay,
                        delay,
                        jitter,
                    )

                    time.sleep(total_delay)

            # This should never be reached due to raise in the loop,
            # but defensive programming requires handling it
            if last_exception is not None:
                raise last_exception
            raise RuntimeError(f"Unexpected state in retry decorator for {func.__name__}")

        return wrapper

    return decorator


def configure_logging(level: int = logging.INFO) -> None:
    """
    Configure logging for the retry module.

    Useful for testing or when the calling application hasn't set up logging.

    Args:
        level: Logging level (default: logging.INFO)
    """
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
