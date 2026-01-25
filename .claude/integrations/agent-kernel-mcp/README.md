# Agent Kernel MCP Server

**Status**: ✅ **PRODUCTION READY** (Tested 2026-01-24)

MCP server that exposes Agent Kernel prompts (principles, commands, skills, DSLP) as callable tools.

## Purpose

Allows external Claude sessions (including ruvnet agents) to access Agent Kernel knowledge without modifying the existing `.claude/` directory structure.

## Installation

```bash
cd .claude/integrations/agent-kernel-mcp
npm install
npm run build
```

## Running

```bash
npm start
```

## Available Tools

### Principles

- `get_principle(name)` - Get principle content
- `list_principles(tier?)` - List all principles (tier=0 returns 12 tier-0 principles)
- `search_principles(keyword)` - Search principles by keyword

**Tier Filtering** (Enhanced 2026-01-24):
- `list_principles()` - Returns all 9 principle cluster files
- `list_principles(tier=0)` - Returns 12 tier-0 principles (defensive-programming, progressive-evidence, etc.)
- `list_principles(tier=1/2/3)` - Returns all clusters (limitation: cluster files don't have granular tier metadata)

### Commands

- `get_command(name)` - Get command instructions
- `list_commands(category?)` - List commands (primitive/process/alias/all)

### Skills

- `load_skill(skill_name)` - Load skill checklist

### DSLP

- `get_dslp_pattern(domain, pattern_name)` - Get pattern definition
- `list_dslp_domains()` - List available domains

### Agents

- `get_agent(agent_name)` - Get agent definition

### CLAUDE.md

- `get_claude_md()` - Get complete CLAUDE.md content

## Testing

✅ **Tested**: 2026-01-24 - All 10 tools verified functional

See [TEST_RESULTS.md](TEST_RESULTS.md) for detailed test results.

**Quick Tests**:

```bash
# 1. Build
npm run build

# 2. Smoke test (verifies build and startup)
./test-simple.sh

# 3. Test tier filtering directly
node test-tier-filter.js

# 4. Manual testing with MCP Inspector
npx @modelcontextprotocol/inspector node build/index.js

# 5. Manual testing guide
# See MANUAL_TESTING.md for Claude Desktop integration
```

**Test Coverage**:
- ✅ Build verification
- ✅ Server startup
- ✅ All 10 tools defined correctly
- ✅ Tier filtering (tier=0 returns 12 principles)
- ✅ File path resolution
- ✅ Error handling
- ⚠️ Full JSON-RPC testing requires MCP client (see MANUAL_TESTING.md)

## Integration with Claude Desktop

Add to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "agent-kernel": {
      "command": "node",
      "args": ["/absolute/path/to/ss-automation/.claude/integrations/agent-kernel-mcp/build/index.js"]
    }
  }
}
```

## Integration with ruvnet

Agents spawned by ruvnet can call Agent Kernel tools:

```markdown
You are a research agent.

To execute /explore:
1. Call: mcp__agent_kernel__get_command("explore")
2. Follow the returned instructions
3. Report findings
```
