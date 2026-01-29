"""
Tests for retry decorator with exponential backoff.

Run with: python -m pytest test_retry_decorator.py -v

Tests follow testing principles:
- #10: Test outcomes, not execution. Verify results, not just that functions were called.
- #19: Cross-boundary testing - test parameter validation boundaries.
"""
import logging
import time
import unittest
from unittest.mock import MagicMock, patch

from retry_decorator import retry, configure_logging


class TestRetryDecoratorValidation(unittest.TestCase):
    """Test input validation at decoration time (defensive programming)."""

    def test_max_retries_negative_raises_valueerror(self):
        """max_retries must be non-negative."""
        with self.assertRaises(ValueError) as ctx:
            @retry(max_retries=-1)
            def func():
                pass
        self.assertIn("max_retries", str(ctx.exception))
        self.assertIn("-1", str(ctx.exception))

    def test_max_retries_non_integer_raises_valueerror(self):
        """max_retries must be an integer."""
        with self.assertRaises(ValueError) as ctx:
            @retry(max_retries=2.5)
            def func():
                pass
        self.assertIn("max_retries", str(ctx.exception))

    def test_max_retries_string_raises_valueerror(self):
        """max_retries cannot be a string."""
        with self.assertRaises(ValueError) as ctx:
            @retry(max_retries="3")
            def func():
                pass
        self.assertIn("max_retries", str(ctx.exception))

    def test_base_delay_zero_raises_valueerror(self):
        """base_delay must be positive."""
        with self.assertRaises(ValueError) as ctx:
            @retry(base_delay=0)
            def func():
                pass
        self.assertIn("base_delay", str(ctx.exception))

    def test_base_delay_negative_raises_valueerror(self):
        """base_delay must be positive."""
        with self.assertRaises(ValueError) as ctx:
            @retry(base_delay=-1.0)
            def func():
                pass
        self.assertIn("base_delay", str(ctx.exception))

    def test_base_delay_non_numeric_raises_valueerror(self):
        """base_delay must be a number."""
        with self.assertRaises(ValueError) as ctx:
            @retry(base_delay="fast")
            def func():
                pass
        self.assertIn("base_delay", str(ctx.exception))

    def test_jitter_range_not_tuple_raises_valueerror(self):
        """jitter_range must be a tuple."""
        with self.assertRaises(ValueError) as ctx:
            @retry(jitter_range=[0.0, 1.0])
            def func():
                pass
        self.assertIn("jitter_range", str(ctx.exception))

    def test_jitter_range_wrong_length_raises_valueerror(self):
        """jitter_range must have exactly 2 elements."""
        with self.assertRaises(ValueError) as ctx:
            @retry(jitter_range=(0.0, 0.5, 1.0))
            def func():
                pass
        self.assertIn("jitter_range", str(ctx.exception))

    def test_jitter_range_negative_raises_valueerror(self):
        """jitter_range values must be non-negative."""
        with self.assertRaises(ValueError) as ctx:
            @retry(jitter_range=(-0.5, 1.0))
            def func():
                pass
        self.assertIn("jitter_range", str(ctx.exception))

    def test_jitter_range_min_greater_than_max_raises_valueerror(self):
        """jitter_range min must be <= max."""
        with self.assertRaises(ValueError) as ctx:
            @retry(jitter_range=(2.0, 1.0))
            def func():
                pass
        self.assertIn("jitter_range", str(ctx.exception))

    def test_exceptions_not_exception_type_raises_valueerror(self):
        """exceptions must be exception type(s)."""
        with self.assertRaises(ValueError) as ctx:
            @retry(exceptions="ValueError")
            def func():
                pass
        self.assertIn("exceptions", str(ctx.exception))

    def test_exceptions_tuple_with_non_exception_raises_valueerror(self):
        """exceptions tuple must contain only exception types."""
        with self.assertRaises(ValueError) as ctx:
            @retry(exceptions=(ValueError, "NotAnException"))
            def func():
                pass
        self.assertIn("exceptions", str(ctx.exception))


class TestRetryDecoratorBasic(unittest.TestCase):
    """Basic functionality tests."""

    def test_successful_function_returns_value(self):
        """Function that succeeds on first call returns its value."""
        @retry(max_retries=3)
        def always_works():
            return "success"

        self.assertEqual(always_works(), "success")

    def test_function_preserves_args_kwargs(self):
        """Decorated function receives correct arguments."""
        @retry(max_retries=1)
        def echo(a, b, c=None):
            return (a, b, c)

        result = echo(1, 2, c=3)
        self.assertEqual(result, (1, 2, 3))

    def test_functools_wraps_preserves_metadata(self):
        """Decorator preserves function metadata."""
        @retry(max_retries=1)
        def documented_function():
            """This is the docstring."""
            pass

        self.assertEqual(documented_function.__name__, "documented_function")
        self.assertEqual(documented_function.__doc__, "This is the docstring.")

    def test_max_retries_zero_no_retry(self):
        """With max_retries=0, function is called once then exception raised."""
        call_count = 0

        @retry(max_retries=0, base_delay=0.001)
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("always fails")

        with self.assertRaises(ValueError):
            always_fails()

        self.assertEqual(call_count, 1)  # Only initial attempt, no retries


class TestRetryDecoratorRetryBehavior(unittest.TestCase):
    """Tests for retry behavior with mocked time.sleep."""

    @patch("retry_decorator.time.sleep")
    def test_retries_correct_number_of_times(self, mock_sleep):
        """Function is retried max_retries times before giving up."""
        call_count = 0

        @retry(max_retries=3, base_delay=1.0, jitter_range=(0.0, 0.0))
        def always_fails():
            nonlocal call_count
            call_count += 1
            raise ValueError("always fails")

        with self.assertRaises(ValueError):
            always_fails()

        # Initial attempt + 3 retries = 4 total calls
        self.assertEqual(call_count, 4)
        # Sleep called 3 times (between retries)
        self.assertEqual(mock_sleep.call_count, 3)

    @patch("retry_decorator.time.sleep")
    def test_exponential_backoff_delays(self, mock_sleep):
        """Delays follow exponential backoff pattern."""
        @retry(max_retries=3, base_delay=1.0, jitter_range=(0.0, 0.0))
        def always_fails():
            raise ValueError("fail")

        with self.assertRaises(ValueError):
            always_fails()

        # Verify exponential delays: 1.0, 2.0, 4.0
        calls = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertEqual(calls, [1.0, 2.0, 4.0])

    @patch("retry_decorator.time.sleep")
    def test_succeeds_on_retry(self, mock_sleep):
        """Function that fails then succeeds returns correctly."""
        call_count = 0

        @retry(max_retries=3, base_delay=0.1, jitter_range=(0.0, 0.0))
        def fails_twice():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError(f"fail #{call_count}")
            return "success"

        result = fails_twice()

        self.assertEqual(result, "success")
        self.assertEqual(call_count, 3)  # Failed twice, succeeded on third
        self.assertEqual(mock_sleep.call_count, 2)  # Slept twice

    @patch("retry_decorator.time.sleep")
    def test_only_catches_specified_exceptions(self, mock_sleep):
        """Only specified exceptions trigger retry."""
        call_count = 0

        @retry(max_retries=3, exceptions=ValueError)
        def raises_type_error():
            nonlocal call_count
            call_count += 1
            raise TypeError("wrong type")

        with self.assertRaises(TypeError):
            raises_type_error()

        # Should not retry on TypeError
        self.assertEqual(call_count, 1)
        mock_sleep.assert_not_called()

    @patch("retry_decorator.time.sleep")
    def test_catches_tuple_of_exceptions(self, mock_sleep):
        """Catches multiple exception types when specified as tuple."""
        call_count = 0

        @retry(max_retries=2, exceptions=(ValueError, TypeError), base_delay=0.1, jitter_range=(0.0, 0.0))
        def raises_different_errors():
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise ValueError("value error")
            elif call_count == 2:
                raise TypeError("type error")
            return "success"

        result = raises_different_errors()

        self.assertEqual(result, "success")
        self.assertEqual(call_count, 3)


class TestRetryDecoratorJitter(unittest.TestCase):
    """Tests for jitter functionality."""

    @patch("retry_decorator.time.sleep")
    @patch("retry_decorator.random.uniform")
    def test_jitter_added_to_delay(self, mock_uniform, mock_sleep):
        """Jitter is added to exponential delay."""
        mock_uniform.return_value = 0.5  # Fixed jitter value

        @retry(max_retries=1, base_delay=1.0, jitter_range=(0.0, 1.0))
        def always_fails():
            raise ValueError("fail")

        with self.assertRaises(ValueError):
            always_fails()

        # Delay should be base_delay + jitter = 1.0 + 0.5 = 1.5
        mock_sleep.assert_called_once_with(1.5)

    @patch("retry_decorator.time.sleep")
    def test_jitter_range_used(self, mock_sleep):
        """Jitter uses the specified range."""
        delays = []

        original_sleep = mock_sleep
        def capture_delay(delay):
            delays.append(delay)

        mock_sleep.side_effect = capture_delay

        @retry(max_retries=10, base_delay=1.0, jitter_range=(0.1, 0.2))
        def always_fails():
            raise ValueError("fail")

        with self.assertRaises(ValueError):
            always_fails()

        # All delays should have jitter between 0.1 and 0.2
        # For attempt 0: delay = 1.0 + jitter (1.1 to 1.2)
        # For attempt 1: delay = 2.0 + jitter (2.1 to 2.2)
        # etc.
        for i, delay in enumerate(delays):
            expected_base = 1.0 * (2 ** i)
            self.assertGreaterEqual(delay, expected_base + 0.1)
            self.assertLessEqual(delay, expected_base + 0.2)


class TestRetryDecoratorLogging(unittest.TestCase):
    """Tests for logging behavior."""

    @patch("retry_decorator.time.sleep")
    def test_logs_retry_attempts(self, mock_sleep):
        """Each retry attempt is logged."""
        @retry(max_retries=2, base_delay=0.1, jitter_range=(0.0, 0.0))
        def fails_then_succeeds():
            if not hasattr(fails_then_succeeds, '_calls'):
                fails_then_succeeds._calls = 0
            fails_then_succeeds._calls += 1
            if fails_then_succeeds._calls < 2:
                raise ValueError("temporary failure")
            return "success"

        with self.assertLogs("retry_decorator", level="WARNING") as log_context:
            result = fails_then_succeeds()

        self.assertEqual(result, "success")
        # Should have one WARNING log for the retry
        self.assertEqual(len(log_context.output), 1)
        self.assertIn("Retry 1/2", log_context.output[0])
        self.assertIn("fails_then_succeeds", log_context.output[0])

    @patch("retry_decorator.time.sleep")
    def test_logs_final_failure(self, mock_sleep):
        """Final failure is logged at ERROR level."""
        @retry(max_retries=1, base_delay=0.1, jitter_range=(0.0, 0.0))
        def always_fails():
            raise ValueError("permanent failure")

        with self.assertLogs("retry_decorator", level="ERROR") as log_context:
            with self.assertRaises(ValueError):
                always_fails()

        # Check for ERROR level log
        error_logs = [l for l in log_context.output if "ERROR" in l]
        self.assertGreaterEqual(len(error_logs), 1)
        self.assertIn("failed after 2 attempts", error_logs[0])


class TestRetryDecoratorEdgeCases(unittest.TestCase):
    """Edge case tests."""

    def test_base_delay_as_integer(self):
        """base_delay can be an integer."""
        @retry(max_retries=1, base_delay=1)  # Integer, not float
        def works():
            return "ok"

        self.assertEqual(works(), "ok")

    def test_jitter_range_zero_zero(self):
        """jitter_range (0.0, 0.0) means no jitter."""
        @retry(max_retries=0, base_delay=1.0, jitter_range=(0.0, 0.0))
        def works():
            return "ok"

        self.assertEqual(works(), "ok")

    @patch("retry_decorator.time.sleep")
    def test_large_max_retries(self, mock_sleep):
        """Large max_retries value works correctly."""
        call_count = 0

        @retry(max_retries=100, base_delay=0.001, jitter_range=(0.0, 0.0))
        def succeeds_on_50th():
            nonlocal call_count
            call_count += 1
            if call_count < 50:
                raise ValueError("not yet")
            return "finally"

        result = succeeds_on_50th()

        self.assertEqual(result, "finally")
        self.assertEqual(call_count, 50)

    def test_exception_message_preserved(self):
        """Original exception message is preserved when all retries fail."""
        @retry(max_retries=0)
        def raises_with_message():
            raise ValueError("specific error message")

        with self.assertRaises(ValueError) as ctx:
            raises_with_message()

        self.assertEqual(str(ctx.exception), "specific error message")

    @patch("retry_decorator.time.sleep")
    def test_exception_type_preserved(self, mock_sleep):
        """Original exception type is preserved after retries."""
        class CustomError(Exception):
            pass

        @retry(max_retries=1, exceptions=CustomError, base_delay=0.001)
        def raises_custom():
            raise CustomError("custom")

        with self.assertRaises(CustomError):
            raises_custom()


class TestRetryDecoratorTimingReal(unittest.TestCase):
    """Real timing tests (not mocked) - run with actual delays."""

    def test_actual_delay_timing(self):
        """Verify actual timing with small delays."""
        call_count = 0
        timestamps = []

        @retry(max_retries=2, base_delay=0.05, jitter_range=(0.0, 0.0))
        def track_timing():
            nonlocal call_count
            timestamps.append(time.time())
            call_count += 1
            if call_count < 3:
                raise ValueError("fail")
            return "success"

        result = track_timing()

        self.assertEqual(result, "success")
        self.assertEqual(len(timestamps), 3)

        # First delay: ~0.05s (base_delay * 2^0)
        delay1 = timestamps[1] - timestamps[0]
        self.assertGreaterEqual(delay1, 0.04)  # Allow small variance
        self.assertLessEqual(delay1, 0.1)

        # Second delay: ~0.10s (base_delay * 2^1)
        delay2 = timestamps[2] - timestamps[1]
        self.assertGreaterEqual(delay2, 0.09)
        self.assertLessEqual(delay2, 0.15)


class TestConfigureLogging(unittest.TestCase):
    """Tests for configure_logging helper."""

    def test_configure_logging_sets_level(self):
        """configure_logging sets the specified level."""
        # Just verify it doesn't raise
        configure_logging(level=logging.DEBUG)
        configure_logging(level=logging.INFO)


if __name__ == "__main__":
    unittest.main()
