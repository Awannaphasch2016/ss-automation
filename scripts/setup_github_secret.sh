#!/bin/bash

# Setup GitHub Secret for OpenRouter API Key
# This script helps you securely set the OPENROUTER_API_KEY secret

echo "=== GitHub Secret Setup ==="
echo ""
echo "This script will help you set the OPENROUTER_API_KEY secret."
echo ""

# Check if gh CLI is installed
if ! command -v gh &> /dev/null; then
    echo "❌ Error: GitHub CLI (gh) is not installed."
    echo "Install it from: https://cli.github.com/"
    exit 1
fi

# Check if user is authenticated
if ! gh auth status &> /dev/null; then
    echo "❌ Error: Not authenticated with GitHub CLI."
    echo "Run: gh auth login"
    exit 1
fi

echo "Enter your OpenRouter API key:"
echo "(Input will be hidden for security)"
read -s OPENROUTER_API_KEY

if [ -z "$OPENROUTER_API_KEY" ]; then
    echo "❌ Error: API key cannot be empty."
    exit 1
fi

echo ""
echo "Setting secret OPENROUTER_API_KEY in repository..."

# Set the secret
if gh secret set OPENROUTER_API_KEY --repo Awannaphasch2016/ss-automation --body "$OPENROUTER_API_KEY"; then
    echo "✅ Secret set successfully!"
    echo ""
    echo "Verifying..."
    gh secret list --repo Awannaphasch2016/ss-automation
    echo ""
    echo "✅ Setup complete! You can now test the workflows."
else
    echo "❌ Error: Failed to set secret."
    exit 1
fi
