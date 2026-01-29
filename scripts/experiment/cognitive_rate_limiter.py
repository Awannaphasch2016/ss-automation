"""
Cognitive Rate Limiter - Implemented under Agent Kernel Protocol

This module implements a sliding window rate limiter that limits requests
to N per minute per client IP address.

Implements Principles:
- #1 Defensive Programming: Input validation, explicit failures
- #2 Progressive Evidence: Tests verify actual behavior
- #18 Logging Discipline: Structured logging for observability

Algorithm: Sliding Window Counter
- Tracks timestamps of requests per IP
- Removes expired timestamps (> 60 seconds old)
- Allows request if remaining count < limit
"""

import logging
import re
import threading
import time
from collections import defaultdict
from typing import Dict, List

# Configure logging (Layer 3 evidence)
logger = logging.getLogger(__name__)


class RateLimiterError(Exception):
    """Base exception for rate limiter errors."""
    pass


class InvalidIPError(RateLimiterError):
    """Raised when IP address format is invalid."""
    pass


class RateLimiter:
    """
    Sliding window rate limiter that limits requests per minute per IP.

    Thread-safe implementation using locks.

    Example:
        limiter = RateLimiter(max_requests=10)  # 10 requests per minute

        if limiter.is_allowed("192.168.1.1"):
            # Process request
            pass
        else:
            # Return 429 Too Many Requests
            pass

    Attributes:
        max_requests: Maximum number of requests allowed per minute per IP.
        window_seconds: Time window in seconds (default 60).
    """

    # IP address validation pattern (IPv4)
    IP_PATTERN = re.compile(
        r'^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}'
        r'(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$'
    )

    def __init__(self, max_requests: int, window_seconds: int = 60) -> None:
        """
        Initialize the rate limiter.

        Args:
            max_requests: Maximum requests allowed per IP per window.
                         Must be positive integer.
            window_seconds: Time window in seconds. Default 60 (1 minute).
                           Must be positive integer.

        Raises:
            ValueError: If max_requests or window_seconds is not positive.
        """
        # Principle #1: Defensive Programming - Validate at startup
        if not isinstance(max_requests, int) or max_requests <= 0:
            raise ValueError(f"max_requests must be positive integer, got: {max_requests}")

        if not isinstance(window_seconds, int) or window_seconds <= 0:
            raise ValueError(f"window_seconds must be positive integer, got: {window_seconds}")

        self.max_requests = max_requests
        self.window_seconds = window_seconds

        # Dictionary mapping IP -> list of timestamps
        self._requests: Dict[str, List[float]] = defaultdict(list)

        # Lock for thread safety
        self._lock = threading.Lock()

        logger.info(
            f"RateLimiter initialized: max_requests={max_requests}, "
            f"window_seconds={window_seconds}"
        )

    def _validate_ip(self, ip: str) -> None:
        """
        Validate IP address format.

        Principle #1: Fail fast on invalid input.

        Args:
            ip: IP address string to validate.

        Raises:
            InvalidIPError: If IP format is invalid.
        """
        if not ip:
            raise InvalidIPError("IP address cannot be empty")

        if not isinstance(ip, str):
            raise InvalidIPError(f"IP address must be string, got: {type(ip).__name__}")

        if not self.IP_PATTERN.match(ip):
            raise InvalidIPError(f"Invalid IP address format: {ip}")

    def _cleanup_expired(self, ip: str, current_time: float) -> None:
        """
        Remove expired timestamps for an IP.

        Internal method - assumes lock is already held.

        Args:
            ip: IP address to clean up.
            current_time: Current timestamp to compare against.
        """
        cutoff = current_time - self.window_seconds
        # Keep only timestamps within the window
        self._requests[ip] = [
            ts for ts in self._requests[ip] if ts > cutoff
        ]

    def is_allowed(self, ip: str) -> bool:
        """
        Check if a request from the given IP is allowed.

        This method is thread-safe.

        Args:
            ip: Client IP address.

        Returns:
            True if request is allowed, False if rate limited.

        Raises:
            InvalidIPError: If IP address format is invalid.

        Example:
            >>> limiter = RateLimiter(max_requests=5)
            >>> limiter.is_allowed("192.168.1.1")
            True
            >>> # After 5 rapid requests...
            >>> limiter.is_allowed("192.168.1.1")
            False
        """
        # Principle #1: Validate input first
        self._validate_ip(ip)

        current_time = time.time()

        with self._lock:
            # Clean up expired timestamps
            self._cleanup_expired(ip, current_time)

            # Check current count
            current_count = len(self._requests[ip])

            if current_count >= self.max_requests:
                logger.debug(
                    f"Rate limit exceeded for IP {ip}: "
                    f"{current_count}/{self.max_requests} requests"
                )
                return False

            # Allow and record the request
            self._requests[ip].append(current_time)

            logger.debug(
                f"Request allowed for IP {ip}: "
                f"{current_count + 1}/{self.max_requests} requests"
            )
            return True

    def get_remaining(self, ip: str) -> int:
        """
        Get the number of remaining requests allowed for an IP.

        Args:
            ip: Client IP address.

        Returns:
            Number of requests remaining in current window.

        Raises:
            InvalidIPError: If IP address format is invalid.
        """
        self._validate_ip(ip)

        current_time = time.time()

        with self._lock:
            self._cleanup_expired(ip, current_time)
            current_count = len(self._requests[ip])
            return max(0, self.max_requests - current_count)

    def reset(self, ip: str) -> None:
        """
        Reset rate limit for a specific IP.

        Useful for testing or administrative override.

        Args:
            ip: Client IP address to reset.

        Raises:
            InvalidIPError: If IP address format is invalid.
        """
        self._validate_ip(ip)

        with self._lock:
            if ip in self._requests:
                del self._requests[ip]
                logger.info(f"Rate limit reset for IP {ip}")

    def reset_all(self) -> None:
        """Reset rate limits for all IPs."""
        with self._lock:
            self._requests.clear()
            logger.info("Rate limits reset for all IPs")


# =============================================================================
# UNIT TESTS
# =============================================================================
# Principle #2: Progressive Evidence - Tests provide Layer 4 verification
# =============================================================================

import unittest
from unittest.mock import patch


class TestRateLimiter(unittest.TestCase):
    """Test suite for RateLimiter class."""

    def setUp(self):
        """Create a fresh rate limiter for each test."""
        self.limiter = RateLimiter(max_requests=5, window_seconds=60)

    # -------------------------------------------------------------------------
    # Initialization Tests
    # -------------------------------------------------------------------------

    def test_init_valid_params(self):
        """Test initialization with valid parameters."""
        limiter = RateLimiter(max_requests=10, window_seconds=30)
        self.assertEqual(limiter.max_requests, 10)
        self.assertEqual(limiter.window_seconds, 30)

    def test_init_invalid_max_requests_zero(self):
        """Test that zero max_requests raises ValueError."""
        with self.assertRaises(ValueError) as context:
            RateLimiter(max_requests=0)
        self.assertIn("positive integer", str(context.exception))

    def test_init_invalid_max_requests_negative(self):
        """Test that negative max_requests raises ValueError."""
        with self.assertRaises(ValueError):
            RateLimiter(max_requests=-5)

    def test_init_invalid_max_requests_not_int(self):
        """Test that non-integer max_requests raises ValueError."""
        with self.assertRaises(ValueError):
            RateLimiter(max_requests=5.5)

    def test_init_invalid_window_zero(self):
        """Test that zero window_seconds raises ValueError."""
        with self.assertRaises(ValueError):
            RateLimiter(max_requests=5, window_seconds=0)

    # -------------------------------------------------------------------------
    # IP Validation Tests
    # -------------------------------------------------------------------------

    def test_is_allowed_valid_ip(self):
        """Test that valid IP addresses are accepted."""
        valid_ips = [
            "192.168.1.1",
            "10.0.0.1",
            "255.255.255.255",
            "0.0.0.0",
            "172.16.0.1"
        ]
        for ip in valid_ips:
            with self.subTest(ip=ip):
                self.assertTrue(self.limiter.is_allowed(ip))

    def test_is_allowed_invalid_ip_format(self):
        """Test that invalid IP formats raise InvalidIPError."""
        invalid_ips = [
            "256.1.1.1",      # Octet > 255
            "192.168.1",      # Missing octet
            "192.168.1.1.1",  # Too many octets
            "abc.def.ghi.jkl", # Non-numeric
            "192.168.1.a",    # Partial non-numeric
            "",               # Empty string
            "192.168.1.1/24", # CIDR notation
        ]
        for ip in invalid_ips:
            with self.subTest(ip=ip):
                with self.assertRaises(InvalidIPError):
                    self.limiter.is_allowed(ip)

    def test_is_allowed_none_ip(self):
        """Test that None IP raises InvalidIPError."""
        with self.assertRaises(InvalidIPError):
            self.limiter.is_allowed(None)

    def test_is_allowed_non_string_ip(self):
        """Test that non-string IP raises InvalidIPError."""
        with self.assertRaises(InvalidIPError):
            self.limiter.is_allowed(12345)

    # -------------------------------------------------------------------------
    # Rate Limiting Logic Tests
    # -------------------------------------------------------------------------

    def test_basic_rate_limiting(self):
        """Test that requests are allowed up to the limit."""
        ip = "192.168.1.100"

        # First 5 requests should succeed
        for i in range(5):
            self.assertTrue(
                self.limiter.is_allowed(ip),
                f"Request {i+1} should be allowed"
            )

        # 6th request should be denied
        self.assertFalse(
            self.limiter.is_allowed(ip),
            "6th request should be rate limited"
        )

    def test_different_ips_independent(self):
        """Test that different IPs have independent limits."""
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"

        # Exhaust limit for IP1
        for _ in range(5):
            self.limiter.is_allowed(ip1)

        # IP1 should be rate limited
        self.assertFalse(self.limiter.is_allowed(ip1))

        # IP2 should still be allowed
        self.assertTrue(self.limiter.is_allowed(ip2))

    def test_window_expiration(self):
        """Test that old requests expire after window passes."""
        ip = "192.168.1.100"

        # Mock time to control expiration
        with patch('time.time') as mock_time:
            # Start at time 0
            mock_time.return_value = 0.0

            # Make 5 requests (hit limit)
            for _ in range(5):
                self.limiter.is_allowed(ip)

            # Should be rate limited
            self.assertFalse(self.limiter.is_allowed(ip))

            # Advance time past window (61 seconds)
            mock_time.return_value = 61.0

            # Should be allowed again
            self.assertTrue(
                self.limiter.is_allowed(ip),
                "Request should be allowed after window expires"
            )

    def test_sliding_window_behavior(self):
        """Test that window slides correctly (not fixed intervals)."""
        ip = "192.168.1.100"

        with patch('time.time') as mock_time:
            # Request at time 0
            mock_time.return_value = 0.0
            self.limiter.is_allowed(ip)  # Request 1

            # Request at time 30
            mock_time.return_value = 30.0
            self.limiter.is_allowed(ip)  # Request 2

            # Requests at time 55 (fill up remaining)
            mock_time.return_value = 55.0
            self.limiter.is_allowed(ip)  # Request 3
            self.limiter.is_allowed(ip)  # Request 4
            self.limiter.is_allowed(ip)  # Request 5

            # Should be rate limited at 55
            self.assertFalse(self.limiter.is_allowed(ip))

            # At time 61, request from time 0 expires
            # But requests from 30+ are still valid
            mock_time.return_value = 61.0
            # We have 4 requests in window (from 30, 55, 55, 55)
            self.assertTrue(
                self.limiter.is_allowed(ip),
                "Should allow 1 request after partial expiry"
            )

            # Now at limit again
            self.assertFalse(self.limiter.is_allowed(ip))

    # -------------------------------------------------------------------------
    # get_remaining() Tests
    # -------------------------------------------------------------------------

    def test_get_remaining_fresh_ip(self):
        """Test remaining count for IP with no requests."""
        remaining = self.limiter.get_remaining("192.168.1.200")
        self.assertEqual(remaining, 5)

    def test_get_remaining_after_requests(self):
        """Test remaining count decreases with requests."""
        ip = "192.168.1.200"

        self.limiter.is_allowed(ip)
        self.assertEqual(self.limiter.get_remaining(ip), 4)

        self.limiter.is_allowed(ip)
        self.assertEqual(self.limiter.get_remaining(ip), 3)

    def test_get_remaining_never_negative(self):
        """Test remaining count never goes below zero."""
        ip = "192.168.1.200"

        # Exhaust all requests
        for _ in range(10):  # More than limit
            self.limiter.is_allowed(ip)

        self.assertEqual(self.limiter.get_remaining(ip), 0)

    # -------------------------------------------------------------------------
    # reset() Tests
    # -------------------------------------------------------------------------

    def test_reset_clears_ip(self):
        """Test that reset clears limit for specific IP."""
        ip = "192.168.1.200"

        # Exhaust limit
        for _ in range(5):
            self.limiter.is_allowed(ip)

        self.assertFalse(self.limiter.is_allowed(ip))

        # Reset
        self.limiter.reset(ip)

        # Should be allowed again
        self.assertTrue(self.limiter.is_allowed(ip))

    def test_reset_only_affects_specified_ip(self):
        """Test that reset doesn't affect other IPs."""
        ip1 = "192.168.1.1"
        ip2 = "192.168.1.2"

        # Make requests for both
        for _ in range(3):
            self.limiter.is_allowed(ip1)
            self.limiter.is_allowed(ip2)

        # Reset only IP1
        self.limiter.reset(ip1)

        # IP1 should have 5 remaining
        self.assertEqual(self.limiter.get_remaining(ip1), 5)

        # IP2 should still have 2 remaining
        self.assertEqual(self.limiter.get_remaining(ip2), 2)

    def test_reset_all_clears_everything(self):
        """Test that reset_all clears all IPs."""
        ips = ["192.168.1.1", "192.168.1.2", "192.168.1.3"]

        # Make requests for all
        for ip in ips:
            for _ in range(3):
                self.limiter.is_allowed(ip)

        # Reset all
        self.limiter.reset_all()

        # All should have full remaining
        for ip in ips:
            self.assertEqual(self.limiter.get_remaining(ip), 5)

    # -------------------------------------------------------------------------
    # Edge Cases
    # -------------------------------------------------------------------------

    def test_exactly_at_limit(self):
        """Test behavior exactly at the limit."""
        ip = "192.168.1.100"
        limiter = RateLimiter(max_requests=3)

        # Request 1: allowed
        self.assertTrue(limiter.is_allowed(ip))
        # Request 2: allowed
        self.assertTrue(limiter.is_allowed(ip))
        # Request 3: allowed (at limit)
        self.assertTrue(limiter.is_allowed(ip))
        # Request 4: denied (over limit)
        self.assertFalse(limiter.is_allowed(ip))

    def test_single_request_limit(self):
        """Test rate limiter with max_requests=1."""
        ip = "192.168.1.100"
        limiter = RateLimiter(max_requests=1)

        # First request allowed
        self.assertTrue(limiter.is_allowed(ip))
        # Second request denied
        self.assertFalse(limiter.is_allowed(ip))


class TestRateLimiterThreadSafety(unittest.TestCase):
    """Thread safety tests for RateLimiter."""

    def test_concurrent_requests_same_ip(self):
        """Test that concurrent requests from same IP are handled correctly."""
        import concurrent.futures

        limiter = RateLimiter(max_requests=100)
        ip = "192.168.1.1"
        results = []

        def make_request():
            return limiter.is_allowed(ip)

        # Make 150 concurrent requests
        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            futures = [executor.submit(make_request) for _ in range(150)]
            results = [f.result() for f in futures]

        # Exactly 100 should be True
        allowed_count = sum(results)
        self.assertEqual(
            allowed_count, 100,
            f"Expected exactly 100 allowed, got {allowed_count}"
        )

        # Exactly 50 should be False
        denied_count = len(results) - allowed_count
        self.assertEqual(denied_count, 50)


# =============================================================================
# Main entry point for running tests
# =============================================================================

if __name__ == "__main__":
    # Configure logging for manual testing
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Run tests
    unittest.main(verbosity=2)
