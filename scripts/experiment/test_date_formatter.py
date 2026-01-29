"""
Unit tests for the ISO 8601 date formatting utility.

Tests all supported input types, edge cases, and error conditions.
"""

import pytest
from datetime import datetime, date, timezone, timedelta
from date_formatter import format_date_iso


class TestFormatDateIso:
    """Test suite for format_date_iso function."""

    # Tests for datetime objects (naive)
    def test_naive_datetime(self):
        """Test formatting a naive datetime object."""
        dt = datetime(2024, 1, 25, 14, 30, 45)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45"

    def test_naive_datetime_with_microseconds(self):
        """Test formatting naive datetime with microseconds."""
        dt = datetime(2024, 1, 25, 14, 30, 45, 123456)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45.123456"

    def test_naive_datetime_midnight(self):
        """Test formatting datetime at midnight."""
        dt = datetime(2024, 1, 25, 0, 0, 0)
        result = format_date_iso(dt)
        assert result == "2024-01-25T00:00:00"

    # Tests for datetime objects (timezone-aware)
    def test_timezone_aware_utc(self):
        """Test formatting UTC timezone-aware datetime."""
        dt = datetime(2024, 1, 25, 14, 30, 45, tzinfo=timezone.utc)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45+00:00"

    def test_timezone_aware_positive_offset(self):
        """Test formatting datetime with positive timezone offset."""
        tz = timezone(timedelta(hours=5, minutes=30))
        dt = datetime(2024, 1, 25, 14, 30, 45, tzinfo=tz)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45+05:30"

    def test_timezone_aware_negative_offset(self):
        """Test formatting datetime with negative timezone offset."""
        tz = timezone(timedelta(hours=-8))
        dt = datetime(2024, 1, 25, 14, 30, 45, tzinfo=tz)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45-08:00"

    def test_timezone_aware_with_microseconds(self):
        """Test timezone-aware datetime with microseconds."""
        tz = timezone(timedelta(hours=2))
        dt = datetime(2024, 1, 25, 14, 30, 45, 999999, tzinfo=tz)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45.999999+02:00"

    # Tests for date objects
    def test_date_object(self):
        """Test formatting a date object."""
        d = date(2024, 1, 25)
        result = format_date_iso(d)
        assert result == "2024-01-25T00:00:00"

    def test_date_object_jan_1(self):
        """Test formatting January 1st."""
        d = date(2024, 1, 1)
        result = format_date_iso(d)
        assert result == "2024-01-01T00:00:00"

    def test_date_object_dec_31(self):
        """Test formatting December 31st."""
        d = date(2023, 12, 31)
        result = format_date_iso(d)
        assert result == "2023-12-31T00:00:00"

    # Tests for ISO string inputs (naive)
    def test_iso_string_datetime_naive(self):
        """Test parsing ISO format datetime string (naive)."""
        iso_str = "2024-01-25T14:30:45"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45"

    def test_iso_string_date_only(self):
        """Test parsing ISO format date-only string."""
        iso_str = "2024-01-25"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T00:00:00"

    def test_iso_string_with_microseconds(self):
        """Test parsing ISO string with microseconds."""
        iso_str = "2024-01-25T14:30:45.123456"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45.123456"

    # Tests for ISO string inputs (timezone-aware)
    def test_iso_string_utc(self):
        """Test parsing ISO string with UTC timezone."""
        iso_str = "2024-01-25T14:30:45+00:00"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45+00:00"

    def test_iso_string_positive_offset(self):
        """Test parsing ISO string with positive offset."""
        iso_str = "2024-01-25T14:30:45+05:30"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45+05:30"

    def test_iso_string_negative_offset(self):
        """Test parsing ISO string with negative offset."""
        iso_str = "2024-01-25T14:30:45-08:00"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45-08:00"

    def test_iso_string_z_timezone(self):
        """Test parsing ISO string with Z (UTC) designation."""
        iso_str = "2024-01-25T14:30:45Z"
        result = format_date_iso(iso_str)
        assert result == "2024-01-25T14:30:45+00:00"

    # Error handling tests
    def test_invalid_string_format(self):
        """Test that invalid string format raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso("invalid-date")
        assert "Invalid ISO format string" in str(exc_info.value)

    def test_invalid_string_format_malformed(self):
        """Test malformed date string."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso("2024-13-40")
        assert "Invalid ISO format string" in str(exc_info.value)

    def test_invalid_input_type_int(self):
        """Test that integer input raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso(20240125)
        assert "Unsupported date input type" in str(exc_info.value)

    def test_invalid_input_type_list(self):
        """Test that list input raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso([2024, 1, 25])
        assert "Unsupported date input type" in str(exc_info.value)

    def test_invalid_input_type_dict(self):
        """Test that dict input raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso({"year": 2024, "month": 1, "day": 25})
        assert "Unsupported date input type" in str(exc_info.value)

    def test_invalid_input_type_none(self):
        """Test that None input raises ValueError."""
        with pytest.raises(ValueError) as exc_info:
            format_date_iso(None)
        assert "Unsupported date input type" in str(exc_info.value)

    # Edge cases
    def test_leap_year_february_29(self):
        """Test formatting leap year date."""
        d = date(2024, 2, 29)
        result = format_date_iso(d)
        assert result == "2024-02-29T00:00:00"

    def test_year_boundary_jan_1_2025(self):
        """Test year boundary."""
        dt = datetime(2025, 1, 1, 0, 0, 0)
        result = format_date_iso(dt)
        assert result == "2025-01-01T00:00:00"

    def test_millisecond_rounding(self):
        """Test handling of millisecond precision."""
        dt = datetime(2024, 1, 25, 14, 30, 45, 1000)
        result = format_date_iso(dt)
        assert result == "2024-01-25T14:30:45.001000"

    def test_idempotence_string_to_string(self):
        """Test that parsing and re-formatting a string is idempotent."""
        original = "2024-01-25T14:30:45"
        once = format_date_iso(original)
        twice = format_date_iso(once)
        assert once == twice == original

    def test_idempotence_datetime_to_string_to_string(self):
        """Test idempotence with datetime input."""
        dt = datetime(2024, 1, 25, 14, 30, 45)
        once = format_date_iso(dt)
        twice = format_date_iso(once)
        assert once == twice


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
