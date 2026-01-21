"""
Google Sheets Setup Wizard

Interactive guide to set up Google credentials for Meta Ads automation.

Usage:
    python setup_wizard.py
"""

import sys
import webbrowser
from pathlib import Path
import time


def print_header(text):
    """Print section header."""
    print("\n" + "=" * 70)
    print(text)
    print("=" * 70 + "\n")


def wait_for_enter(prompt="Press ENTER when done..."):
    """Wait for user to press Enter."""
    input(f"\n{prompt}")


def open_url(url, description):
    """Open URL in browser with confirmation."""
    print(f"\n🌐 Opening: {description}")
    print(f"   URL: {url}")

    choice = input("\n   Open in browser? (Y/n): ").strip().lower()

    if choice != "n":
        try:
            webbrowser.open(url)
            print("   ✅ Opened in browser")
        except Exception as e:
            print(f"   ⚠️  Could not open automatically: {e}")
            print(f"   Please manually open: {url}")
    else:
        print(f"   Please manually open: {url}")


def check_credentials_exist():
    """Check if credentials.json already exists."""
    if Path("credentials.json").exists():
        print("⚠️  credentials.json already exists!")
        print("   Do you want to:")
        print("   1. Keep existing file (skip setup)")
        print("   2. Replace with new credentials")

        choice = input("\n   Choice (1/2): ").strip()

        if choice == "1":
            print("\n✅ Using existing credentials.json")
            return True

        print("\n🔄 Will create new credentials (existing file will be backed up)")
        backup_path = Path("credentials.json.backup")
        Path("credentials.json").rename(backup_path)
        print(f"   Backup saved: {backup_path}")

    return False


def step1_create_project():
    """Step 1: Create Google Cloud project."""
    print_header("STEP 1: Create Google Cloud Project")

    print("We need to create a Google Cloud project (free, takes 2 minutes)")
    print("\n📝 What you'll do:")
    print("   1. Sign in with your Google account")
    print("   2. Click 'NEW PROJECT'")
    print("   3. Enter project name: meta-ads-automation")
    print("   4. Click 'CREATE'")
    print("   5. Wait ~30 seconds for project creation")
    print("   6. Select your project from the dropdown")

    open_url("https://console.cloud.google.com/projectcreate", "Google Cloud Console")

    wait_for_enter()

    print("\n✅ Project created!")


def step2_enable_apis():
    """Step 2: Enable required APIs."""
    print_header("STEP 2: Enable Google Sheets API")

    print("Enable the Google Sheets API (allows programmatic access)")
    print("\n📝 What you'll do:")
    print("   1. Search for 'Google Sheets API'")
    print("   2. Click on the result")
    print("   3. Click blue 'ENABLE' button")
    print("   4. Wait for confirmation")

    open_url("https://console.cloud.google.com/apis/library", "API Library")

    wait_for_enter()

    print("\n💡 Optional but recommended: Enable Google Drive API too")
    print("   (Allows listing/creating sheets programmatically)")

    choice = input("\n   Enable Drive API? (Y/n): ").strip().lower()

    if choice != "n":
        print("\n   Repeat same steps for 'Google Drive API'")
        time.sleep(2)

    print("\n✅ APIs enabled!")


def step3_create_service_account():
    """Step 3: Create service account."""
    print_header("STEP 3: Create Service Account")

    print("Create a 'robot account' for automated access")
    print("\n📝 What you'll do:")
    print("   1. Click '+ CREATE SERVICE ACCOUNT'")
    print("   2. Enter details:")
    print("      - Name: meta-ads-sheets-writer")
    print("      - Description: Writes Meta ad metrics to Google Sheets")
    print("   3. Click 'CREATE AND CONTINUE'")
    print("   4. Role: Leave EMPTY (skip)")
    print("   5. Click 'CONTINUE'")
    print("   6. Click 'DONE'")

    open_url(
        "https://console.cloud.google.com/iam-admin/serviceaccounts",
        "Service Accounts",
    )

    wait_for_enter()

    print("\n✅ Service account created!")


def step4_copy_email():
    """Step 4: Copy service account email."""
    print_header("STEP 4: Copy Service Account Email")

    print("⚠️  IMPORTANT: You'll need this email to share your Google Sheet!")
    print("\n📝 What you'll do:")
    print("   1. Find your service account in the list")
    print("   2. Look at the 'Email' column")
    print("   3. Copy the full email address")
    print("      (looks like: name@project-123456.iam.gserviceaccount.com)")

    print("\n📋 Paste the email here (so we can show it later):")
    service_account_email = input("   Email: ").strip()

    if "@" not in service_account_email or ".iam.gserviceaccount.com" not in service_account_email:
        print("\n⚠️  That doesn't look like a service account email")
        print("   Expected format: name@project-id.iam.gserviceaccount.com")
        print("   Continuing anyway...")

    print(f"\n✅ Email saved: {service_account_email}")

    return service_account_email


def step5_download_key():
    """Step 5: Download credentials key."""
    print_header("STEP 5: Download Credentials Key")

    print("Download the JSON key file (your authentication secret)")
    print("\n📝 What you'll do:")
    print("   1. Click on your service account name")
    print("   2. Click 'KEYS' tab")
    print("   3. Click 'ADD KEY' dropdown")
    print("   4. Select 'Create new key'")
    print("   5. Key type: JSON (default)")
    print("   6. Click 'CREATE'")
    print("   7. File downloads automatically to ~/Downloads/")

    print("\n🌐 Service Accounts page:")
    print("   https://console.cloud.google.com/iam-admin/serviceaccounts")

    wait_for_enter()

    print("\n📁 Now let's move the file to the correct location...")

    downloads_dir = Path.home() / "Downloads"
    print(f"\n   Looking for JSON files in: {downloads_dir}")

    # Find recently downloaded JSON files
    json_files = sorted(
        downloads_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True
    )

    if json_files:
        print(f"\n   Found {len(json_files)} JSON file(s):")
        for i, f in enumerate(json_files[:5], 1):
            size_kb = f.stat().st_size / 1024
            print(f"   {i}. {f.name} ({size_kb:.1f} KB)")

        if len(json_files) > 5:
            print(f"   ... and {len(json_files) - 5} more")

        print(f"\n   Which file is your credentials? (1-{min(5, len(json_files))})")
        choice = input("   Choice: ").strip()

        try:
            idx = int(choice) - 1
            selected_file = json_files[idx]

            # Move and rename
            target = Path("credentials.json")
            selected_file.rename(target)

            print(f"\n   ✅ Moved to: {target.absolute()}")
            print(f"   ✅ Renamed to: credentials.json")

            return True

        except (ValueError, IndexError):
            print("\n   ⚠️  Invalid choice")

    print("\n   🔧 Manual alternative:")
    print("      mv ~/Downloads/your-file.json ./credentials.json")

    wait_for_enter("   Press ENTER after moving file manually...")

    if Path("credentials.json").exists():
        print("\n   ✅ credentials.json found!")
        return True
    else:
        print("\n   ❌ credentials.json not found")
        return False


def step6_test_credentials():
    """Step 6: Test credentials."""
    print_header("STEP 6: Test Credentials")

    print("Let's verify everything is set up correctly")
    print("\n🧪 Running test script...")

    import subprocess

    try:
        result = subprocess.run(
            [sys.executable, "test_credentials.py"],
            capture_output=False,
            text=True,
        )

        if result.returncode == 0:
            print("\n✅ Credentials test PASSED!")
            return True
        else:
            print("\n⚠️  Some tests failed - review output above")
            return False

    except Exception as e:
        print(f"\n❌ Could not run test: {e}")
        print("   Try manually: python test_credentials.py")
        return False


def step7_share_sheet(service_account_email):
    """Step 7: Share Google Sheet."""
    print_header("STEP 7: Share Your Google Sheet")

    print("Final step: Give the service account access to your sheet")
    print("\n📝 What you'll do:")
    print("   1. Open your Google Sheet")
    print("   2. Click 'Share' button (top right)")
    print("   3. Paste this email:")
    print(f"\n      📧 {service_account_email}")
    print("\n   4. Permission level: Editor")
    print("   5. UNCHECK 'Notify people' (it's a robot!)")
    print("   6. Click 'Share'")

    print("\n💡 Tip: Copy the email above (you'll need to paste it)")

    wait_for_enter()

    print("\n✅ Sheet shared!")


def final_summary():
    """Print final summary and next steps."""
    print_header("🎉 SETUP COMPLETE!")

    print("Your Google Sheets automation is ready!")
    print("\n✅ What we did:")
    print("   1. Created Google Cloud project")
    print("   2. Enabled Google Sheets API")
    print("   3. Created service account")
    print("   4. Downloaded credentials.json")
    print("   5. Tested authentication")
    print("   6. Shared sheet with service account")

    print("\n🚀 Next steps:")
    print("   1. Test the integration:")
    print("      python meta_to_sheets.py")
    print("\n   2. If successful, integrate real Meta API")
    print("   3. Set up daily automation (cron/Lambda/GitHub Actions)")

    print("\n📚 Documentation:")
    print("   - Setup guide: docs/GOOGLE_SETUP.md")
    print("   - Project README: README.md")
    print("   - Test credentials: python test_credentials.py")

    print("\n💡 Need help?")
    print("   - Check docs/GOOGLE_SETUP.md for troubleshooting")
    print("   - Re-run wizard: python setup_wizard.py")


def main():
    """Run setup wizard."""
    print_header("🧙 Google Sheets Setup Wizard")

    print("This wizard will guide you through setting up Google credentials")
    print("for automated Google Sheets access.")
    print("\n⏱️  Time required: ~10 minutes")
    print("💰 Cost: $0 (completely free)")

    print("\n📋 What we'll do:")
    print("   1. Create Google Cloud project")
    print("   2. Enable Google Sheets API")
    print("   3. Create service account (robot user)")
    print("   4. Download credentials file")
    print("   5. Test authentication")
    print("   6. Share your sheet")

    print("\n📖 Full documentation: docs/GOOGLE_SETUP.md")

    choice = input("\n🚀 Ready to start? (Y/n): ").strip().lower()

    if choice == "n":
        print("\n   No problem! Run again when ready: python setup_wizard.py")
        return

    # Check if credentials already exist
    if check_credentials_exist():
        print("\n   Skipping to test...")
        step6_test_credentials()
        return

    # Step-by-step wizard
    try:
        step1_create_project()
        step2_enable_apis()
        step3_create_service_account()
        service_account_email = step4_copy_email()
        key_downloaded = step5_download_key()

        if not key_downloaded:
            print("\n⚠️  Setup incomplete - credentials file not found")
            print("   Try downloading the key manually and run:")
            print("   python test_credentials.py")
            return

        # Secure the file
        import os

        os.chmod("credentials.json", 0o600)
        print("\n🔒 Set secure file permissions (600)")

        step6_test_credentials()
        step7_share_sheet(service_account_email)
        final_summary()

    except KeyboardInterrupt:
        print("\n\n⚠️  Setup interrupted by user")
        print("   Run again to continue: python setup_wizard.py")
        sys.exit(1)

    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
