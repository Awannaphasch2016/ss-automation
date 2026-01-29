"""
Tests for FlakyRateLimiter that intermittently fail due to race condition.

Run with: python -m pytest test_flaky_rate_limiter.py -v

Some tests will fail ~10-30% of the time due to race condition in FlakyRateLimiter.
"""
import unittest
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Barrier

from flaky_rate_limiter import FlakyRateLimiter


class TestFlakyRateLimiterBasic(unittest.TestCase):
    """Basic tests that usually pass (single-threaded)."""

    def test_allows_under_limit(self):
        """Requests under limit should be allowed."""
        limiter = FlakyRateLimiter(max_requests=5)
        for _ in range(5):
            self.assertTrue(limiter.is_allowed("192.168.1.1"))

    def test_blocks_over_limit(self):
        """Requests over limit should be blocked."""
        limiter = FlakyRateLimiter(max_requests=3)
        for _ in range(3):
            self.assertTrue(limiter.is_allowed("192.168.1.1"))
        self.assertFalse(limiter.is_allowed("192.168.1.1"))

    def test_separate_ips(self):
        """Different IPs have separate limits."""
        limiter = FlakyRateLimiter(max_requests=2)
        self.assertTrue(limiter.is_allowed("10.0.0.1"))
        self.assertTrue(limiter.is_allowed("10.0.0.1"))
        self.assertFalse(limiter.is_allowed("10.0.0.1"))
        # Different IP should still be allowed
        self.assertTrue(limiter.is_allowed("10.0.0.2"))

    def test_invalid_max_requests(self):
        """Should raise for invalid max_requests."""
        with self.assertRaises(ValueError):
            FlakyRateLimiter(max_requests=0)
        with self.assertRaises(ValueError):
            FlakyRateLimiter(max_requests=-1)

    def test_empty_ip(self):
        """Should raise for empty IP."""
        limiter = FlakyRateLimiter(max_requests=5)
        with self.assertRaises(ValueError):
            limiter.is_allowed("")


class TestFlakyRateLimiterConcurrent(unittest.TestCase):
    """
    Concurrent tests that expose the race condition.
    These tests SHOULD fail intermittently - that's the bug we want to find.
    """

    def test_concurrent_requests_simple(self):
        """
        FLAKY TEST: Fails ~20% due to race condition.

        When multiple threads call is_allowed() simultaneously,
        more than max_requests may be allowed due to check-then-act race.
        """
        limiter = FlakyRateLimiter(max_requests=5, window_seconds=60)

        def make_request():
            return limiter.is_allowed("192.168.1.1")

        # Run 10 concurrent requests - only 5 should succeed
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(10)]
            results = [f.result() for f in as_completed(futures)]

        allowed = sum(1 for r in results if r)
        # Due to race condition, this may be > 5
        self.assertEqual(
            allowed, 5,
            f"Expected exactly 5 allowed, got {allowed}. "
            f"Race condition may have allowed extra requests."
        )

    def test_concurrent_requests_with_barrier(self):
        """
        FLAKY TEST: Uses barrier to maximize race window.

        All threads wait at barrier, then call is_allowed simultaneously.
        This maximizes the chance of hitting the race condition.
        """
        limiter = FlakyRateLimiter(max_requests=3, window_seconds=60)
        num_threads = 6
        barrier = Barrier(num_threads)
        results = []

        def make_request_synchronized():
            barrier.wait()  # All threads start at same time
            result = limiter.is_allowed("10.0.0.1")
            return result

        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(make_request_synchronized) for _ in range(num_threads)]
            results = [f.result() for f in as_completed(futures)]

        allowed = sum(1 for r in results if r)
        # With barrier, race is almost guaranteed - should get > 3
        self.assertEqual(
            allowed, 3,
            f"Expected exactly 3 allowed, got {allowed}. "
            f"Barrier-synchronized test exposed race condition."
        )

    def test_rapid_sequential_requests(self):
        """
        FLAKY TEST: Rapid sequential requests can also race.

        The _cleanup method has a sleep that creates a window for race.
        """
        limiter = FlakyRateLimiter(max_requests=3, window_seconds=60)

        # Fire requests as fast as possible
        results = [limiter.is_allowed("rapid.test") for _ in range(6)]

        allowed = sum(1 for r in results if r)
        denied = sum(1 for r in results if not r)

        self.assertEqual(allowed, 3, f"Expected 3 allowed, got {allowed}")
        self.assertEqual(denied, 3, f"Expected 3 denied, got {denied}")

    def test_stress_many_threads(self):
        """
        FLAKY TEST: High concurrency stress test.

        With 50 threads and limit of 10, we should see exactly 10 allowed.
        Race condition makes this fail consistently.
        """
        limiter = FlakyRateLimiter(max_requests=10, window_seconds=60)
        num_threads = 50

        def make_request():
            time.sleep(0.0001)  # Tiny jitter
            return limiter.is_allowed("stress.test")

        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            futures = [executor.submit(make_request) for _ in range(num_threads)]
            results = [f.result() for f in as_completed(futures)]

        allowed = sum(1 for r in results if r)
        self.assertLessEqual(
            allowed, 10,
            f"Expected at most 10 allowed, got {allowed}. "
            f"Race condition allowed {allowed - 10} extra requests."
        )


class TestFlakyRateLimiterWindow(unittest.TestCase):
    """Window expiration tests."""

    def test_window_expiration(self):
        """Requests should be allowed again after window expires."""
        limiter = FlakyRateLimiter(max_requests=2, window_seconds=0.1)  # 100ms window

        # Use up limit
        self.assertTrue(limiter.is_allowed("expire.test"))
        self.assertTrue(limiter.is_allowed("expire.test"))
        self.assertFalse(limiter.is_allowed("expire.test"))

        # Wait for window to expire
        time.sleep(0.15)

        # Should be allowed again
        self.assertTrue(limiter.is_allowed("expire.test"))


if __name__ == "__main__":
    unittest.main()
