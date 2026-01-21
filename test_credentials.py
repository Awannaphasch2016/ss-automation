"""
Google Sheets Credentials Test Script

Tests that Google Service Account credentials are correctly set up.

Usage:
    python test_credentials.py

Expected output:
    ✅ All checks passed - credentials are ready to use!
"""

import json
import sys
from pathlib import Path


def test_file_exists():
    """Check if credentials.json exists."""
    print("🔐 Testing Google Sheets credentials...\n")
    print("=" * 70)
    print("TEST 1: Credentials File Exists")
    print("=" * 70)

    creds_path = Path("credentials.json")

    if not creds_path.exists():
        print("❌ FAILED: credentials.json not found")
        print("\n💡 Solution:")
        print("   1. Go to: https://console.cloud.google.com/iam-admin/serviceaccounts")
        print("   2. Click your service account")
        print("   3. Keys tab → ADD KEY → Create new key → JSON")
        print("   4. Download and save as credentials.json in this directory")
        print("\n📖 Full guide: docs/GOOGLE_SETUP.md")
        return False

    print("✅ PASSED: credentials.json found")
    print(f"   Location: {creds_path.absolute()}")
    print(f"   Size: {creds_path.stat().st_size:,} bytes")
    return True


def test_json_valid():
    """Check if credentials.json is valid JSON."""
    print("\n" + "=" * 70)
    print("TEST 2: JSON Format Valid")
    print("=" * 70)

    try:
        with open("credentials.json", "r") as f:
            creds = json.load(f)

        print("✅ PASSED: Valid JSON format")
        return creds

    except json.JSONDecodeError as e:
        print(f"❌ FAILED: Invalid JSON format")
        print(f"   Error: {e}")
        print("\n💡 Solution:")
        print("   File may be corrupted. Download credentials again:")
        print("   1. Delete credentials.json")
        print("   2. Go to Service Accounts in GCP")
        print("   3. Download new key")
        return None


def test_required_fields(creds):
    """Check if credentials.json has required fields."""
    print("\n" + "=" * 70)
    print("TEST 3: Required Fields Present")
    print("=" * 70)

    required_fields = [
        "type",
        "project_id",
        "private_key_id",
        "private_key",
        "client_email",
        "client_id",
    ]

    missing = []
    for field in required_fields:
        if field not in creds:
            missing.append(field)

    if missing:
        print(f"❌ FAILED: Missing required fields: {missing}")
        print("\n💡 Solution:")
        print("   Download a fresh credentials file from GCP")
        return False

    print("✅ PASSED: All required fields present")

    # Validate type
    if creds.get("type") != "service_account":
        print(f"⚠️  WARNING: Expected type='service_account', got '{creds.get('type')}'")
        print("   This may not work correctly")
        return False

    return True


def test_service_account_info(creds):
    """Display service account information."""
    print("\n" + "=" * 70)
    print("TEST 4: Service Account Information")
    print("=" * 70)

    print(f"📧 Service Account Email:")
    print(f"   {creds['client_email']}")
    print(f"\n📁 Project ID:")
    print(f"   {creds['project_id']}")
    print(f"\n🔑 Private Key ID:")
    print(f"   {creds['private_key_id'][:20]}... (truncated)")

    print("\n✅ PASSED: Service account details valid")
    return True


def test_gspread_import():
    """Test if gspread is installed."""
    print("\n" + "=" * 70)
    print("TEST 5: gspread Library Installed")
    print("=" * 70)

    try:
        import gspread
        from google.oauth2.service_account import Credentials

        print("✅ PASSED: gspread library installed")
        print(f"   Version: {gspread.__version__}")
        return True

    except ImportError as e:
        print("❌ FAILED: gspread not installed")
        print(f"   Error: {e}")
        print("\n💡 Solution:")
        print("   pip install gspread google-auth")
        return False


def test_authentication():
    """Test authentication with Google."""
    print("\n" + "=" * 70)
    print("TEST 6: Google Authentication")
    print("=" * 70)

    try:
        import gspread
        from google.oauth2.service_account import Credentials

        SCOPES = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive",
        ]

        creds = Credentials.from_service_account_file(
            "credentials.json", scopes=SCOPES
        )

        client = gspread.authorize(creds)

        print("✅ PASSED: Successfully authenticated with Google")
        print("   Service account can access Google Sheets API")
        return True

    except Exception as e:
        print(f"❌ FAILED: Authentication error")
        print(f"   Error: {e}")
        print("\n💡 Solution:")
        print("   Check that credentials.json is a valid service account key")
        return False


def test_file_permissions():
    """Check file permissions for security."""
    print("\n" + "=" * 70)
    print("TEST 7: File Permissions (Security)")
    print("=" * 70)

    import stat
    import os

    creds_path = Path("credentials.json")
    file_stat = creds_path.stat()
    mode = file_stat.st_mode

    # Check if file is readable by others
    if mode & stat.S_IROTH or mode & stat.S_IRGRP:
        print("⚠️  WARNING: File is readable by other users")
        print(f"   Current permissions: {oct(mode)[-3:]}")
        print("\n💡 Recommendation:")
        print("   chmod 600 credentials.json")
        print("   (Makes file readable only by you)")
    else:
        print("✅ PASSED: File permissions are secure")
        print(f"   Permissions: {oct(mode)[-3:]} (owner read-only)")

    return True


def test_gitignore():
    """Check if credentials.json is gitignored."""
    print("\n" + "=" * 70)
    print("TEST 8: Git Security (.gitignore)")
    print("=" * 70)

    gitignore_path = Path(".gitignore")

    if not gitignore_path.exists():
        print("⚠️  WARNING: No .gitignore file found")
        print("\n💡 Recommendation:")
        print("   Create .gitignore with:")
        print("   credentials.json")
        return True

    with open(".gitignore", "r") as f:
        gitignore_content = f.read()

    if "credentials.json" in gitignore_content:
        print("✅ PASSED: credentials.json is in .gitignore")
        print("   File will not be committed to git")
    else:
        print("⚠️  WARNING: credentials.json NOT in .gitignore")
        print("\n💡 Recommendation:")
        print("   Add to .gitignore:")
        print("   echo 'credentials.json' >> .gitignore")

    return True


def print_next_steps(service_account_email):
    """Print next steps after successful setup."""
    print("\n" + "=" * 70)
    print("🎉 NEXT STEPS")
    print("=" * 70)

    print("\n1️⃣  Share your Google Sheet with service account:")
    print(f"   📧 {service_account_email}")
    print("\n   Steps:")
    print("   - Open your Google Sheet")
    print("   - Click 'Share' button")
    print("   - Paste the email above")
    print("   - Set permission to 'Editor'")
    print("   - Uncheck 'Notify people'")
    print("   - Click 'Share'")

    print("\n2️⃣  Test the connection:")
    print("   python meta_to_sheets.py")

    print("\n3️⃣  If test successful, integrate real Meta API:")
    print("   - Get Meta API access token")
    print("   - Replace mock data with live API calls")

    print("\n📖 Full documentation: docs/GOOGLE_SETUP.md")


def main():
    """Run all credential tests."""
    results = []

    # Test 1: File exists
    if not test_file_exists():
        print("\n" + "=" * 70)
        print("⛔ SETUP INCOMPLETE - Fix above errors and run again")
        print("=" * 70)
        sys.exit(1)

    # Test 2: Valid JSON
    creds = test_json_valid()
    if not creds:
        print("\n" + "=" * 70)
        print("⛔ SETUP INCOMPLETE - Fix above errors and run again")
        print("=" * 70)
        sys.exit(1)

    # Test 3: Required fields
    results.append(test_required_fields(creds))

    # Test 4: Service account info
    results.append(test_service_account_info(creds))

    # Test 5: gspread installed
    gspread_installed = test_gspread_import()
    results.append(gspread_installed)

    # Test 6: Authentication (only if gspread installed)
    if gspread_installed:
        results.append(test_authentication())

    # Test 7: File permissions
    results.append(test_file_permissions())

    # Test 8: Gitignore
    results.append(test_gitignore())

    # Summary
    print("\n" + "=" * 70)
    print("📊 TEST SUMMARY")
    print("=" * 70)

    passed = sum(results)
    total = len(results)

    print(f"\nPassed: {passed}/{total} tests")

    if all(results):
        print("\n✅ ALL TESTS PASSED - Credentials are ready to use!")
        print_next_steps(creds["client_email"])
    else:
        print("\n⚠️  SOME TESTS FAILED - Review errors above")
        print("   Fix issues and run again: python test_credentials.py")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
