#!/bin/bash
# test-tools.sh - Interactive test script for Agent Kernel MCP Server
# Tests all 10 MCP tools with sample inputs

set -e

MCP_SERVER="/home/anak/dev/ss-automation/.claude/integrations/agent-kernel-mcp/build/index.js"
PASS_COUNT=0
FAIL_COUNT=0

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test helper function
test_tool() {
  local test_name="$1"
  local json_request="$2"
  local expected_pattern="$3"

  echo -e "${YELLOW}Testing: ${test_name}${NC}"

  # Send request to MCP server and capture response
  response=$(echo "$json_request" | timeout 5 node "$MCP_SERVER" 2>/dev/null | tail -1)

  if echo "$response" | grep -q "error"; then
    echo -e "${RED}✗ FAIL${NC}: Got error response"
    echo "Response: $response"
    ((FAIL_COUNT++))
    return 1
  fi

  if [ -n "$expected_pattern" ] && ! echo "$response" | grep -q "$expected_pattern"; then
    echo -e "${RED}✗ FAIL${NC}: Expected pattern not found"
    echo "Expected: $expected_pattern"
    echo "Response: $response"
    ((FAIL_COUNT++))
    return 1
  fi

  echo -e "${GREEN}✓ PASS${NC}"
  ((PASS_COUNT++))
  return 0
}

echo "========================================="
echo "  Agent Kernel MCP Server Test Suite"
echo "========================================="
echo ""

# Test 0: Server startup
echo -e "${YELLOW}Test 0: Server startup${NC}"
if timeout 2 node "$MCP_SERVER" 2>&1 | grep -q "Agent Kernel MCP server running on stdio"; then
  echo -e "${GREEN}✓ PASS${NC}: Server starts correctly"
  ((PASS_COUNT++))
else
  echo -e "${RED}✗ FAIL${NC}: Server startup failed"
  ((FAIL_COUNT++))
fi
echo ""

# Test 1: List tools
test_tool "list_tools" \
  '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' \
  "get_principle"

echo ""

# Test 2: list_principles (no tier)
test_tool "list_principles (all)" \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"list_principles","arguments":{}}}' \
  "deployment-principles"

echo ""

# Test 3: list_principles (tier=0)
test_tool "list_principles (tier=0)" \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_principles","arguments":{"tier":0}}}' \
  "defensive-programming"

echo ""

# Test 4: get_principle
test_tool "get_principle" \
  '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"get_principle","arguments":{"name":"defensive-programming"}}}' \
  "Principle"

echo ""

# Test 5: search_principles
test_tool "search_principles" \
  '{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"search_principles","arguments":{"keyword":"database"}}}' \
  "principles"

echo ""

# Test 6: list_commands
test_tool "list_commands" \
  '{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"list_commands","arguments":{}}}' \
  "commands"

echo ""

# Test 7: get_command
test_tool "get_command" \
  '{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"get_command","arguments":{"name":"explore"}}}' \
  "command"

echo ""

# Test 8: load_skill
test_tool "load_skill" \
  '{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"load_skill","arguments":{"name":"code-review"}}}' \
  "code"

echo ""

# Test 9: list_dslp_domains
test_tool "list_dslp_domains" \
  '{"jsonrpc":"2.0","id":9,"method":"tools/call","params":{"name":"list_dslp_domains","arguments":{}}}' \
  "domains"

echo ""

# Test 10: get_claude_md
test_tool "get_claude_md" \
  '{"jsonrpc":"2.0","id":10,"method":"tools/call","params":{"name":"get_claude_md","arguments":{}}}' \
  "ss-automation"

echo ""

# Summary
echo "========================================="
echo "  Test Summary"
echo "========================================="
echo -e "Total tests: $((PASS_COUNT + FAIL_COUNT))"
echo -e "${GREEN}Passed: ${PASS_COUNT}${NC}"
echo -e "${RED}Failed: ${FAIL_COUNT}${NC}"
echo ""

if [ $FAIL_COUNT -eq 0 ]; then
  echo -e "${GREEN}All tests passed!${NC}"
  exit 0
else
  echo -e "${RED}Some tests failed.${NC}"
  exit 1
fi
