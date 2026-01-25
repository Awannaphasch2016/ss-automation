# Testing Agent Kernel MCP Server

This guide explains how to test the Agent Kernel MCP server in different environments.

## Prerequisites

```bash
cd .claude/integrations/agent-kernel-mcp
npm install
npm run build
```

## Method 1: Test with Claude Desktop

### Step 1: Configure Claude Desktop

Add the MCP server to your Claude Desktop configuration:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%/Claude/claude_desktop_config.json`
**Linux**: `~/.config/Claude/claude_desktop_config.json`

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

**Important**: Replace `/absolute/path/to/ss-automation` with the actual absolute path to your project.

### Step 2: Restart Claude Desktop

Close and reopen Claude Desktop to load the new MCP configuration.

### Step 3: Test MCP Tools

Open a new conversation in Claude Desktop and try these prompts:

```
Can you list all available Agent Kernel principles?
```

Claude should call the `list_principles` MCP tool.

```
Get the defensive-programming principle
```

Claude should call the `get_principle` MCP tool with name="defensive-programming".

```
What DSLP domains are available?
```

Claude should call the `list_dslp_domains` MCP tool.

```
Load the code-review skill
```

Claude should call the `load_skill` MCP tool with skill_name="code-review".

## Method 2: Test with Claude CLI (Ephemeral Session)

This method tests that ephemeral Claude sessions can access Agent Kernel knowledge.

### Step 1: Install Claude CLI MCP Support

Ensure you have the latest Claude CLI with MCP support:

```bash
npm install -g @anthropic-ai/claude-cli
```

### Step 2: Configure MCP for CLI

Create or update `~/.claude/config.json`:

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

### Step 3: Test with One-Off Prompt

```bash
claude --mcp agent-kernel "List all Agent Kernel commands"
```

Expected behavior: Claude should call the `list_commands` MCP tool and return a list of commands.

```bash
claude --mcp agent-kernel "What is the Thinking Tuple Protocol?"
```

Expected behavior: Claude should search or get principles related to the Thinking Tuple.

## Method 3: Direct MCP Server Test

Test the MCP server directly to verify it starts correctly:

```bash
cd .claude/integrations/agent-kernel-mcp
./test-mcp.sh
```

You should see:

```
Agent Kernel MCP server running on stdio
```

Press Ctrl+C to stop.

## Method 4: Integration with ruvnet Agents

When ruvnet spawns agents, they can access Agent Kernel knowledge via MCP:

```markdown
You are a research agent with access to Agent Kernel.

To execute /explore:
1. Call: mcp__agent_kernel__get_command("explore")
2. Follow the returned instructions
3. Apply the exploration pattern
4. Report findings
```

Test this by spawning a ruvnet agent with MCP access and having it call Agent Kernel tools.

## Verification Checklist

- [ ] `npm run build` completes without errors
- [ ] `./test-mcp.sh` starts the server successfully
- [ ] Claude Desktop shows agent-kernel MCP tools available
- [ ] `list_principles` returns principle list
- [ ] `get_command("explore")` returns explore command definition
- [ ] `load_skill("code-review")` returns code review checklist
- [ ] `list_dslp_domains` returns domain list
- [ ] `get_claude_md` returns CLAUDE.md content
- [ ] Ephemeral Claude CLI session can call MCP tools
- [ ] ruvnet agents can access Agent Kernel knowledge

## Troubleshooting

### Server doesn't start

- Verify `npm run build` completed successfully
- Check that `build/index.js` exists
- Ensure Node.js version >= 18

### MCP tools not appearing in Claude Desktop

- Verify absolute path in config is correct
- Restart Claude Desktop completely
- Check Claude Desktop logs for errors

### Tools return errors

- Verify `.claude/` directory structure is intact
- Check file permissions (MCP server needs read access)
- Look for specific error messages in tool responses

### CLI can't find MCP server

- Verify `~/.claude/config.json` has correct absolute path
- Test direct server start with `node build/index.js`
- Check Claude CLI version supports MCP

## Expected Tool Outputs

### `list_principles()`

Should return JSON array like:
```json
["defensive-programming", "progressive-evidence", "logging-discipline", ...]
```

### `get_command("explore")`

Should return markdown content of `.claude/commands/explore.md`

### `list_dslp_domains()`

Should return JSON array like:
```json
["web_motion", "behavioral_invariant", ...]
```

### `get_claude_md()`

Should return full content of `.claude/CLAUDE.md`

## Next Steps

After successful testing:

1. Document MCP configuration in team wiki
2. Share MCP server setup with team
3. Create templates for ruvnet agents to use MCP tools
4. Update Linear SS-46 with results
