# Agent Kernel MCP - Example Usage

This document demonstrates how external Claude sessions use Agent Kernel MCP tools.

## Scenario 1: ruvnet Agent Needs to Execute /explore

Without MCP, the ruvnet agent would need the full `/explore` prompt injected into its context.

With MCP, the agent can fetch it dynamically:

```markdown
**Agent Prompt:**
You are a research agent exploring the codebase for authentication patterns.

**Steps:**
1. Call MCP tool: get_command("explore")
2. Parse the returned command instructions
3. Execute the exploration following Agent Kernel protocol
4. Report findings in the expected format

**Agent Action:**
→ calls mcp__agent_kernel__get_command({ name: "explore" })

← receives:
"""
# /explore - Systematic Exploration

[Full explore command content from .claude/commands/explore.md]
"""

→ Agent now knows HOW to explore using Agent Kernel methodology
→ Executes exploration
→ Returns results
```

## Scenario 2: Ephemeral Session Needs Principle Guidance

A one-off Claude CLI session implementing a feature needs defensive programming guidance:

```markdown
**User Command:**
claude --mcp agent-kernel "Implement login API endpoint following Agent Kernel principles"

**Claude's Internal Process:**
1. Recognizes need for defensive programming
2. Calls: get_principle("defensive-programming")
3. Receives principle content
4. Applies principle to implementation
5. Returns code that validates inputs, fails fast, etc.

**MCP Tool Call:**
→ mcp__agent_kernel__get_principle({ name: "defensive-programming" })

← receives:
"""
# Principle #1: Defensive Programming

Fail fast and visibly when something is wrong. Silent failures hide bugs.
Validate configuration at startup, not on first use.
...
"""

→ Claude implements endpoint with defensive practices
```

## Scenario 3: Agent Needs DSLP Pattern for Animation

A frontend agent needs to implement scroll animations using DSLP:

```markdown
**Agent Task:**
Implement scroll-triggered fade-in animations for product cards

**Agent Process:**
1. Identifies domain: web_motion
2. Calls: list_dslp_domains()
3. Confirms web_motion exists
4. Calls: get_dslp_pattern("web_motion", "scroll_reveal")
5. Receives pattern definition
6. Generates code following pattern

**MCP Tool Calls:**
→ mcp__agent_kernel__list_dslp_domains({})

← receives: ["web_motion", "behavioral_invariant", ...]

→ mcp__agent_kernel__get_dslp_pattern({
    domain: "web_motion",
    pattern_name: "scroll_reveal"
  })

← receives:
{
  "scene_type": "scroll_reveal",
  "semantic": {
    "driver": "scroll_position",
    "trigger": "viewport_intersection",
    ...
  }
}

→ Agent generates React component with scroll animations
```

## Scenario 4: Multi-Agent Collaboration

Multiple agents working on a feature need consistent understanding of Agent Kernel commands:

```markdown
**System Setup:**
- Agent A: Backend implementation
- Agent B: Frontend implementation
- Agent C: Testing and verification

**All agents have MCP access to Agent Kernel**

**Agent A (Backend):**
→ get_command("step")
→ get_principle("defensive-programming")
→ Implements API with defensive checks

**Agent B (Frontend):**
→ get_command("animate")
→ get_dslp_pattern("web_motion", "scroll_reveal")
→ Implements UI with DSLP patterns

**Agent C (Testing):**
→ get_command("validate")
→ load_skill("code-review")
→ Verifies both implementations against Agent Kernel standards

**Result:** All agents operate with shared Agent Kernel knowledge without prompt duplication
```

## Scenario 5: Loading Complete CLAUDE.md Context

An agent orchestrator needs to understand the full project context:

```markdown
**Orchestrator Agent:**
You coordinate multiple specialized agents for a complex feature.

**Initialization:**
→ mcp__agent_kernel__get_claude_md({})

← receives: [Full CLAUDE.md content with all principles, guidelines, references]

→ Orchestrator now understands:
  - Project type and structure
  - All tier-0 principles
  - Available commands and skills
  - DSLP domains
  - Principle routing rules

→ Spawns specialized agents with appropriate context:
  - Deployment agent → gets deployment principles
  - Testing agent → gets testing principles
  - etc.
```

## Scenario 6: Searching for Relevant Principles

An agent needs principles related to a specific concern:

```markdown
**Agent Task:**
Implement database migration for user table

**Agent Process:**
→ mcp__agent_kernel__search_principles({ keyword: "database" })

← receives:
[
  {
    "name": "database-first-data",
    "tier": 1,
    "excerpt": "Database is ground truth. Never cache without invalidation..."
  },
  {
    "name": "database-resource-naming",
    "tier": 1,
    "excerpt": "Table names are plural, lowercase, snake_case..."
  },
  {
    "name": "database-migrations",
    "tier": 2,
    "excerpt": "Migrations are forward-only, idempotent..."
  }
]

→ Agent retrieves full content of relevant principles
→ get_principle("database-migrations")
→ Implements migration following Agent Kernel patterns
```

## Key Benefits

### 1. No Prompt Duplication
- Agent Kernel knowledge exists in ONE place (.claude/)
- All agents access it via MCP
- Updates propagate immediately to all agents

### 2. Dynamic Context Loading
- Agents load only what they need
- Reduces token usage
- Faster agent initialization

### 3. Consistency Across Sessions
- Ephemeral sessions use same knowledge as long-running sessions
- ruvnet agents align with Agent Kernel protocol
- No drift between agent behaviors

### 4. Composable Knowledge Access
- Agents can query principles, commands, skills independently
- Mix and match knowledge components
- Build complex behaviors from primitives

### 5. Version Control
- Agent Kernel knowledge tracked in git
- MCP server always serves latest version
- No stale prompt copies

## Tool Call Patterns

### Pattern 1: Command Execution
```typescript
// Agent wants to execute /explore
const command = await mcp__agent_kernel__get_command({ name: "explore" });
// Parse command instructions
// Execute following protocol
```

### Pattern 2: Principle Application
```typescript
// Agent needs defensive programming guidance
const principle = await mcp__agent_kernel__get_principle({
  name: "defensive-programming"
});
// Apply principle to implementation
```

### Pattern 3: Skill Loading
```typescript
// Agent needs code review checklist
const skill = await mcp__agent_kernel__load_skill({
  skill_name: "code-review"
});
// Execute checklist items
```

### Pattern 4: DSLP Pattern Discovery
```typescript
// Agent needs animation patterns
const domains = await mcp__agent_kernel__list_dslp_domains({});
const pattern = await mcp__agent_kernel__get_dslp_pattern({
  domain: "web_motion",
  pattern_name: "scroll_reveal"
});
// Generate code from pattern
```

### Pattern 5: Complete Context Loading
```typescript
// Orchestrator needs full context
const claudeMd = await mcp__agent_kernel__get_claude_md({});
// Parse and distribute to specialized agents
```

## Integration Testing

To verify MCP tools work correctly with external agents:

1. **Test tool availability**: Confirm all 10 tools are discoverable
2. **Test tool execution**: Each tool returns expected content
3. **Test agent integration**: ruvnet agent can call tools successfully
4. **Test ephemeral sessions**: One-off Claude CLI uses tools correctly
5. **Test error handling**: Invalid parameters return proper errors

See [TESTING.md](TESTING.md) for detailed testing procedures.
