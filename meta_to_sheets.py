"""
Meta Ads to Google Sheets Automation

Demonstrates the gspread + Python approach documented in:
.claude/journals/architecture/2026-01-09-chose-gspread-python-over-apps-script-for-sheets-automation.md

This implementation:
1. Fetches Meta Graph API data (mocked for now)
2. Parses and validates data structure
3. Writes to Google Sheets with formatting
4. Handles errors defensively

Dependencies:
    pip install gspread gspread-formatting google-auth python-dotenv

Configuration:
    Copy .env.example to .env and fill in values:
    cp .env.example .env
"""

import json
import os
import sys
from typing import List, Dict, Any
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials
from gspread_formatting import (
    format_cell_range,
    CellFormat,
    NumberFormat,
    Color,
    TextFormat
)

from meta_ads_parser import MetaAdsDataParser

# Import configuration (validates at startup)
try:
    from src.config import (
        SHEET_NAME,
        USE_MOCK_DATA,
        MOCK_DATA_PATH,
        DEBUG,
        print_config_summary,
    )
except ValueError as e:
    print(f"\n❌ Configuration error: {e}")
    print("\n💡 Quick fix:")
    print("   cp .env.example .env")
    print("   # Then edit .env with your values")
    sys.exit(1)

# Legacy: service account credentials path (this script uses gspread, not OAuth)
GOOGLE_CREDENTIALS_PATH = Path(os.environ.get('GOOGLE_CREDENTIALS_PATH', 'credentials.json'))


class MetaAdsSheetWriter:
    """
    Write Meta Ads data to Google Sheets.

    Defensive Programming (CLAUDE.md Principle #1):
    - Validates credentials file exists before auth
    - Validates sheet exists before writing
    - Fails fast on missing data

    Type System Integration (CLAUDE.md Principle #4):
    - Converts Decimal → float for Sheets API
    - Formats currency and percentage cells
    - Validates numeric types before writing
    """

    def __init__(self, credentials_path: str, sheet_name: str):
        """
        Initialize Google Sheets writer.

        Args:
            credentials_path: Path to service account credentials.json
            sheet_name: Name of Google Sheet to write to

        Raises:
            FileNotFoundError: If credentials file doesn't exist
            ValueError: If credentials or sheet name invalid
        """
        # Defensive: Validate credentials file exists
        creds_file = Path(credentials_path)
        if not creds_file.exists():
            raise FileNotFoundError(
                f"❌ Credentials file not found: {credentials_path}\n"
                f"   See: .claude/validations/2026-01-09-google-apps-script-required-for-automation.md"
                f"   Section: 'Implementation Path (Python, Not Apps Script)'"
            )

        self.credentials_path = credentials_path
        self.sheet_name = sheet_name

        # Will be initialized in setup()
        self.client = None
        self.spreadsheet = None
        self.worksheet = None

    def setup(self):
        """
        Authenticate and connect to Google Sheets.
        """
        print("📋 Setting up Google Sheets connection...")

        SCOPES = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]

        creds = Credentials.from_service_account_file(
            self.credentials_path,
            scopes=SCOPES
        )

        self.client = gspread.authorize(creds)

        # Defensive: Validate sheet exists
        # Try by name first, then fuzzy match (handles trailing spaces)
        try:
            self.spreadsheet = self.client.open(self.sheet_name)
        except gspread.exceptions.SpreadsheetNotFound:
            # Fuzzy match: find sheet where name starts with our target
            spreadsheets = self.client.list_spreadsheet_files()
            match = None
            for s in spreadsheets:
                if s['name'].strip() == self.sheet_name.strip():
                    match = s
                    break
            if match:
                self.spreadsheet = self.client.open_by_key(match['id'])
            else:
                available = [s['name'] for s in spreadsheets]
                raise ValueError(
                    f"❌ Sheet not found: {self.sheet_name}\n"
                    f"   Available sheets: {available}\n"
                    f"   Make sure sheet is shared with service account email"
                )
        self.worksheet = self.spreadsheet.sheet1
        print(f"✅ Connected to sheet: {self.spreadsheet.title}")

    def write_headers(self):
        """
        Write column headers to sheet.

        Applies formatting:
        - Bold text
        - Gray background
        - Center alignment
        """
        headers = MetaAdsDataParser.get_sheet_headers()

        print(f"📝 Writing headers: {len(headers)} columns")

        self.worksheet.update(values=[headers], range_name='A1')

        # Format headers (bold, gray background)
        header_format = CellFormat(
            backgroundColor=Color(0.9, 0.9, 0.9),
            textFormat=TextFormat(bold=True),
            horizontalAlignment='CENTER'
        )

        format_cell_range(
            self.worksheet,
            f'A1:{chr(64 + len(headers))}1',
            header_format
        )

        print(f"✅ Headers written")

    def write_ads_data(self, rows: List[List[Any]]):
        """
        Write ad metrics rows to sheet.

        Args:
            rows: List of rows from MetaAdsDataParser.to_sheets_rows()

        Raises:
            ValueError: If rows is empty
        """
        # Defensive: Validate data exists
        if not rows:
            raise ValueError("❌ No data to write (empty rows)")

        print(f"📊 Writing {len(rows)} rows of ad data...")

        # Write data starting from row 2 (after headers)
        self.worksheet.update(values=rows, range_name='A2')

        print(f"✅ Wrote {len(rows)} rows")

    def format_currency_columns(self):
        """
        Format currency columns (Spend, CPC).

        Columns:
        - F: Spend ($ format, 2 decimals)
        - H: CPC ($ format, 2 decimals)
        """
        print("💲 Formatting currency columns...")

        currency_format = CellFormat(
            numberFormat=NumberFormat(
                type='CURRENCY',
                pattern='$#,##0.00'
            )
        )

        # Format Spend column (F)
        format_cell_range(self.worksheet, 'F:F', currency_format)

        # Format CPC column (H)
        format_cell_range(self.worksheet, 'H:H', currency_format)

        print("✅ Currency formatting applied")

    def format_percentage_columns(self):
        """
        Format percentage columns (CTR, Conversion Rate).

        Columns:
        - G: CTR (% format, 2 decimals)
        - J: Conversion Rate (% format, 2 decimals)
        """
        print("📈 Formatting percentage columns...")

        percentage_format = CellFormat(
            numberFormat=NumberFormat(
                type='NUMBER',
                pattern='0.00"%"'
            )
        )

        # Format CTR column (G)
        format_cell_range(self.worksheet, 'G:G', percentage_format)

        # Format Conversion Rate column (J)
        format_cell_range(self.worksheet, 'J:J', percentage_format)

        print("✅ Percentage formatting applied")

    def add_summary_row(self, start_row: int, end_row: int):
        """
        Add summary row with totals.

        Args:
            start_row: First data row (usually 2)
            end_row: Last data row

        Summary includes:
        - Total impressions (sum)
        - Total clicks (sum)
        - Total spend (sum)
        - Average CTR (weighted average)
        - Average CPC (weighted average)
        - Total conversions (sum)
        """
        print(f"📋 Adding summary row (rows {start_row}-{end_row})...")

        summary_row = end_row + 2  # Leave one blank row

        formulas = [
            'TOTAL',  # Label
            '',  # Campaign (skip)
            '',  # Ad Name (skip)
            f'=SUM(D{start_row}:D{end_row})',  # Total Impressions
            f'=SUM(E{start_row}:E{end_row})',  # Total Clicks
            f'=SUM(F{start_row}:F{end_row})',  # Total Spend
            f'=AVERAGE(G{start_row}:G{end_row})',  # Avg CTR
            f'=AVERAGE(H{start_row}:H{end_row})',  # Avg CPC
            f'=SUM(I{start_row}:I{end_row})',  # Total Conversions
            f'=AVERAGE(J{start_row}:J{end_row})',  # Avg Conversion Rate
        ]

        self.worksheet.update(
            values=[formulas],
            range_name=f'A{summary_row}',
            value_input_option='USER_ENTERED'  # Interpret formulas, not raw text
        )

        # Format summary row (bold)
        summary_format = CellFormat(
            textFormat=TextFormat(bold=True),
            backgroundColor=Color(0.95, 0.95, 0.95)
        )
        format_cell_range(
            self.worksheet,
            f'A{summary_row}:J{summary_row}',
            summary_format
        )

        print(f"✅ Summary row added at row {summary_row}")

    def run_full_update(self, rows: List[List[Any]]):
        """
        Run complete update workflow.

        Steps:
        1. Setup connection
        2. Write headers
        3. Write data
        4. Format currency columns
        5. Format percentage columns
        6. Add summary row

        Args:
            rows: Parsed ad data rows
        """
        print("\n" + "=" * 80)
        print("🚀 STARTING GOOGLE SHEETS UPDATE")
        print("=" * 80 + "\n")

        try:
            # Step 1: Connect
            self.setup()

            # Step 2: Write headers
            self.write_headers()

            # Step 3: Write data
            self.write_ads_data(rows)

            # Step 4: Format currency
            self.format_currency_columns()

            # Step 5: Format percentages
            self.format_percentage_columns()

            # Step 6: Add summary
            start_row = 2
            end_row = start_row + len(rows) - 1
            self.add_summary_row(start_row, end_row)

            print("\n" + "=" * 80)
            print("✅ GOOGLE SHEETS UPDATE COMPLETE")
            print("=" * 80)

        except Exception as e:
            print("\n" + "=" * 80)
            print(f"❌ GOOGLE SHEETS UPDATE FAILED: {e}")
            print("=" * 80)
            raise


def main():
    """
    Main automation workflow.

    Demonstrates:
    1. Load Meta API response (from config - mock or live)
    2. Parse with type conversion
    3. Write to Google Sheets with formatting

    Configuration loaded from .env file via src/config.py
    """
    print("\n" + "=" * 80)
    print("META ADS → GOOGLE SHEETS AUTOMATION")
    print("=" * 80 + "\n")

    # Show config in debug mode
    if DEBUG:
        print_config_summary()
        print()

    # Step 1: Load Meta API data
    print("📥 Loading Meta API data...")
    if USE_MOCK_DATA:
        print(f"   Using mock data: {MOCK_DATA_PATH}")
        with open(MOCK_DATA_PATH, 'r') as f:
            meta_response = json.load(f)
    else:
        # TODO: Implement live Meta API call
        print("   ⚠️  Live Meta API not yet implemented - using mock data")
        with open(MOCK_DATA_PATH, 'r') as f:
            meta_response = json.load(f)

    print(f"✅ Loaded {len(meta_response[0]['data'])} ads from Meta API\n")

    # Step 2: Parse data
    print("🔄 Parsing Meta API response...")
    parser = MetaAdsDataParser(meta_response)
    rows = parser.to_sheets_rows()
    print(f"✅ Parsed {len(rows)} rows ready for Sheets\n")

    # Step 3: Show preview
    print("👀 PREVIEW (first row):")
    headers = MetaAdsDataParser.get_sheet_headers()
    print("\nHeaders:")
    print(headers)
    print("\nFirst row:")
    print(rows[0])
    print()

    # Step 4: Write to Google Sheets
    # Using configuration from .env
    print(f"📝 Target sheet: {SHEET_NAME}")
    print(f"📝 Credentials: {GOOGLE_CREDENTIALS_PATH}")
    print()

    try:
        writer = MetaAdsSheetWriter(
            credentials_path=str(GOOGLE_CREDENTIALS_PATH),
            sheet_name=SHEET_NAME
        )
        writer.run_full_update(rows)
    except FileNotFoundError as e:
        print(f"\n⚠️  {e}")
        print("\n📚 SETUP INSTRUCTIONS:")
        print("   1. Run: python setup_wizard.py")
        print("   2. Or follow: docs/GOOGLE_SETUP.md")
        print("\n   Configuration:")
        print(f"   - Credentials path: {GOOGLE_CREDENTIALS_PATH}")
        print(f"   - Sheet name: {SHEET_NAME}")
        print("\n   Edit .env to change these values.")


if __name__ == "__main__":
    main()
