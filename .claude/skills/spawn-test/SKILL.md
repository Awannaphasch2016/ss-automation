---
name: spawn-test
description: Test Claude Code configuration changes (hooks, MCP servers, settings) by spawning a fresh Claude instance and observing its behavior. Use when changes require a restart to take effect.

# Agent Kernel Protocol (Principle #29)
domain: testing_configuration
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Spawned instance executed test prompt AND configuration changes detected (hooks/MCP) AND structured report generated with tool usage analysis"
entities:
  - claude_instance
  - configuration_file
  - test_prompt
  - execution_report
  - hook
  - mcp_server
  - tool_invocation
relations:
  - instance_spawned_with_configuration
  - configuration_contains_hooks
  - configuration_contains_mcp_servers
  - prompt_triggers_behavior
  - behavior_invokes_tools
  - report_captures_tool_usage
  - report_detects_configuration_effects
---

# Spawn Test Skill

**Purpose**: Test configuration changes that require Claude Code restart (hooks, MCP servers, settings.json) without manually restarting.

**How it works**: Spawns a separate `claude -p` instance in the current project directory. The spawned instance picks up the current `.claude/settings.json` and `.mcp.json`, executes a test prompt, and outputs structured results for analysis.

---

## When to Use

- After modifying `.claude/settings.json` (hooks)
- After modifying `.mcp.json` (MCP servers)
- After changing agent/skill definitions that affect tool discovery
- To compare behavior with/without specific config changes
- To verify hooks fire correctly
- To verify MCP tools are discovered and used

## Quick Usage

### Single test run

```bash
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "analyze meta_to_sheets.py and suggest improvements" \
  --model sonnet \
  --max-budget 0.50
```

### Compare with/without hooks

```bash
# Run 1: With current hooks
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "analyze meta_to_sheets.py" \
  --output-dir /tmp/spawn-test/with-hooks

# Temporarily disable hooks, then:
# Run 2: Without hooks
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "analyze meta_to_sheets.py" \
  --output-dir /tmp/spawn-test/without-hooks

# Compare reports
diff /tmp/spawn-test/with-hooks/report.json /tmp/spawn-test/without-hooks/report.json
```

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `--prompt` | (required) | The test prompt to send |
| `--output-dir` | `/tmp/spawn-test-results/<timestamp>` | Where to save results |
| `--model` | `sonnet` | Model to use (`sonnet`, `opus`, `haiku`) |
| `--max-budget` | `0.50` | Max USD spend for the test |
| `--allowed-tools` | (all) | Restrict tools (e.g., `"Read,Grep,Glob,ToolSearch"`) |
| `--timeout` | `120` | Timeout in seconds |

## Output Files

| File | Content |
|------|---------|
| `stdout.json` | Full Claude JSON response (result, cost, turns, model) |
| `stderr.log` | Debug output including hook execution and MCP traces |
| `report.json` | Parsed summary with tool usage detection |

## Report Fields

```json
{
  "model": "claude-sonnet-4-...",
  "num_turns": 5,
  "cost_usd": 0.0234,
  "duration_ms": 15000,
  "agent_kernel_tools_used": ["tuple_init", "evaluate_gradient"],
  "blackboard_tools_used": [],
  "hooks_detected": 3,
  "mcp_activity": 12,
  "hook_log_sample": ["[DEBUG] Executing hooks for PostToolUse:mcp__agent-kernel__tuple_init"],
  "result_length": 4520
}
```

## Test Scenarios

### Verify hooks bootstrap agent-kernel usage
```bash
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "analyze meta_to_sheets.py codebase and suggest improvements"

# Check report.json: agent_kernel_tools_used should contain tuple_init, evaluate_gradient
```

### Verify MCP server is reachable
```bash
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "use blackboard to contribute a test fact"

# Check report.json: blackboard_tools_used should contain contribute_fact
```

### Verify Stop hook gradient loop
```bash
bash .claude/skills/spawn-test/scripts/spawn-and-observe.sh \
  --prompt "analyze meta_to_sheets.py" \
  --timeout 180

# Check stderr.log for stop hook execution traces
```

## Limitations

- `claude -p` runs non-interactively — no AskUserQuestion, no permission prompts
- Hooks that depend on interactive features won't trigger
- MCP servers must be startable (no auth prompts)
- Cost applies to the spawned instance separately
- Debug output format may change between Claude Code versions
