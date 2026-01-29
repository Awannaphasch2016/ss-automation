# Unified Agent Solution: One Source, Two Systems

## The Problem

```
Currently:
┌─────────────────────────────────────┐
│  Claude Code                         │
│  Reads: .claude/agents/*.md         │
│  Schema: name, description, model,   │
│          tools + markdown body       │
└─────────────────────────────────────┘

┌─────────────────────────────────────┐
│  Claude-Flow                         │
│  Reads: .claude-flow/agents.json    │
│  Schema: agentId, agentType, config │
│  NO custom prompt support           │
└─────────────────────────────────────┘

Result: Double work, divergent systems
```

## The Insight

**Claude-Flow doesn't actually execute agents** - it's a coordination layer:
- Tracks agent lifecycle (spawn, idle, terminated)
- Manages swarm topology
- Routes tasks to agents
- Stores metrics

**Claude Code's Task tool DOES execute agents** - it's the execution layer:
- Creates actual Claude API calls
- Reads `.claude/agents/*.md` for custom prompts
- Has access to tools (Read, Write, Edit, etc.)

## The Solution: Single Source + Adapter

```
┌─────────────────────────────────────────────────────────────────────┐
│                    SINGLE SOURCE OF TRUTH                            │
│                    .claude/agents/*.md                               │
│                                                                      │
│  Format: Claude Code's schema (name, description, model, tools)      │
│  Body: Custom system prompt (markdown)                               │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              │
          ┌───────────────────┴───────────────────┐
          ▼                                       ▼
┌─────────────────────────┐           ┌─────────────────────────┐
│  CLAUDE CODE (Native)   │           │  ADAPTER LAYER          │
│                         │           │  (New Component)         │
│  Reads .claude/agents/  │           │                         │
│  directly ✅             │           │  Transforms agent.md    │
│                         │           │  → claude-flow format   │
│  No changes needed      │           │                         │
└─────────────────────────┘           └─────────────────────────┘
                                                  │
                                                  ▼
                                      ┌─────────────────────────┐
                                      │  CLAUDE-FLOW            │
                                      │                         │
                                      │  Uses transformed       │
                                      │  agent configs          │
                                      │                         │
                                      │  When spawning, calls   │
                                      │  Claude Code Task tool  │
                                      │  with agent name        │
                                      └─────────────────────────┘
```

## Solution Options

### Option A: Claude-Flow Wrapper MCP (Original SS-52 Plan)

Build an MCP server that wraps claude-flow and injects prompts:

```
┌──────────────────────────────────────────────────────────────────┐
│  agent-kernel-mcp (New MCP Server)                                │
│                                                                   │
│  Tools:                                                          │
│  - agent_spawn_with_prompt                                       │
│    1. Read .claude/agents/{type}.md                              │
│    2. Extract system prompt                                      │
│    3. Call claude-flow agent_spawn with config                   │
│    4. Store prompt in memory for later execution                 │
│                                                                   │
│  - agent_execute                                                 │
│    1. Get stored prompt for agent                                │
│    2. Call Claude API with prompt + task                         │
│    3. Return result                                              │
└──────────────────────────────────────────────────────────────────┘

Pros:
- Full control over prompt injection
- Works with claude-flow coordination

Cons:
- Requires building/maintaining another MCP server
- Another moving part
- Still need to call claude-flow separately for coordination
```

### Option B: Pre-Sync Script (Simpler)

A script that syncs `.claude/agents/*.md` → `.claude-flow/agents.json`:

```bash
# sync-agents.sh
# Runs on: file change, pre-commit, or manually

for file in .claude/agents/*.md; do
  # Parse YAML frontmatter
  name=$(yq -f extract '.name' "$file")
  model=$(yq -f extract '.model' "$file")

  # Update claude-flow config
  jq --arg name "$name" --arg model "$model" \
    '.agents[$name] = {type: $name, model: $model}' \
    .claude-flow/agents.json > tmp && mv tmp .claude-flow/agents.json
done
```

Pros:
- Simple, no runtime overhead
- Both systems stay in sync

Cons:
- Doesn't solve the execution problem (claude-flow still doesn't use prompts)
- Just keeps metadata in sync

### Option C: DON'T Use Claude-Flow for Agent Spawning (Recommended) ✅

**Key insight**: Claude-Flow is great for COORDINATION but not needed for EXECUTION.

```
┌──────────────────────────────────────────────────────────────────┐
│  USE CLAUDE-FLOW FOR:                                             │
│                                                                   │
│  ✅ Swarm initialization (topology, coordination)                 │
│  ✅ Memory operations (store, search, retrieve)                   │
│  ✅ Hooks (pre-task, post-task, route)                            │
│  ✅ Session management                                            │
│  ✅ Metrics and status                                            │
└──────────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────────┐
│  USE CLAUDE CODE TASK TOOL FOR:                                   │
│                                                                   │
│  ✅ Actually spawning agents (reads .claude/agents/*.md)          │
│  ✅ Executing tasks with custom prompts                           │
│  ✅ Tool access (Read, Write, Edit, Bash)                         │
└──────────────────────────────────────────────────────────────────┘

Combined Pattern:
┌───────────────────────────────────────────────────────────────────┐
│                                                                    │
│  // 1. Use Claude-Flow for coordination setup                      │
│  Bash("npx @claude-flow/cli@latest swarm init --topology mesh")   │
│                                                                    │
│  // 2. Use Claude-Flow to decide WHICH agent to use               │
│  Bash("npx @claude-flow/cli@latest hooks route --task 'fix bug'") │
│  // Returns: { suggested_agent: "coder", model: "sonnet" }        │
│                                                                    │
│  // 3. Use Claude Code Task tool to EXECUTE with custom prompt    │
│  Task({                                                           │
│    subagent_type: "coder",  // ← Reads .claude/agents/coder.md   │
│    prompt: "Fix the authentication bug",                          │
│    model: "sonnet"                                                │
│  })                                                               │
│                                                                    │
│  // 4. Use Claude-Flow to store results in memory                 │
│  Bash("npx @claude-flow/cli@latest memory store ...")             │
│                                                                    │
└───────────────────────────────────────────────────────────────────┘
```

**This is the "best of both worlds" approach:**
- Claude-Flow handles coordination (what it's good at)
- Claude Code handles execution (what it's good at)
- Single source of truth for agent definitions (`.claude/agents/*.md`)
- No wrapper MCP needed
- Both systems can evolve independently

### Option D: Contribute to Claude-Flow (Long-term)

Submit a PR to claude-flow to:
1. Read agent definitions from `.claude/agents/*.md`
2. Or add a `--config-path` option to `agent spawn`
3. Or add `systemPrompt` to the spawn config that actually gets used

This would make claude-flow natively support custom prompts.

## Recommended Approach: Option C + Convention

**Immediate action**: Use this pattern in CLAUDE.md:

```markdown
## Agent Execution Pattern

**For spawning agents with custom prompts, ALWAYS use Claude Code's Task tool:**

```javascript
// DON'T: Use claude-flow MCP to spawn (no custom prompts)
mcp__claude-flow__agent_spawn({ agentType: "coder" })  // ❌

// DO: Use Claude Code Task tool (reads .claude/agents/coder.md)
Task({ subagent_type: "coder", prompt: "..." })  // ✅
```

**Use claude-flow CLI for coordination:**
```bash
# Swarm setup
npx @claude-flow/cli@latest swarm init --topology mesh

# Routing decision
npx @claude-flow/cli@latest hooks route --task "..."

# Memory operations
npx @claude-flow/cli@latest memory store/search/retrieve
```
```

**Benefits:**
1. ✅ One source of truth: `.claude/agents/*.md`
2. ✅ Claude Code uses it natively
3. ✅ Claude-Flow handles coordination (doesn't need prompts)
4. ✅ No additional MCP servers to maintain
5. ✅ Both systems can evolve independently

## Agent File Format (Unified)

```markdown
---
# Required (Claude Code)
name: coder
description: Implementation specialist for writing clean, efficient code

# Optional (Claude Code)
model: sonnet
tools:
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Bash

# Optional (for our registry/cognitive-prompt.mjs)
principles:
  - defensive-programming
  - error-handling-duality
skills:
  - code-review
tuple_binding:
  slot: Constraints
  effect: expand
---

# Code Implementation Agent

You are a senior software engineer specialized in writing clean,
maintainable, and efficient code following best practices...

[Full system prompt in markdown body]
```

The markdown body is what gets injected as the system prompt when Claude Code spawns the agent via Task tool.
