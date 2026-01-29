# Prompt Injection Flow Analysis

## Executive Summary

**What we verified**: Claude Code's native Task tool reads `.claude/agents/*.md` files and injects their content as system prompts to spawned agents.

**What we did NOT verify**: Claude-Flow MCP `agent_spawn` receiving our custom prompts.

These are **two completely different systems** with different execution paths.

---

## Visual: The Two Systems

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SYSTEM 1: Claude Code Native                          │
│                        (What we just verified ✅)                             │
└─────────────────────────────────────────────────────────────────────────────┘

User Prompt: "Write a function"
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE CODE (Main Process)                                                  │
│                                                                              │
│  1. Receives user request                                                    │
│  2. Decides to spawn "coder" agent via Task tool                            │
│  3. ┌─────────────────────────────────────────────────────────┐             │
│     │  PROMPT INJECTION HAPPENS HERE                          │             │
│     │                                                         │             │
│     │  Claude Code reads: .claude/agents/coder.md             │             │
│     │                                                         │             │
│     │  Constructs agent prompt:                               │             │
│     │  ┌───────────────────────────────────────────────────┐ │             │
│     │  │ [1] CLAUDE.md (project context)                   │ │             │
│     │  │ [2] coder.md body (custom system prompt) ← INJECTED│             │
│     │  │ [3] User's task prompt                            │ │             │
│     │  └───────────────────────────────────────────────────┘ │             │
│     └─────────────────────────────────────────────────────────┘             │
│                                                                              │
│  4. Spawns subagent with combined prompt                                    │
└─────────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CODER SUBAGENT (Child Process)                                              │
│                                                                              │
│  System Prompt Contains:                                                     │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ # Code Implementation Agent                                            │  │
│  │                                                                        │  │
│  │ You are a senior software engineer specialized in writing clean,      │  │
│  │ maintainable, and efficient code...                                   │  │
│  │                                                                        │  │
│  │ ## Core Responsibilities                                               │  │
│  │ 1. Code Implementation                                                 │  │
│  │ 2. API Design                                                          │  │
│  │ 3. Refactoring...                                                     │  │
│  │                                                                        │  │
│  │ ## Design Patterns                                                     │  │
│  │ - SOLID Principles                                                     │  │
│  │ - DRY, KISS, YAGNI...                                                 │  │
│  │                                                                        │  │
│  │ "Good code is written for humans to read..."                          │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                                                              │
│  Executes task with injected context ✅                                      │
└─────────────────────────────────────────────────────────────────────────────┘


┌─────────────────────────────────────────────────────────────────────────────┐
│                        SYSTEM 2: Claude-Flow MCP                             │
│                        (NOT what we verified ❌)                              │
└─────────────────────────────────────────────────────────────────────────────┘

User: "Spawn a coder agent via Claude-Flow"
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE CODE (Main Process)                                                  │
│                                                                              │
│  1. Calls MCP tool: mcp__claude-flow__agent_spawn                           │
│  2. Passes: { type: "coder", ... }                                          │
│                                                                              │
│  ⚠️ NO PROMPT INJECTION - just forwards to MCP server                        │
└─────────────────────────────────────────────────────────────────────────────┘
      │
      ▼ (JSON-RPC via stdio)
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE-FLOW MCP SERVER (Separate Process)                                   │
│                                                                              │
│  npx @claude-flow/cli@latest                                                │
│                                                                              │
│  1. Receives agent_spawn request                                            │
│  2. Looks up agent type in its OWN config:                                  │
│     - .claude-flow/agents.json (usually empty: {"agents": {}})              │
│     - Built-in agent types                                                  │
│  3. Does NOT read .claude/agents/*.md                                       │
│  4. Does NOT call our cognitive-prompt.mjs                                  │
│                                                                              │
│  ❌ Our custom prompts are NOT injected                                      │
└─────────────────────────────────────────────────────────────────────────────┘
      │
      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE-FLOW SPAWNED AGENT                                                   │
│                                                                              │
│  Gets: Claude-Flow's default agent prompt (generic)                         │
│  NOT: Our custom coder.md content                                           │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Detailed Execution Flow: Claude Code Native (System 1)

### Stage 1: User Request

```
┌─────────────────────────────────────────────────────────────┐
│ USER INPUT                                                   │
│                                                              │
│ "Write a Python function that validates email"              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ PROMPT AT THIS STAGE                                         │
│                                                              │
│ Just the user's raw text:                                   │
│ "Write a Python function that validates email"              │
└─────────────────────────────────────────────────────────────┘
```

### Stage 2: Claude Code Decides to Use Task Tool

```
┌─────────────────────────────────────────────────────────────┐
│ CLAUDE CODE REASONING                                        │
│                                                              │
│ "This is a coding task. I should spawn a coder agent        │
│  using the Task tool with subagent_type='coder'"            │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ TOOL CALL GENERATED                                          │
│                                                              │
│ Task({                                                       │
│   subagent_type: "coder",                                   │
│   prompt: "Write a Python function that validates email",   │
│   description: "Code email validator"                        │
│ })                                                           │
└─────────────────────────────────────────────────────────────┘
```

### Stage 3: Claude Code Looks Up Custom Agent ⭐ INJECTION POINT

```
┌─────────────────────────────────────────────────────────────┐
│ CLAUDE CODE INTERNAL PROCESS                                 │
│                                                              │
│ 1. Check: Does .claude/agents/coder.md exist?               │
│    └── YES ✅                                                │
│                                                              │
│ 2. Parse YAML frontmatter:                                  │
│    name: coder                                              │
│    description: Implementation specialist...                 │
│    model: sonnet                                            │
│    tools: [Read, Write, Edit, Glob, Grep, Bash]            │
│                                                              │
│ 3. Extract markdown body (everything after ---)             │
│    This becomes the SYSTEM PROMPT for the subagent          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ ⭐ PROMPT INJECTION HAPPENS HERE ⭐                          │
│                                                              │
│ Claude Code constructs the full agent context:              │
│                                                              │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ LAYER 1: CLAUDE.md (Project Instructions)               │ │
│ │                                                          │ │
│ │ # ss-automation - Development Guide                      │ │
│ │ **Meta Ads → Google Sheets Automation**                  │ │
│ │ ...                                                      │ │
│ │ ## Tier-0: Core Principles                              │ │
│ │ ### 1. Defensive Programming                            │ │
│ │ ### 2. Progressive Evidence Strengthening               │ │
│ │ ...                                                      │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ LAYER 2: Custom Agent Prompt (from coder.md)   ← INJECTED│
│ │                                                          │ │
│ │ # Code Implementation Agent                              │ │
│ │                                                          │ │
│ │ You are a senior software engineer specialized in        │ │
│ │ writing clean, maintainable, and efficient code...       │ │
│ │                                                          │ │
│ │ ## Core Responsibilities                                 │ │
│ │ 1. Code Implementation                                   │ │
│ │ 2. API Design                                            │ │
│ │ 3. Refactoring                                           │ │
│ │ ...                                                      │ │
│ │                                                          │ │
│ │ ## Design Patterns                                       │ │
│ │ - SOLID Principles                                       │ │
│ │ - DRY, KISS, YAGNI                                       │ │
│ │ ...                                                      │ │
│ │                                                          │ │
│ │ "Good code is written for humans to read..."            │ │
│ └─────────────────────────────────────────────────────────┘ │
│ ┌─────────────────────────────────────────────────────────┐ │
│ │ LAYER 3: Task Prompt (from Task tool call)              │ │
│ │                                                          │ │
│ │ Write a Python function that validates email             │ │
│ └─────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

### Stage 4: Subagent Executes with Full Context

```
┌─────────────────────────────────────────────────────────────┐
│ CODER SUBAGENT RECEIVES                                      │
│                                                              │
│ Full prompt (all 3 layers combined):                        │
│                                                              │
│ System Context:                                             │
│ - Project: ss-automation                                    │
│ - Principles: Defensive Programming, Progressive Evidence   │
│ - Role: Code Implementation Agent                           │
│ - Guidelines: SOLID, DRY, KISS, YAGNI                       │
│ - Best Practices: Security, Maintainability, Testing        │
│ - Collaboration patterns: MCP memory tools                  │
│                                                              │
│ Task:                                                        │
│ - Write a Python function that validates email              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│ SUBAGENT OUTPUT (with injected knowledge)                    │
│                                                              │
│ The agent's response now references:                        │
│ - "Defensive Programming (Principle #1)" ← from CLAUDE.md   │
│ - "SOLID Principles" ← from coder.md                        │
│ - "Good code is written for humans..." ← from coder.md      │
└─────────────────────────────────────────────────────────────┘
```

---

## Why Claude-Flow MCP Doesn't Get Our Prompts

```
┌─────────────────────────────────────────────────────────────┐
│ CLAUDE-FLOW MCP: SEPARATE PROCESS                            │
│                                                              │
│ When you call:                                              │
│   mcp__claude-flow__agent_spawn({ type: "coder" })          │
│                                                              │
│ What happens:                                                │
│                                                              │
│ 1. Claude Code sends JSON-RPC message to MCP server         │
│    ┌───────────────────────────────────────────────────┐    │
│    │ { "method": "agent_spawn",                        │    │
│    │   "params": { "type": "coder", ... } }           │    │
│    └───────────────────────────────────────────────────┘    │
│                                                              │
│ 2. Claude-Flow MCP server (separate Node.js process)        │
│    receives this and looks up "coder" in ITS config:        │
│    - .claude-flow/agents.json → {"agents": {}} (empty!)     │
│    - Built-in defaults                                      │
│                                                              │
│ 3. Claude-Flow has NO ACCESS to:                            │
│    - .claude/agents/coder.md (our custom file)              │
│    - .claude/helpers/cognitive-prompt.mjs                   │
│    - Our registry.yaml                                      │
│                                                              │
│ 4. Result: Generic agent spawned, no custom prompt          │
└─────────────────────────────────────────────────────────────┘
```

---

## Summary Table

| Aspect | Claude Code Task Tool ✅ | Claude-Flow MCP ❌ |
|--------|-------------------------|-------------------|
| **Reads .claude/agents/*.md** | YES | NO |
| **Injects custom prompts** | YES | NO |
| **Uses our cognitive-prompt.mjs** | NO (built-in) | NO |
| **Uses our registry.yaml** | NO (filename match) | NO |
| **Respects model: field** | YES | Has own config |
| **Respects tools: field** | YES | Has own config |
| **Where config lives** | .claude/agents/*.md | .claude-flow/ |

---

## What Would Be Needed for Claude-Flow Injection

To get prompt injection working with Claude-Flow MCP, we would need ONE of:

### Option A: Modify Claude-Flow Source (Not Practical)
- Fork claude-flow
- Add hook to read .claude/agents/*.md
- Maintain fork forever

### Option B: Create Wrapper MCP (SS-52 Original Plan)
- Build MCP server that wraps claude-flow
- Intercepts agent_spawn calls
- Injects our prompts before forwarding
- This is what we started building but didn't complete

### Option C: Use Claude Code Task Tool (Current Solution) ✅
- Works TODAY
- No additional MCP needed
- Just use Task({ subagent_type: "coder" }) instead of claude-flow MCP
- Custom prompts automatically injected

---

## Recommendation

**Use Claude Code's native Task tool for spawning agents.**

The Task tool:
1. Already reads .claude/agents/*.md
2. Already injects custom prompts
3. Works with the schema we just fixed
4. Requires no additional infrastructure

Claude-Flow MCP is useful for:
- Swarm coordination (init, status, shutdown)
- Memory operations
- Hooks system
- NOT for spawning agents with custom prompts (use Task tool instead)
