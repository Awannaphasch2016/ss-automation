"""
Meta Graph API Data Parser for Google Sheets Automation

Handles Meta (Facebook) Ads API response format and transforms it
into a structure suitable for Google Sheets daily metrics tracking.

Type System Integration (CLAUDE.md Principle #4):
- Meta API returns ALL numeric fields as strings
- Must convert: impressions, clicks, spend, ctr, cpc → appropriate numeric types
- Must extract and convert action values from nested array

Defensive Programming (CLAUDE.md Principle #1):
- Validate required fields exist
- Handle missing action types gracefully
- Fail fast on malformed data
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, date
from decimal import Decimal
import json


class MetaAdsDataParser:
    """Parse Meta Graph API ad insights response."""

    # Action type mappings for conversion funnel
    ACTION_TYPE_MAP = {
        'offsite_conversion.fb_pixel_view_content': 'view_content',
        'offsite_conversion.fb_pixel_add_to_cart': 'add_to_cart',
        'offsite_conversion.fb_pixel_initiate_checkout': 'initiate_checkout',
        'offsite_conversion.fb_pixel_purchase': 'purchase',
        'offsite_conversion.fb_pixel_lead': 'lead',
        'offsite_conversion.fb_pixel_custom': 'custom_conversion',
        'link_click': 'link_click',
        'landing_page_view': 'landing_page_view',
        'video_view': 'video_view',
    }

    def __init__(self, api_response: List[Dict[str, Any]]):
        """
        Initialize parser with Meta API response.

        Args:
            api_response: Raw response from Meta Graph API
                Expected format: [{"data": [...], "paging": {...}}]

        Raises:
            ValueError: If response format is invalid
        """
        # Defensive: Validate response structure
        if not api_response or not isinstance(api_response, list):
            raise ValueError("Meta API response must be a non-empty list")

        if len(api_response) == 0:
            raise ValueError("Meta API response is empty")

        first_page = api_response[0]
        if 'data' not in first_page:
            raise ValueError("Meta API response missing 'data' field")

        self.api_response = api_response
        self.raw_ads = first_page['data']

    def parse_all_ads(self) -> List[Dict[str, Any]]:
        """
        Parse all ads into structured format for Google Sheets.

        Returns:
            List of parsed ad dictionaries with converted types
        """
        parsed_ads = []

        for ad_data in self.raw_ads:
            try:
                parsed = self._parse_single_ad(ad_data)
                parsed_ads.append(parsed)
            except Exception as e:
                # Log error but continue processing other ads
                print(f"⚠️  Failed to parse ad '{ad_data.get('ad_name', 'UNKNOWN')}': {e}")
                continue

        if not parsed_ads:
            raise ValueError("❌ No ads successfully parsed from Meta API response")

        return parsed_ads

    def _parse_single_ad(self, ad_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse a single ad's data.

        Type conversions applied:
        - impressions: str → int
        - clicks: str → int
        - spend: str → Decimal (for currency precision)
        - ctr: str → float
        - cpc: str → Decimal
        - action values: str → int

        Args:
            ad_data: Single ad object from Meta API

        Returns:
            Parsed ad dictionary with correct types
        """
        # Defensive: Validate required fields
        required_fields = ['campaign_name', 'ad_name', 'impressions', 'clicks', 'spend']
        missing_fields = [f for f in required_fields if f not in ad_data]
        if missing_fields:
            raise ValueError(f"Missing required fields: {missing_fields}")

        # Extract basic metrics with type conversion
        parsed = {
            'campaign_name': ad_data['campaign_name'],
            'ad_name': ad_data['ad_name'],
            'date_start': self._parse_date(ad_data['date_start']),
            'date_stop': self._parse_date(ad_data['date_stop']),

            # Type conversion: string → numeric
            'impressions': int(ad_data['impressions']),
            'clicks': int(ad_data['clicks']),
            'spend': Decimal(ad_data['spend']),
            'ctr': float(ad_data['ctr']),
            'cpc': Decimal(ad_data['cpc']),
        }

        # Extract conversion actions
        actions = self._extract_actions(ad_data.get('actions', []))
        parsed['actions'] = actions

        # Calculate derived metrics
        parsed['conversions'] = self._calculate_total_conversions(actions)
        parsed['conversion_rate'] = self._calculate_conversion_rate(
            parsed['clicks'],
            parsed['conversions']
        )

        return parsed

    def _parse_date(self, date_str: str) -> date:
        """
        Parse Meta API date string to Python date.

        Args:
            date_str: Date in format "2025-09-01"

        Returns:
            Python date object
        """
        return datetime.strptime(date_str, '%Y-%m-%d').date()

    def _extract_actions(self, actions_array: List[Dict[str, Any]]) -> Dict[str, int]:
        """
        Extract and categorize actions from Meta API actions array.

        Meta API returns actions as:
        [{"action_type": "link_click", "value": "4"}, ...]

        We transform to:
        {"link_click": 4, "video_view": 53, ...}

        Args:
            actions_array: List of action dictionaries from Meta API

        Returns:
            Dictionary mapping action types to integer values
        """
        extracted = {}

        for action in actions_array:
            action_type = action.get('action_type')
            value = action.get('value')

            if not action_type or not value:
                continue  # Skip malformed actions

            # Map to friendly name if available
            friendly_name = self.ACTION_TYPE_MAP.get(action_type, action_type)

            # Type conversion: string → int
            try:
                extracted[friendly_name] = int(value)
            except (ValueError, TypeError):
                print(f"⚠️  Invalid action value for {action_type}: {value}")
                continue

        return extracted

    def _calculate_total_conversions(self, actions: Dict[str, int]) -> int:
        """
        Calculate total conversions from actions.

        Conversion actions (in priority order):
        1. purchase (highest value)
        2. initiate_checkout
        3. add_to_cart
        4. lead
        5. custom_conversion

        Args:
            actions: Extracted actions dictionary

        Returns:
            Total conversion count
        """
        conversion_types = [
            'purchase',
            'initiate_checkout',
            'add_to_cart',
            'lead',
            'custom_conversion'
        ]

        total = sum(actions.get(conv_type, 0) for conv_type in conversion_types)
        return total

    def _calculate_conversion_rate(self, clicks: int, conversions: int) -> float:
        """
        Calculate conversion rate (conversions / clicks).

        Defensive: Handle division by zero

        Args:
            clicks: Number of clicks
            conversions: Number of conversions

        Returns:
            Conversion rate as decimal (e.g., 0.05 = 5%)
        """
        if clicks == 0:
            return 0.0

        return conversions / clicks

    def to_sheets_rows(self) -> List[List[Any]]:
        """
        Convert parsed ads to Google Sheets row format.

        Returns:
            List of rows, where each row is a list of cell values
            Format: [date, campaign, ad, impressions, clicks, spend, ...]
        """
        parsed_ads = self.parse_all_ads()
        rows = []

        for ad in parsed_ads:
            row = [
                ad['date_start'].strftime('%Y-%m-%d'),
                ad['campaign_name'],
                ad['ad_name'],
                ad['impressions'],
                ad['clicks'],
                float(ad['spend']),  # Convert Decimal to float for Sheets
                ad['ctr'],
                float(ad['cpc']),
                ad['conversions'],
                ad['conversion_rate'],
                # Action breakdown
                ad['actions'].get('link_click', 0),
                ad['actions'].get('landing_page_view', 0),
                ad['actions'].get('video_view', 0),
                ad['actions'].get('view_content', 0),
                ad['actions'].get('add_to_cart', 0),
                ad['actions'].get('initiate_checkout', 0),
                ad['actions'].get('purchase', 0),
            ]
            rows.append(row)

        return rows

    @staticmethod
    def get_sheet_headers() -> List[str]:
        """
        Get Google Sheets header row.

        Returns:
            List of column headers matching to_sheets_rows() format
        """
        return [
            'Date',
            'Campaign',
            'Ad Name',
            'Impressions',
            'Clicks',
            'Spend',
            'CTR (%)',
            'CPC',
            'Total Conversions',
            'Conversion Rate (%)',
            'Link Clicks',
            'Landing Page Views',
            'Video Views',
            'View Content',
            'Add to Cart',
            'Initiate Checkout',
            'Purchases',
        ]


# Example usage
if __name__ == "__main__":
    # Load mock data
    with open('mock_meta_api_data.json', 'r') as f:
        mock_response = json.load(f)

    # Parse data
    parser = MetaAdsDataParser(mock_response)

    print("=" * 80)
    print("📊 PARSED META ADS DATA")
    print("=" * 80)

    # Show parsed ads
    parsed_ads = parser.parse_all_ads()
    for i, ad in enumerate(parsed_ads, 1):
        print(f"\n✅ Ad #{i}: {ad['ad_name']}")
        print(f"   Campaign: {ad['campaign_name']}")
        print(f"   Date Range: {ad['date_start']} to {ad['date_stop']}")
        print(f"   Impressions: {ad['impressions']:,}")
        print(f"   Clicks: {ad['clicks']:,}")
        print(f"   Spend: ${ad['spend']:.2f}")
        print(f"   CTR: {ad['ctr']:.2f}%")
        print(f"   CPC: ${ad['cpc']:.2f}")
        print(f"   Total Conversions: {ad['conversions']}")
        print(f"   Conversion Rate: {ad['conversion_rate']:.2%}")
        print(f"   Actions: {ad['actions']}")

    print("\n" + "=" * 80)
    print("📋 GOOGLE SHEETS FORMAT")
    print("=" * 80)

    # Show Sheets format
    headers = MetaAdsDataParser.get_sheet_headers()
    print("\nHeaders:")
    print(headers)

    print("\nRows:")
    rows = parser.to_sheets_rows()
    for row in rows:
        print(row)

    print("\n" + "=" * 80)
    print(f"✅ Successfully parsed {len(parsed_ads)} ads")
    print("=" * 80)
