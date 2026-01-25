# Manual Testing Guide - Agent Kernel MCP Server

This guide describes how to manually test the Agent Kernel MCP server integration with Claude Desktop or Claude CLI.

## Prerequisites

- Node.js installed
- Agent Kernel MCP server built (`npm run build` completed successfully)
- Claude Desktop or Claude CLI configured

## Configuration

### Option 1: Claude Desktop

1. **Locate Claude Desktop config**:
   ```bash
   # macOS
   ~/Library/Application Support/Claude/claude_desktop_config.json

   # Linux
   ~/.config/Claude/claude_desktop_config.json

   # Windows
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **Add MCP server configuration**:
   ```json
   {
     "mcpServers": {
       "agent-kernel": {
         "command": "node",
         "args": [
           "/absolute/path/to/ss-automation/.claude/integrations/agent-kernel-mcp/build/index.js"
         ]
       }
     }
   }
   ```

   **Important**: Replace `/absolute/path/to/ss-automation` with your actual project path.

3. **Restart Claude Desktop**

4. **Verify connection**:
   - Open Claude Desktop
   - Look for the MCP server icon in the UI
   - It should show "agent-kernel" as connected

### Option 2: Claude CLI (via MCP Inspector)

1. **Install MCP Inspector** (if not already installed):
   ```bash
   npx @modelcontextprotocol/inspector
   ```

2. **Start the MCP Inspector**:
   ```bash
   cd .claude/integrations/agent-kernel-mcp
   npx @modelcontextprotocol/inspector node build/index.js
   ```

3. **Open browser** to the URL shown (usually http://localhost:5173)

4. **Interact with tools** via the inspector UI

## Test Cases

### Test 1: List All Principles

**Prompt**: "List all Agent Kernel principles"

**Expected**: Claude should call `list_principles()` and return a list like:
- deployment-principles
- testing-principles
- integration-principles
- etc.

**Verification**: Response should show 9+ principle cluster files.

---

### Test 2: List Tier-0 Principles

**Prompt**: "List only tier-0 principles"

**Expected**: Claude should call `list_principles(tier=0)` and return:
- defensive-programming
- progressive-evidence
- logging-discipline
- execution-boundary
- configuration-variation
- universal-property-verification
- thinking-tuple-protocol
- commands-as-strategy-modes
- dslp-framework-integration
- unified-ontological-framework
- semantic-inheritance
- execution-modes

**Verification**: Response should show exactly 12 tier-0 principles.

---

### Test 3: Get Specific Principle

**Prompt**: "Show me the defensive-programming principle"

**Expected**: Claude should call `get_principle("defensive-programming")` and return the principle content.

**Verification**: Response should include principle definition with failure modes, examples, etc.

---

### Test 4: Search Principles

**Prompt**: "Find principles related to database"

**Expected**: Claude should call `search_principles("database")` and return matching principle files.

**Verification**: Response should include data-principles or similar.

---

### Test 5: List Commands

**Prompt**: "What Agent Kernel commands are available?"

**Expected**: Claude should call `list_commands()` and return command list.

**Verification**: Response should include commands like explore, validate, invariant, etc.

---

### Test 6: Get Specific Command

**Prompt**: "Show me the /explore command"

**Expected**: Claude should call `get_command("explore")` and return command documentation.

**Verification**: Response should include command purpose, usage, examples.

---

### Test 7: Load Skill

**Prompt**: "Load the code-review skill"

**Expected**: Claude should call `load_skill("code-review")` and return skill content.

**Verification**: Response should include code review checklist or workflow.

---

### Test 8: List DSLP Domains

**Prompt**: "What DSLP domains exist?"

**Expected**: Claude should call `list_dslp_domains()` and return domain list.

**Verification**: Response should include domains like web-motion, behavioral-invariant, etc.

---

### Test 9: Get DSLP Pattern

**Prompt**: "Show me the scroll_reveal pattern from web_motion domain"

**Expected**: Claude should call `get_dslp_pattern("web-motion", "scroll_reveal")`.

**Verification**: Response should include pattern definition with triggers, properties, etc.

---

### Test 10: Get CLAUDE.md

**Prompt**: "Show me the CLAUDE.md file"

**Expected**: Claude should call `get_claude_md()` and return the full CLAUDE.md content.

**Verification**: Response should include project context, tier-0 principles, references.

---

### Test 11: Get Agent Definition

**Prompt**: "Show me the explorer agent"

**Expected**: Claude should call `get_agent("explorer")`.

**Verification**: Response should include agent definition or error if not found.

---

## Troubleshooting

### Issue: MCP server not showing in Claude Desktop

**Solution**:
1. Check config file path is correct
2. Verify absolute path to build/index.js
3. Restart Claude Desktop completely
4. Check logs: `~/Library/Logs/Claude/` (macOS)

### Issue: "Tool call failed" errors

**Solution**:
1. Check server logs for errors
2. Verify `.claude/` directory exists at project root
3. Test server standalone: `node build/index.js`
4. Check file permissions

### Issue: Empty responses

**Solution**:
1. Verify files exist in `.claude/` directory
2. Check file paths in server code
3. Test with MCP Inspector for detailed error messages

### Issue: Tier filtering not working

**Solution**:
1. Rebuild server: `npm run build`
2. Restart Claude Desktop
3. Verify tier filtering implementation in principles.ts

## Expected Output Examples

### list_principles() - All Principles
```json
[
  "README",
  "configuration-principles",
  "data-principles",
  "deployment-principles",
  "index",
  "integration-principles",
  "meta-principles",
  "service-integration-principles",
  "testing-principles"
]
```

### list_principles(tier=0) - Tier-0 Principles
```json
[
  "defensive-programming",
  "progressive-evidence",
  "logging-discipline",
  "execution-boundary",
  "configuration-variation",
  "universal-property-verification",
  "thinking-tuple-protocol",
  "commands-as-strategy-modes",
  "dslp-framework-integration",
  "unified-ontological-framework",
  "semantic-inheritance",
  "execution-modes"
]
```

### get_claude_md() - First 500 chars
```
# ss-automation - Development Guide

**Meta Ads → Google Sheets Automation**

**CLAUDE.md is the ground truth contract for how we work.**

This document is part of the **Agent Kernel** - the cognitive operating system for AI-assisted development. See [AGENT-KERNEL.md](AGENT-KERNEL.md) for full architecture.

---

## About This Document

Principles are organized by **applicability tier**:
- **Tier-0 (Core)**: Apply to EVERY task - documented here
- **Tier-1/2/3 (Context-specific)**: Apply by task/domain - documented in `.claude/principles/`
...
```

## Performance Expectations

- **Server startup**: < 1 second
- **Tool list request**: < 100ms
- **File read operations**: < 500ms
- **CLAUDE.md read**: < 1s (48KB file)
- **Search operations**: < 1s

## Success Criteria

✅ All 10 tools accessible via Claude Desktop/CLI
✅ Tier filtering works correctly (tier=0 returns 12 principles)
✅ File reads successful (no permission errors)
✅ Error handling works (invalid parameters return errors, not crashes)
✅ Performance within expected ranges

## Next Steps

After successful manual testing:
1. Document results in TEST_RESULTS.md
2. Update Linear issue SS-46 with test status
3. Create integration guide for team
4. Consider adding more tools (get_spec, get_invariant, etc.)
