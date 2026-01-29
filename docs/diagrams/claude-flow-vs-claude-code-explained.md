# Claude-Flow vs Claude Code: What Each Actually Does

## The Critical Misunderstanding

**Claude-Flow and Claude Code are SEPARATE systems that don't call each other.**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          THE REALITY                                         │
│                                                                              │
│   Claude-Flow CLI/MCP              Claude Code (this process)               │
│   ─────────────────────           ───────────────────────────               │
│   - Separate Node.js process       - The AI you're talking to               │
│   - Has NO connection to Claude    - Has Task tool built-in                 │
│   - Just returns JSON/text         - Actually calls Claude API              │
│   - Advisory/coordination only     - Actually executes code                 │
│                                                                              │
│   They DO NOT call each other automatically!                                 │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## What `hooks route` Actually Does

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  YOU RUN:                                                                    │
│  npx @claude-flow/cli@latest hooks route --task "fix auth bug"              │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE-FLOW PROCESS (Node.js CLI)                                           │
│                                                                              │
│  1. Loads learned patterns from .claude-flow/learning/                       │
│  2. Computes semantic similarity between task and patterns                   │
│  3. Looks up which agent types match which patterns                          │
│  4. Returns JSON with recommendation                                         │
│                                                                              │
│  OUTPUT:                                                                     │
│  {                                                                           │
│    "suggested_agent": "security-architect",                                  │
│    "confidence": 0.61,                                                       │
│    "model": "sonnet",                                                        │
│    "alternatives": ["security-auditor", "reviewer"]                          │
│  }                                                                           │
│                                                                              │
│  ⚠️  THIS IS JUST TEXT OUTPUT. IT DOES NOTHING ELSE.                         │
│  ⚠️  NO AGENT IS SPAWNED. NO CODE IS EXECUTED. NO CLAUDE API CALL.           │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │ (The output just prints to terminal)
                                      │ (Nothing else happens automatically)
                                      ▼
                                    DONE
```

## What Claude Code's Task Tool Actually Does

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE (me) CALLS:                                                          │
│  Task({ subagent_type: "coder", prompt: "fix auth bug" })                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  CLAUDE CODE INTERNAL (Anthropic's code, not claude-flow)                    │
│                                                                              │
│  1. Sees subagent_type = "coder"                                            │
│  2. Checks: Does .claude/agents/coder.md exist?                             │
│     └── YES                                                                 │
│  3. Reads the file, parses YAML frontmatter                                 │
│  4. Extracts markdown body as system prompt                                 │
│  5. Creates NEW Claude API call with:                                       │
│     - System prompt = CLAUDE.md + coder.md body                             │
│     - User prompt = "fix auth bug"                                          │
│     - Model = from frontmatter or parameter                                 │
│  6. Returns the subagent's response                                         │
│                                                                              │
│  ✅ THIS ACTUALLY SPAWNS AN AGENT AND EXECUTES CODE                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## How They're Supposed To Work Together (Manual Orchestration)

**YOU (or Claude Code's main process) must be the orchestrator:**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: Ask claude-flow for advice (optional)                               │
│                                                                              │
│  Claude (me) runs:                                                           │
│  Bash("npx @claude-flow/cli@latest hooks route --task 'fix auth bug'")      │
│                                                                              │
│  Gets back: { suggested_agent: "security-architect", confidence: 0.61 }     │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │ (Claude reads this output)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: Claude (me) DECIDES to use the suggestion                           │
│                                                                              │
│  "Okay, claude-flow suggests security-architect.                            │
│   I'll spawn that agent using Task tool."                                   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │ (Claude makes the decision)
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: Claude (me) calls Task tool                                         │
│                                                                              │
│  Task({                                                                      │
│    subagent_type: "security-architect",  ← From claude-flow suggestion      │
│    prompt: "fix auth bug",                                                  │
│    model: "sonnet"                                                          │
│  })                                                                          │
│                                                                              │
│  This reads .claude/agents/security-architect.md (if it exists)             │
│  And spawns an actual agent with that system prompt                         │
└─────────────────────────────────────────────────────────────────────────────┘
```

## The Architecture Reality

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                                                                              │
│                         ┌─────────────────────┐                             │
│                         │    YOU (Human)       │                             │
│                         └──────────┬──────────┘                             │
│                                    │                                         │
│                                    ▼                                         │
│                         ┌─────────────────────┐                             │
│                         │   CLAUDE CODE        │                             │
│                         │   (Main Process)     │                             │
│                         │                      │                             │
│                         │   - Talks to you     │                             │
│                         │   - Has tools:       │                             │
│                         │     - Task           │◄────── Actually spawns     │
│                         │     - Read           │        agents via Claude   │
│                         │     - Write          │        API                 │
│                         │     - Bash ─────────────────┐                     │
│                         │     - etc.           │      │                     │
│                         └─────────────────────┘      │                     │
│                                    │                  │                     │
│                    ┌───────────────┴──────┐          │                     │
│                    │                      │          │                     │
│                    ▼                      ▼          ▼                     │
│         ┌──────────────────┐   ┌──────────────────────────┐               │
│         │  .claude/agents/ │   │   CLAUDE-FLOW CLI        │               │
│         │  *.md files      │   │   (Separate Process)     │               │
│         │                  │   │                          │               │
│         │  - coder.md      │   │   Bash calls like:       │               │
│         │  - reviewer.md   │   │   npx @claude-flow/cli   │               │
│         │  - etc.          │   │     hooks route          │               │
│         │                  │   │     memory store         │               │
│         │  Read by Task    │   │     swarm init           │               │
│         │  tool directly   │   │                          │               │
│         └──────────────────┘   │   Returns: JSON/text     │               │
│                                │   Does NOT call Claude    │               │
│                                │   Does NOT spawn agents   │               │
│                                │   Just advisory info      │               │
│                                └──────────────────────────┘               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

## What Claude-Flow IS Good For

| Claude-Flow Feature | What It Does | Does It Execute Agents? |
|---------------------|--------------|------------------------|
| `hooks route` | Returns agent recommendation | ❌ NO |
| `hooks pre-task` | Returns task analysis | ❌ NO |
| `memory store` | Stores data in local DB | ❌ NO |
| `memory search` | Searches stored data | ❌ NO |
| `swarm init` | Creates coordination config | ❌ NO |
| `agent spawn` (MCP) | Registers agent in registry | ❌ NO (just bookkeeping) |

**Claude-Flow is a coordination/advisory layer. It does NOT execute agents.**

## What Claude Code's Task Tool IS Good For

| Task Tool Feature | What It Does | Does It Execute Agents? |
|-------------------|--------------|------------------------|
| Spawns subagent | Creates new Claude API call | ✅ YES |
| Reads .claude/agents/*.md | Loads custom system prompts | ✅ YES |
| Passes tools to subagent | Subagent can use Read, Write, etc. | ✅ YES |
| Returns results | Gets subagent's response | ✅ YES |

**Claude Code's Task tool is the actual execution layer.**

## Why This Matters

```
THE MISCONCEPTION:
"hooks route calls Task which spawns agent"
                    ↓
                  WRONG

THE REALITY:
"hooks route returns JSON"
"I (Claude) read that JSON"
"I (Claude) call Task myself"
"Task reads .claude/agents/*.md"
"Task spawns agent via Claude API"
                    ↓
                 CORRECT
```

## Code Boundary Summary

| System | Codebase | Calls Claude API? | Reads .claude/agents/*.md? |
|--------|----------|-------------------|---------------------------|
| **Claude Code** | Anthropic (closed source) | ✅ YES | ✅ YES |
| **Claude-Flow CLI** | @claude-flow/cli (npm) | ❌ NO | ❌ NO |
| **Claude-Flow MCP** | Same package, MCP mode | ❌ NO | ❌ NO |

**There is NO code in claude-flow that:**
- Calls Claude's API
- Reads .claude/agents/*.md files
- Passes custom prompts to Claude
- Actually executes tasks

**Claude-Flow is purely a coordination/metadata system.**

## The Solution (Reiterated)

Since they're separate:

1. **Define agents ONCE** in `.claude/agents/*.md` (Claude Code's format)
2. **Use claude-flow for coordination** (routing decisions, memory, swarm config)
3. **Use Claude Code's Task tool for execution** (actually spawning agents)

```javascript
// Pattern for using both:

// 1. Get routing advice from claude-flow (optional)
const routeResult = Bash("npx @claude-flow/cli@latest hooks route --task 'fix bug'")
// Returns: { suggested_agent: "coder", confidence: 0.8 }

// 2. Use Task tool to actually execute (this is what spawns the agent)
Task({
  subagent_type: "coder",  // Reads .claude/agents/coder.md
  prompt: "fix the auth bug"
})

// 3. Store results in claude-flow memory (optional)
Bash("npx @claude-flow/cli@latest memory store --key 'result' --value '...'")
```

**The Task() call is what reads .claude/agents/*.md and injects the prompt.**
**Claude-flow never sees or uses those files.**
