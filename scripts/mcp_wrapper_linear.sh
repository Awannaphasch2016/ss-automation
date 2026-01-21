#!/bin/bash
# MCP wrapper for Linear that loads credentials from Doppler
# This script is called by Claude Code when starting the Linear MCP server

set -e

# Load the Linear API key from Doppler
export LINEAR_API_TOKEN=$(doppler secrets get LINEAR_API_KEY -p ss-automation -c dev --plain)

# Execute the Linear MCP server
exec npx -y @tacticlaunch/mcp-linear "$@"
