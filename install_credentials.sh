#!/bin/bash
# Install Google Service Account Credentials
#
# This script helps you move and secure the credentials file downloaded from GCP.
#
# Usage:
#   ./install_credentials.sh [path/to/downloaded/file.json]
#
# Or run without arguments to auto-detect from ~/Downloads/

set -e  # Exit on error

PROJECT_DIR="/home/anak/dev/ss-automation"
CREDENTIALS_FILE="credentials.json"
DOWNLOADS_DIR="$HOME/Downloads"

echo "=================================================="
echo "Google Credentials Installation Script"
echo "=================================================="
echo ""

# Check if file provided as argument
if [ $# -eq 1 ]; then
    SOURCE_FILE="$1"

    if [ ! -f "$SOURCE_FILE" ]; then
        echo "❌ Error: File not found: $SOURCE_FILE"
        exit 1
    fi

    echo "✅ Using provided file: $SOURCE_FILE"

else
    # Auto-detect from Downloads
    echo "🔍 Searching for JSON files in: $DOWNLOADS_DIR"
    echo ""

    # Find JSON files modified in last hour
    JSON_FILES=$(find "$DOWNLOADS_DIR" -maxdepth 1 -name "*.json" -mmin -60 -type f 2>/dev/null | sort -r)

    if [ -z "$JSON_FILES" ]; then
        echo "❌ No recent JSON files found in Downloads/"
        echo ""
        echo "💡 Solutions:"
        echo "   1. Download credentials from GCP (see docs/GOOGLE_SETUP.md)"
        echo "   2. Or run with file path: ./install_credentials.sh path/to/file.json"
        exit 1
    fi

    echo "Found JSON files (modified in last hour):"
    echo ""

    # Show list with numbers
    i=1
    declare -a file_array
    while IFS= read -r file; do
        filename=$(basename "$file")
        filesize=$(du -h "$file" | cut -f1)
        filetime=$(stat -c %y "$file" | cut -d' ' -f1-2 | cut -d'.' -f1)
        echo "   $i. $filename"
        echo "      Size: $filesize | Modified: $filetime"
        file_array[$i]=$file
        ((i++))
    done <<< "$JSON_FILES"

    echo ""
    echo "Which file is your credentials? (1-$((i-1)), or 'q' to quit)"
    read -p "Choice: " choice

    if [ "$choice" = "q" ] || [ "$choice" = "Q" ]; then
        echo "Cancelled."
        exit 0
    fi

    if ! [[ "$choice" =~ ^[0-9]+$ ]] || [ "$choice" -lt 1 ] || [ "$choice" -ge "$i" ]; then
        echo "❌ Invalid choice"
        exit 1
    fi

    SOURCE_FILE="${file_array[$choice]}"
    echo ""
    echo "✅ Selected: $(basename "$SOURCE_FILE")"
fi

# Validate JSON format
echo ""
echo "🔍 Validating JSON format..."

if ! python3 -c "import json; json.load(open('$SOURCE_FILE'))" 2>/dev/null; then
    echo "❌ Invalid JSON format"
    echo "   File may be corrupted. Try downloading again."
    exit 1
fi

echo "✅ Valid JSON format"

# Check for required fields
echo ""
echo "🔍 Checking for service account fields..."

if ! python3 -c "
import json
with open('$SOURCE_FILE') as f:
    data = json.load(f)
    required = ['type', 'project_id', 'private_key', 'client_email']
    missing = [k for k in required if k not in data]
    if missing:
        print('Missing fields:', missing)
        exit(1)
    if data.get('type') != 'service_account':
        print('Error: Not a service account key')
        exit(1)
" 2>/dev/null; then
    echo "❌ File doesn't appear to be a valid service account key"
    exit 1
fi

echo "✅ Service account key validated"

# Show service account info
echo ""
echo "📧 Service Account Email:"
python3 -c "import json; print('   ' + json.load(open('$SOURCE_FILE'))['client_email'])"

echo ""
echo "📁 Project ID:"
python3 -c "import json; print('   ' + json.load(open('$SOURCE_FILE'))['project_id'])"

# Backup existing credentials if present
BACKUP_MADE=false
if [ -f "$PROJECT_DIR/$CREDENTIALS_FILE" ]; then
    echo ""
    echo "⚠️  credentials.json already exists"
    read -p "   Replace it? (y/N): " replace

    if [ "$replace" != "y" ] && [ "$replace" != "Y" ]; then
        echo "Cancelled."
        exit 0
    fi

    BACKUP_FILE="$PROJECT_DIR/credentials.json.backup.$(date +%Y%m%d_%H%M%S)"
    cp "$PROJECT_DIR/$CREDENTIALS_FILE" "$BACKUP_FILE"
    echo "   Backup saved: $(basename "$BACKUP_FILE")"
    BACKUP_MADE=true
fi

# Copy file to project directory
echo ""
echo "📋 Installing credentials..."

cp "$SOURCE_FILE" "$PROJECT_DIR/$CREDENTIALS_FILE"
echo "   ✅ Copied to: $PROJECT_DIR/$CREDENTIALS_FILE"

# Set secure permissions
chmod 600 "$PROJECT_DIR/$CREDENTIALS_FILE"
echo "   ✅ Set permissions: 600 (owner read-only)"

# Verify it's gitignored
if git -C "$PROJECT_DIR" check-ignore "$CREDENTIALS_FILE" >/dev/null 2>&1; then
    echo "   ✅ File is gitignored (won't be committed)"
else
    echo "   ⚠️  File is NOT in .gitignore - adding it..."
    echo "$CREDENTIALS_FILE" >> "$PROJECT_DIR/.gitignore"
    echo "   ✅ Added to .gitignore"
fi

echo ""
echo "=================================================="
echo "✅ CREDENTIALS INSTALLED SUCCESSFULLY!"
echo "=================================================="
echo ""
echo "🧪 Next step: Test the credentials"
echo "   cd $PROJECT_DIR"
echo "   python test_credentials.py"
echo ""

if [ "$BACKUP_MADE" = true ]; then
    echo "💾 Previous credentials backed up (in case you need to restore)"
    echo ""
fi

echo "📚 Documentation:"
echo "   - Setup guide: docs/GOOGLE_SETUP.md"
echo "   - Quick reference: docs/QUICK_REFERENCE.md"
echo ""
