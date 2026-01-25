#!/bin/bash

# Test script for Agent Kernel MCP server
# This script demonstrates how to configure and test the MCP tools

echo "Agent Kernel MCP Server - Test Script"
echo "======================================"
echo ""

# Check if build directory exists
if [ ! -d "build" ]; then
  echo "Error: build directory not found. Run 'npm run build' first."
  exit 1
fi

echo "1. Verifying build artifacts..."
if [ -f "build/index.js" ]; then
  echo "   ✓ MCP server built successfully"
else
  echo "   ✗ MCP server build missing"
  exit 1
fi

echo ""
echo "2. MCP Server Configuration"
echo "   To use this MCP server, add the following to your Claude Desktop config:"
echo ""
echo "   File: ~/Library/Application Support/Claude/claude_desktop_config.json (macOS)"
echo "   File: %APPDATA%/Claude/claude_desktop_config.json (Windows)"
echo "   File: ~/.config/Claude/claude_desktop_config.json (Linux)"
echo ""
echo "   Configuration:"
echo '   {'
echo '     "mcpServers": {'
echo '       "agent-kernel": {'
echo '         "command": "node",'
echo "         \"args\": [\"$(pwd)/build/index.js\"]"
echo '       }'
echo '     }'
echo '   }'
echo ""

echo "3. Available MCP Tools:"
echo "   - get_principle(name)           Get principle content by name"
echo "   - list_principles(tier?)        List all principles (optionally filtered by tier)"
echo "   - search_principles(keyword)    Search principles by keyword"
echo "   - get_command(name)             Get command instructions"
echo "   - list_commands(category?)      List commands (primitive/process/alias/all)"
echo "   - load_skill(skill_name)        Load skill checklist"
echo "   - get_dslp_pattern(domain, pattern_name)  Get DSLP pattern definition"
echo "   - list_dslp_domains()           List available DSLP domains"
echo "   - get_agent(agent_name)         Get agent definition"
echo "   - get_claude_md()               Get complete CLAUDE.md content"
echo ""

echo "4. Testing MCP server startup..."
echo "   Starting server (will run until Ctrl+C)..."
echo "   If you see 'Agent Kernel MCP server running on stdio', the server is working!"
echo ""
echo "   Press Ctrl+C to stop the server after verification."
echo ""

node build/index.js
