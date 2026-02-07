#!/usr/bin/env python3
"""
Google OAuth Setup Script

Authenticates with your Google account and saves the token to Doppler.
Run this once to set up OAuth credentials.

Usage:
    python scripts/google_oauth_setup.py

The script will:
1. Open a browser for you to login to Google
2. Save the OAuth token to Doppler as GOOGLE_OAUTH_TOKEN
"""

import json
import subprocess
import sys
from pathlib import Path

# Check dependencies
try:
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    print("Installing google-auth-oauthlib...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "google-auth-oauthlib"])
    from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes needed for Drive, Sheets, and Google Ads
SCOPES = [
    "https://www.googleapis.com/auth/drive",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/adwords",
]

# Path to OAuth credentials file
CREDENTIALS_PATH = Path(__file__).parent.parent / "oauth_credentials.json"


def main():
    print("=" * 60)
    print("Google OAuth Setup for ss-automation")
    print("=" * 60)

    # Check credentials file exists
    if not CREDENTIALS_PATH.exists():
        print(f"\n❌ Error: {CREDENTIALS_PATH} not found")
        print("Download OAuth credentials from Google Cloud Console first.")
        sys.exit(1)

    print(f"\n✓ Found credentials: {CREDENTIALS_PATH}")
    print("\nOpening browser for Google login...")
    print("(If browser doesn't open, check the terminal for a URL)\n")

    # Run OAuth flow
    flow = InstalledAppFlow.from_client_secrets_file(
        str(CREDENTIALS_PATH),
        scopes=SCOPES,
    )

    # This opens browser and waits for auth
    creds = flow.run_local_server(
        port=8085,
        prompt="consent",  # Always show consent screen
        access_type="offline",  # Get refresh token
    )

    print("\n✓ Authentication successful!")
    print(f"  Account: {creds.client_id}")

    # Build token JSON to save to Doppler
    token_data = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes),
        "expiry": creds.expiry.isoformat() if creds.expiry else None,
    }

    token_json = json.dumps(token_data)

    print("\nSaving token to Doppler...")

    # Save to Doppler
    result = subprocess.run(
        ["doppler", "secrets", "set", "GOOGLE_OAUTH_TOKEN", "--project", "ss-automation"],
        input=token_json,
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"\n❌ Failed to save to Doppler: {result.stderr}")
        sys.exit(1)

    print("\n✓ Token saved to Doppler as GOOGLE_OAUTH_TOKEN")
    print("\n" + "=" * 60)
    print("Setup complete! Drive/Sheets will now use your account.")
    print("=" * 60)


if __name__ == "__main__":
    main()
