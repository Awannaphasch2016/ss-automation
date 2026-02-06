#!/bin/bash
# Start a SEPARATE Chrome instance with remote debugging (doesn't affect your main Chrome)
# Usage: ./scripts/start-chrome-debug.sh

echo "=============================================="
echo "Starting Chrome with Remote Debugging"
echo "=============================================="
echo ""
echo "This starts a SEPARATE Chrome instance."
echo "Your main Chrome windows will stay open."
echo ""

# Launch Windows Chrome with a SEPARATE user data directory via PowerShell
powershell.exe -Command 'Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=$env:TEMP\chrome-debug-profile"' 2>/dev/null

echo "Waiting for Chrome to start..."
sleep 4

# Test connection
if curl -s http://localhost:9222/json/version >/dev/null 2>&1; then
    echo ""
    echo "SUCCESS! Chrome debug instance ready on port 9222"
    echo ""
    curl -s http://localhost:9222/json/version | grep -E '"Browser"|"User-Agent"'
    echo ""
    echo "================================================"
    echo "IMPORTANT: Log into Facebook in this new Chrome!"
    echo "================================================"
    echo ""
    echo "Then run:"
    echo "  python -m src.leads.facebook_checker --cdp http://localhost:9222 --url 'https://www.facebook.com/USERNAME'"
else
    echo ""
    echo "ERROR: Could not connect to Chrome debug port."
    echo "Try running this command directly in PowerShell:"
    echo '  Start-Process "C:\Program Files\Google\Chrome\Application\chrome.exe" -ArgumentList "--remote-debugging-port=9222","--user-data-dir=$env:TEMP\chrome-debug"'
fi
