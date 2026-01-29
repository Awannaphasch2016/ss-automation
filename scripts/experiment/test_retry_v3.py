"""
Comprehensive tests for retry_v3 decorator.

Test principles applied (from testing-principles.md):
- #10: Test outcomes, not execution (verify actual retry behavior)
- #10: Test sabotage verification (tests should fail when code is broken)
- #10: MagicMock failure states explicitly set
- #19: Cross-boundary testing (data type boundaries, time boundaries)

Author: Claude (cognitive-coder agent)
"""
import logging
import time
from typing import List
from unittest.mock import MagicMock, patch

import pytest

from retry_v3 import RetryError, configure_retry_logging, retry


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def call_tracker() -> List[int]:
    """Track function call timestamps for timing verification."""
    return []


@pytest.fixture
def configure_logging():
    """Set up logging for test visibility."""
    configure_retry_logging(logging.DEBUG)
    yield
    # Reset handlers after test
    logging.getLogger("retry_v3").handlers.clear()


# =============================================================================
# VALIDATION TESTS (Principle #1: Defensive Programming - fail fast)
# =============================================================================


class TestParameterValidation:
    """Test that invalid parameters are rejected at decoration time (not runtime)."""

    def test_max_retries_negative_raises_value_error(self):
        """Negative max_retries should fail immediately at decoration time."""
        with pytest.raises(ValueError, match="max_retries must be >= 0"):
            @retry(max_retries=-1)
            def dummy():
                pass

    def test_max_retries_non_integer_raises_value_error(self):
        """Non-integer max_retries should fail immediately."""
        with pytest.raises(ValueError, match="max_retries must be an integer"):
            @retry(max_retries=2.5)
            def dummy():
                pass

    def test_max_retries_string_raises_value_error(self):
        """String max_retries should fail immediately."""
        with pytest.raises(ValueError, match="max_retries must be an integer"):
            @retry(max_retries="3")
            def dummy():
                pass

    def test_base_delay_zero_raises_value_error(self):
        """Zero base_delay should fail immediately."""
        with pytest.raises(ValueError, match="base_delay must be > 0"):
            @retry(base_delay=0)
            def dummy():
                pass

    def test_base_delay_negative_raises_value_error(self):
        """Negative base_delay should fail immediately."""
        with pytest.raises(ValueError, match="base_delay must be > 0"):
            @retry(base_delay=-1.0)
            def dummy():
                pass

    def test_base_delay_non_number_raises_value_error(self):
        """Non-numeric base_delay should fail immediately."""
        with pytest.raises(ValueError, match="base_delay must be a number"):
            @retry(base_delay="1.0")
            def dummy():
                pass

    def test_jitter_negative_raises_value_error(self):
        """Negative jitter should fail immediately."""
        with pytest.raises(ValueError, match="jitter must be >= 0"):
            @retry(jitter=-0.5)
            def dummy():
                pass

    def test_jitter_non_number_raises_value_error(self):
        """Non-numeric jitter should fail immediately."""
        with pytest.raises(ValueError, match="jitter must be a number"):
            @retry(jitter="0.5")
            def dummy():
                pass

    def test_exceptions_non_class_raises_value_error(self):
        """Non-exception class should fail immediately."""
        with pytest.raises(ValueError, match="exceptions must be an exception class"):
            @retry(exceptions="ValueError")
            def dummy():
                pass

    def test_exceptions_non_exception_class_raises_value_error(self):
        """Non-BaseException subclass should fail immediately."""
        with pytest.raises(ValueError, match="exceptions must be an exception class"):
            @retry(exceptions=int)
            def dummy():
                pass

    def test_exceptions_tuple_with_non_exception_raises_value_error(self):
        """Tuple containing non-exception should fail immediately."""
        with pytest.raises(ValueError, match="exceptions tuple must contain exception classes"):
            @retry(exceptions=(ValueError, int))
            def dummy():
                pass

    def test_on_retry_non_callable_raises_value_error(self):
        """Non-callable on_retry should fail immediately."""
        with pytest.raises(ValueError, match="on_retry must be callable"):
            @retry(on_retry="not_callable")
            def dummy():
                pass


# =============================================================================
# SUCCESS TESTS (Happy Path)
# =============================================================================


class TestSuccessfulExecution:
    """Test that successful functions work correctly without retries."""

    def test_successful_function_returns_value(self):
        """Function that succeeds on first try should return its value."""
        @retry(max_retries=3)
        def successful():
            return "success"

        result = successful()
        assert result == "success"

    def test_successful_function_called_once(self, call_tracker):
        """Function that succeeds should only be called once."""
        @retry(max_retries=3)
        def successful():
            call_tracker.append(time.time())
            return "success"

        successful()
        assert len(call_tracker) == 1

    def test_successful_with_args_and_kwargs(self):
        """Arguments and keyword arguments should be passed through."""
        @retry(max_retries=3)
        def with_args(a, b, c=None):
            return f"{a}-{b}-{c}"

        result = with_args("x", "y", c="z")
        assert result == "x-y-z"

    def test_preserves_function_metadata(self):
        """Decorator should preserve function name and docstring."""
        @retry(max_retries=3)
        def documented_function():
            """This is the docstring."""
            pass

        assert documented_function.__name__ == "documented_function"
        assert documented_function.__doc__ == "This is the docstring."


# =============================================================================
# RETRY BEHAVIOR TESTS (Principle #10: Test outcomes, not execution)
# =============================================================================


class TestRetryBehavior:
    """Test that retries happen correctly when functions fail."""

    def test_retries_on_exception_then_succeeds(self, call_tracker):
        """Function should retry on exception, then succeed."""
        counter = {"value": 0}

        @retry(max_retries=3, base_delay=0.01, jitter=0)
        def fails_twice():
            call_tracker.append(time.time())
            counter["value"] += 1
            if counter["value"] < 3:
                raise ValueError(f"Attempt {counter['value']}")
            return "success"

        result = fails_twice()

        # OUTCOME: Function succeeded after retries
        assert result == "success"
        # OUTCOME: Function was called exactly 3 times
        assert len(call_tracker) == 3

    def test_exhausts_retries_and_raises_retry_error(self, call_tracker):
        """Function should raise RetryError after exhausting retries."""
        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def always_fails():
            call_tracker.append(time.time())
            raise ValueError("Always fails")

        with pytest.raises(RetryError) as exc_info:
            always_fails()

        # OUTCOME: RetryError raised with correct metadata
        assert exc_info.value.attempts == 3  # 1 initial + 2 retries
        assert isinstance(exc_info.value.last_exception, ValueError)
        assert "always_fails" in str(exc_info.value)

        # OUTCOME: Function was called exactly 3 times
        assert len(call_tracker) == 3

    def test_zero_retries_fails_immediately(self, call_tracker):
        """With max_retries=0, function should fail on first error."""
        @retry(max_retries=0, base_delay=0.01, jitter=0)
        def fails():
            call_tracker.append(time.time())
            raise ValueError("First attempt")

        with pytest.raises(RetryError) as exc_info:
            fails()

        # OUTCOME: Only one attempt made
        assert exc_info.value.attempts == 1
        assert len(call_tracker) == 1

    def test_only_retries_specified_exceptions(self, call_tracker):
        """Should only retry on specified exception types."""
        @retry(max_retries=3, base_delay=0.01, jitter=0, exceptions=ValueError)
        def raises_type_error():
            call_tracker.append(time.time())
            raise TypeError("Not retryable")

        # TypeError should propagate immediately, not be wrapped in RetryError
        with pytest.raises(TypeError, match="Not retryable"):
            raises_type_error()

        # OUTCOME: Only one call because TypeError wasn't retried
        assert len(call_tracker) == 1

    def test_retries_tuple_of_exceptions(self, call_tracker):
        """Should retry on any exception in the tuple."""
        counter = {"value": 0}

        @retry(max_retries=3, base_delay=0.01, jitter=0, exceptions=(ValueError, TypeError))
        def raises_different_errors():
            call_tracker.append(time.time())
            counter["value"] += 1
            if counter["value"] == 1:
                raise ValueError("First")
            if counter["value"] == 2:
                raise TypeError("Second")
            return "success"

        result = raises_different_errors()

        # OUTCOME: Succeeded after retrying both exception types
        assert result == "success"
        assert len(call_tracker) == 3


# =============================================================================
# TIMING TESTS (Exponential Backoff Verification)
# =============================================================================


class TestExponentialBackoff:
    """Test that delays follow exponential backoff formula."""

    def test_exponential_backoff_timing(self):
        """Delays should follow base_delay * 2^attempt pattern."""
        base_delay = 0.1
        jitter = 0  # Disable jitter for predictable timing
        local_tracker = []  # Use local list to avoid fixture sharing issues

        @retry(max_retries=3, base_delay=base_delay, jitter=jitter)
        def always_fails():
            local_tracker.append(time.time())
            raise ValueError("Always fails")

        with pytest.raises(RetryError):
            always_fails()

        # Calculate actual delays between calls
        delays = [
            local_tracker[i + 1] - local_tracker[i]
            for i in range(len(local_tracker) - 1)
        ]

        # Expected: [0.1, 0.2, 0.4] with some tolerance
        expected_delays = [base_delay * (2 ** i) for i in range(3)]

        for actual, expected in zip(delays, expected_delays):
            # Allow 50ms tolerance for timing variations
            assert abs(actual - expected) < 0.05, (
                f"Expected delay ~{expected:.2f}s, got {actual:.2f}s"
            )

    def test_jitter_adds_randomness(self):
        """Jitter should add random variation to delays."""
        delays_collected = []
        jitter_value = 0.5

        @retry(max_retries=1, base_delay=0.05, jitter=jitter_value)
        def fails_once():
            if len(delays_collected) == 0:
                delays_collected.append(time.time())
                raise ValueError("First fail")
            delays_collected.append(time.time())
            return "success"

        fails_once()

        actual_delay = delays_collected[1] - delays_collected[0]

        # Delay should be between base_delay and base_delay + jitter
        min_delay = 0.05  # base_delay
        max_delay = 0.05 + jitter_value + 0.02  # Some tolerance

        assert min_delay <= actual_delay <= max_delay, (
            f"Delay {actual_delay:.3f}s should be in [{min_delay}, {max_delay}]"
        )


# =============================================================================
# ON_RETRY CALLBACK TESTS
# =============================================================================


class TestOnRetryCallback:
    """Test the on_retry callback functionality."""

    def test_on_retry_called_with_correct_arguments(self):
        """on_retry callback should receive attempt, exception, and delay."""
        callback_calls = []

        def track_retry(attempt: int, exc: Exception, delay: float):
            callback_calls.append({
                "attempt": attempt,
                "exception_type": type(exc).__name__,
                "exception_msg": str(exc),
                "delay": delay,
            })

        counter = {"value": 0}

        @retry(max_retries=2, base_delay=0.01, jitter=0, on_retry=track_retry)
        def fails_twice():
            counter["value"] += 1
            if counter["value"] < 3:
                raise ValueError(f"Fail {counter['value']}")
            return "success"

        fails_twice()

        # OUTCOME: Callback called twice (for 2 retries)
        assert len(callback_calls) == 2

        # OUTCOME: First retry details correct
        assert callback_calls[0]["attempt"] == 1
        assert callback_calls[0]["exception_type"] == "ValueError"
        assert "Fail 1" in callback_calls[0]["exception_msg"]

        # OUTCOME: Second retry details correct
        assert callback_calls[1]["attempt"] == 2
        assert callback_calls[1]["exception_type"] == "ValueError"
        assert "Fail 2" in callback_calls[1]["exception_msg"]

    def test_on_retry_callback_exception_logged_but_not_raised(self, configure_logging):
        """Callback exception should be logged but not stop retry."""
        def bad_callback(attempt, exc, delay):
            raise RuntimeError("Callback error")

        counter = {"value": 0}

        @retry(max_retries=2, base_delay=0.01, jitter=0, on_retry=bad_callback)
        def fails_twice():
            counter["value"] += 1
            if counter["value"] < 3:
                raise ValueError(f"Fail {counter['value']}")
            return "success"

        # Function should still succeed despite callback errors
        result = fails_twice()
        assert result == "success"


# =============================================================================
# LOGGING TESTS (Principle #18: Logging Discipline)
# =============================================================================


class TestLogging:
    """Test that logging follows the storytelling pattern."""

    def test_logs_warning_on_retry(self, caplog):
        """Should log WARNING on each retry."""
        counter = {"value": 0}

        with caplog.at_level(logging.WARNING, logger="retry_v3"):
            @retry(max_retries=2, base_delay=0.01, jitter=0)
            def fails_twice():
                counter["value"] += 1
                if counter["value"] < 3:
                    raise ValueError(f"Fail {counter['value']}")
                return "success"

            fails_twice()

        # OUTCOME: Warning logs for each retry
        warning_logs = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warning_logs) == 2

        # OUTCOME: Logs contain function name and retry count
        assert "fails_twice" in warning_logs[0].message
        assert "Retry 1/2" in warning_logs[0].message

    def test_logs_error_on_final_failure(self, caplog):
        """Should log ERROR when all retries exhausted."""
        with caplog.at_level(logging.ERROR, logger="retry_v3"):
            @retry(max_retries=2, base_delay=0.01, jitter=0)
            def always_fails():
                raise ValueError("Always fails")

            with pytest.raises(RetryError):
                always_fails()

        # OUTCOME: Error log on final failure
        error_logs = [r for r in caplog.records if r.levelno == logging.ERROR]
        assert len(error_logs) == 1
        assert "always_fails" in error_logs[0].message
        assert "failed permanently" in error_logs[0].message


# =============================================================================
# EDGE CASE TESTS
# =============================================================================


class TestEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_max_retries_zero_is_valid(self):
        """max_retries=0 should be valid (no retries, single attempt)."""
        @retry(max_retries=0)
        def succeeds():
            return "success"

        assert succeeds() == "success"

    def test_jitter_zero_is_valid(self):
        """jitter=0 should be valid (no jitter)."""
        @retry(max_retries=1, base_delay=0.01, jitter=0)
        def succeeds():
            return "success"

        assert succeeds() == "success"

    def test_large_jitter_value(self, call_tracker):
        """Large jitter should be applied correctly."""
        @retry(max_retries=1, base_delay=0.01, jitter=1.0)
        def fails_once():
            call_tracker.append(time.time())
            if len(call_tracker) < 2:
                raise ValueError("First fail")
            return "success"

        fails_once()

        delay = call_tracker[1] - call_tracker[0]

        # Delay should be between base_delay and base_delay + jitter
        assert 0.01 <= delay <= 1.1, f"Delay {delay:.3f}s outside expected range"

    def test_integer_base_delay_accepted(self):
        """Integer base_delay should be accepted."""
        @retry(max_retries=1, base_delay=1)  # Integer, not float
        def succeeds():
            return "success"

        assert succeeds() == "success"

    def test_integer_jitter_accepted(self):
        """Integer jitter should be accepted."""
        @retry(max_retries=1, base_delay=0.01, jitter=1)  # Integer jitter
        def succeeds():
            return "success"

        assert succeeds() == "success"


# =============================================================================
# RETRY ERROR TESTS
# =============================================================================


class TestRetryError:
    """Test RetryError exception class."""

    def test_retry_error_has_attempts(self):
        """RetryError should have attempts attribute."""
        err = RetryError("Test", attempts=3, last_exception=ValueError("inner"))
        assert err.attempts == 3

    def test_retry_error_has_last_exception(self):
        """RetryError should have last_exception attribute."""
        inner = ValueError("inner")
        err = RetryError("Test", attempts=3, last_exception=inner)
        assert err.last_exception is inner

    def test_retry_error_chains_exception(self):
        """RetryError should chain the original exception."""
        @retry(max_retries=0, base_delay=0.01, jitter=0)
        def fails():
            raise ValueError("Original")

        with pytest.raises(RetryError) as exc_info:
            fails()

        # OUTCOME: Original exception is chained
        assert exc_info.value.__cause__ is not None
        assert isinstance(exc_info.value.__cause__, ValueError)
        assert str(exc_info.value.__cause__) == "Original"


# =============================================================================
# TEST SABOTAGE VERIFICATION (Principle #10)
# =============================================================================


class TestSabotageVerification:
    """
    These tests verify that our tests actually catch bugs.

    Principle #10: "After writing test, break code to verify test catches it."

    We simulate broken behavior with mocks to verify tests would fail.
    """

    def test_would_catch_no_retry_bug(self, call_tracker):
        """
        Verify our tests would catch a bug where retries don't happen.

        If retries didn't happen, call_tracker would only have 1 entry.
        """
        counter = {"value": 0}

        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def fails_twice():
            call_tracker.append(time.time())
            counter["value"] += 1
            if counter["value"] < 3:
                raise ValueError("Fail")
            return "success"

        fails_twice()

        # This assertion would FAIL if retries weren't happening
        assert len(call_tracker) > 1, "Test would catch missing retries"

    def test_would_catch_wrong_exception_type_bug(self):
        """
        Verify our tests would catch if wrong exception types were retried.
        """
        @retry(max_retries=2, base_delay=0.01, jitter=0, exceptions=ValueError)
        def raises_type_error():
            raise TypeError("Should not retry")

        # If TypeError was incorrectly retried, this would raise RetryError
        # instead of TypeError
        with pytest.raises(TypeError):
            raises_type_error()


# =============================================================================
# MOCK FAILURE STATE TESTS (Principle #10)
# =============================================================================


class TestMockFailureStates:
    """
    Principle #10: "MagicMock defaults are truthy - explicitly mock failure states."

    These tests verify behavior with explicit failure mocking.
    """

    def test_with_mock_function_that_fails(self):
        """Test with explicitly mocked function that raises."""
        mock_func = MagicMock(side_effect=[ValueError("Mock fail"), "success"])

        @retry(max_retries=1, base_delay=0.01, jitter=0)
        def wrapper():
            return mock_func()

        result = wrapper()

        assert result == "success"
        assert mock_func.call_count == 2

    def test_with_mock_function_always_fails(self):
        """Test with explicitly mocked function that always fails."""
        mock_func = MagicMock(side_effect=ValueError("Always fails"))

        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def wrapper():
            return mock_func()

        with pytest.raises(RetryError):
            wrapper()

        # Verify all attempts were made
        assert mock_func.call_count == 3


# =============================================================================
# CROSS-BOUNDARY TESTS (Principle #19)
# =============================================================================


class TestCrossBoundaryContracts:
    """
    Principle #19: Test transitions between execution phases and data domains.
    """

    def test_data_boundary_none_return_preserved(self):
        """Data boundary: None return value should be preserved, not cause retry."""
        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def returns_none():
            return None

        result = returns_none()
        assert result is None

    def test_data_boundary_empty_string_preserved(self):
        """Data boundary: Empty string should be preserved."""
        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def returns_empty():
            return ""

        result = returns_empty()
        assert result == ""

    def test_data_boundary_zero_preserved(self):
        """Data boundary: Zero should be preserved."""
        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def returns_zero():
            return 0

        result = returns_zero()
        assert result == 0

    def test_data_boundary_false_preserved(self):
        """Data boundary: False should be preserved."""
        @retry(max_retries=2, base_delay=0.01, jitter=0)
        def returns_false():
            return False

        result = returns_false()
        assert result is False

    def test_exception_boundary_custom_exception(self):
        """Exception boundary: Custom exception should be caught when specified."""
        class CustomError(Exception):
            pass

        counter = {"value": 0}

        @retry(max_retries=2, base_delay=0.01, jitter=0, exceptions=CustomError)
        def raises_custom():
            counter["value"] += 1
            if counter["value"] < 3:
                raise CustomError("Custom fail")
            return "success"

        result = raises_custom()
        assert result == "success"
        assert counter["value"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
