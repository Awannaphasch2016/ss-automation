"""
ISO 8601 Date Formatting Utility

Provides a robust function for converting various date/time inputs to ISO 8601 format.
Handles datetime objects, date objects, ISO strings, and timezone-aware/naive datetimes.
"""

from datetime import datetime, date
from typing import Union


def format_date_iso(date_input: Union[datetime, date, str]) -> str:
    """
    Format a date or datetime as ISO 8601 string.

    Converts various date/time input formats to a standardized ISO 8601 format
    (YYYY-MM-DDTHH:MM:SS). Handles timezone-aware and naive datetimes gracefully.

    Args:
        date_input: A datetime object, date object, or ISO format string.

    Returns:
        ISO 8601 formatted string (YYYY-MM-DDTHH:MM:SS).
        If timezone-aware, includes offset (e.g., YYYY-MM-DDTHH:MM:SS+HH:MM).
        If naive, returns without timezone info.

    Raises:
        ValueError: If the input cannot be parsed or is of an unsupported type.

    Examples:
        >>> from datetime import datetime, date
        >>> dt = datetime(2024, 1, 25, 14, 30, 45)
        >>> format_date_iso(dt)
        '2024-01-25T14:30:45'

        >>> d = date(2024, 1, 25)
        >>> format_date_iso(d)
        '2024-01-25T00:00:00'

        >>> iso_str = "2024-01-25T14:30:45"
        >>> format_date_iso(iso_str)
        '2024-01-25T14:30:45'

        >>> iso_str_tz = "2024-01-25T14:30:45+00:00"
        >>> format_date_iso(iso_str_tz)
        '2024-01-25T14:30:45+00:00'
    """
    # Handle datetime objects
    if isinstance(date_input, datetime):
        return date_input.isoformat()

    # Handle date objects (convert to datetime at midnight)
    if isinstance(date_input, date):
        dt = datetime.combine(date_input, datetime.min.time())
        return dt.isoformat()

    # Handle ISO format strings
    if isinstance(date_input, str):
        # Validate and parse ISO string
        try:
            # Try to parse the ISO string
            parsed_dt = datetime.fromisoformat(date_input)
            return parsed_dt.isoformat()
        except ValueError as e:
            raise ValueError(
                f"Invalid ISO format string: '{date_input}'. "
                f"Expected format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS[+HH:MM]. "
                f"Error: {str(e)}"
            ) from e

    # Invalid input type
    raise ValueError(
        f"Unsupported date input type: {type(date_input).__name__}. "
        f"Expected datetime, date, or ISO format string."
    )


if __name__ == "__main__":
    # Demonstration of the function with various inputs
    from datetime import timedelta, timezone

    print("ISO Date Formatter Examples")
    print("=" * 50)

    # Example 1: datetime object (naive)
    dt_naive = datetime(2024, 1, 25, 14, 30, 45)
    print(f"Naive datetime: {format_date_iso(dt_naive)}")

    # Example 2: datetime object (timezone-aware)
    tz = timezone(timedelta(hours=5, minutes=30))
    dt_aware = datetime(2024, 1, 25, 14, 30, 45, tzinfo=tz)
    print(f"Timezone-aware datetime: {format_date_iso(dt_aware)}")

    # Example 3: date object
    d = date(2024, 1, 25)
    print(f"Date object: {format_date_iso(d)}")

    # Example 4: ISO string (naive)
    iso_str = "2024-01-25T14:30:45"
    print(f"ISO string (naive): {format_date_iso(iso_str)}")

    # Example 5: ISO string (with timezone)
    iso_str_tz = "2024-01-25T14:30:45+05:30"
    print(f"ISO string (with timezone): {format_date_iso(iso_str_tz)}")

    # Example 6: ISO date only
    iso_date = "2024-01-25"
    print(f"ISO date only: {format_date_iso(iso_date)}")

    print("\n" + "=" * 50)
    print("Error handling example:")
    try:
        format_date_iso("invalid-date")
    except ValueError as e:
        print(f"Caught error: {e}")
