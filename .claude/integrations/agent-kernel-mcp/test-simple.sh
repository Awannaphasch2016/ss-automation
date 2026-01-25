#!/bin/bash
# Simple smoke test for Agent Kernel MCP Server

set -e

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

MCP_SERVER="/home/anak/dev/ss-automation/.claude/integrations/agent-kernel-mcp/build/index.js"
PASS=0
FAIL=0

echo "========================================="
echo "  Agent Kernel MCP Server Smoke Test"
echo "========================================="
echo ""

# Test 1: Server builds
echo -e "${YELLOW}Test 1: Build artifacts exist${NC}"
if [ -f "$MCP_SERVER" ]; then
  echo -e "${GREEN}✓ PASS${NC}: build/index.js exists"
  ((PASS++))
else
  echo -e "${RED}✗ FAIL${NC}: build/index.js not found"
  ((FAIL++))
fi
echo ""

# Test 2: Server starts
echo -e "${YELLOW}Test 2: Server startup${NC}"
if timeout 2 node "$MCP_SERVER" 2>&1 | grep -q "Agent Kernel MCP server running on stdio"; then
  echo -e "${GREEN}✓ PASS${NC}: Server starts and prints startup message"
  ((PASS++))
else
  echo -e "${RED}✗ FAIL${NC}: Server failed to start"
  ((FAIL++))
fi
echo ""

# Test 3: Source files exist
echo -e "${YELLOW}Test 3: Required source directories${NC}"
required_dirs=(
  "/home/anak/dev/ss-automation/.claude/principles"
  "/home/anak/dev/ss-automation/.claude/commands"
  "/home/anak/dev/ss-automation/.claude/skills"
)

for dir in "${required_dirs[@]}"; do
  if [ -d "$dir" ]; then
    echo -e "${GREEN}✓${NC} $dir exists"
    ((PASS++))
  else
    echo -e "${RED}✗${NC} $dir not found"
    ((FAIL++))
  fi
done
echo ""

# Test 4: Tool modules compiled
echo -e "${YELLOW}Test 4: Tool modules compiled${NC}"
tool_modules=(
  "build/tools/principles.js"
  "build/tools/commands.js"
  "build/tools/skills.js"
  "build/tools/dslp.js"
  "build/tools/claude-md.js"
)

cd /home/anak/dev/ss-automation/.claude/integrations/agent-kernel-mcp

for module in "${tool_modules[@]}"; do
  if [ -f "$module" ]; then
    echo -e "${GREEN}✓${NC} $module compiled"
    ((PASS++))
  else
    echo -e "${RED}✗${NC} $module not found"
    ((FAIL++))
  fi
done
echo ""

# Test 5: Verify file reading capability (indirect test)
echo -e "${YELLOW}Test 5: Can access principle files${NC}"
principle_files=$(ls /home/anak/dev/ss-automation/.claude/principles/*.md 2>/dev/null | wc -l)
if [ "$principle_files" -gt 5 ]; then
  echo -e "${GREEN}✓ PASS${NC}: Found $principle_files principle files"
  ((PASS++))
else
  echo -e "${RED}✗ FAIL${NC}: Not enough principle files found"
  ((FAIL++))
fi
echo ""

# Test 6: TypeScript compilation check
echo -e "${YELLOW}Test 6: TypeScript compilation${NC}"
cd /home/anak/dev/ss-automation/.claude/integrations/agent-kernel-mcp
if npm run build 2>&1 | grep -qE "(Build complete|Successfully compiled)"; then
  echo -e "${GREEN}✓ PASS${NC}: TypeScript compiles without errors"
  ((PASS++))
else
  # If no specific success message, check if it completes without error
  if npm run build > /dev/null 2>&1; then
    echo -e "${GREEN}✓ PASS${NC}: Build completes successfully"
    ((PASS++))
  else
    echo -e "${RED}✗ FAIL${NC}: Build failed"
    ((FAIL++))
  fi
fi
echo ""

# Summary
echo "========================================="
echo "  Summary"
echo "========================================="
echo "Total checks: $((PASS + FAIL))"
echo -e "${GREEN}Passed: ${PASS}${NC}"
echo -e "${RED}Failed: ${FAIL}${NC}"
echo ""

if [ $FAIL -eq 0 ]; then
  echo -e "${GREEN}All smoke tests passed!${NC}"
  echo ""
  echo "Next steps:"
  echo "1. Test with MCP Inspector: npx @modelcontextprotocol/inspector node build/index.js"
  echo "2. Configure Claude Desktop (see MANUAL_TESTING.md)"
  echo "3. Test actual tool calls via Claude interface"
  exit 0
else
  echo -e "${RED}Some tests failed.${NC}"
  exit 1
fi
