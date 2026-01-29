# Claude-Flow to Claude Code Integration Architecture

**Version**: 1.0
**Last Updated**: 2026-01-26
**Status**: Active

---

## Table of Contents

1. [High-Level Architecture](#high-level-architecture)
2. [Detailed Execution Flow](#detailed-execution-flow)
3. [System Boundaries and Responsibilities](#system-boundaries-and-responsibilities)
4. [Data Flow Diagram](#data-flow-diagram)
5. [Component Details](#component-details)
6. [Integration Points](#integration-points)
7. [Key Insights](#key-insights)

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLAUDE CODE (Orchestrator)                      │
│                                                                         │
│  ┌──────────────┐          ┌──────────────┐          ┌──────────────┐ │
│  │   User       │          │   Claude     │          │ Task Tool    │ │
│  │   Prompt     │ ────────>│  Decision    │ ────────>│ (Executor)   │ │
│  │              │          │   Engine     │          │              │ │
│  └──────────────┘          └──────┬───────┘          └──────┬───────┘ │
│                                   │                         │         │
└───────────────────────────────────┼─────────────────────────┼─────────┘
                                    │                         │
                    ┌───────────────┘                         └────────────┐
                    │                                                      │
                    v                                                      v
         ┌──────────────────────┐                           ┌─────────────────────┐
         │  CLAUDE-FLOW CLI     │                           │  .claude/agents/    │
         │  (Advisory Service)  │                           │  (Agent Definitions)│
         │                      │                           │                     │
         │  - Routing advice    │                           │  - coder.md         │
         │  - Memory ops        │                           │  - researcher.md    │
         │  - Coordination      │                           │  - tester.md        │
         │  - Hooks system      │                           │  - reviewer.md      │
         │                      │                           │  - architect.md     │
         │  Returns JSON        │                           │  - ...60+ agents    │
         └──────────────────────┘                           └─────────────────────┘
              (Node.js Process)                                  (Markdown Files)
```

**Key Principle**: Claude-Flow CLI **advises**, Claude Code Task tool **executes**.

---

## Detailed Execution Flow

### The Complete 7-Step Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 1: User Input                                                      │
└─────────────────────────────────────────────────────────────────────────┘

    User: "Implement authentication with JWT tokens"
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 2: Claude Calls Claude-Flow CLI (via Bash)                        │
└─────────────────────────────────────────────────────────────────────────┘

    Claude Code executes:

    Bash("npx @claude-flow/cli@latest hooks pre-task \
          --description 'Implement authentication with JWT tokens'")
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 3: Claude-Flow Returns JSON Recommendation                        │
└─────────────────────────────────────────────────────────────────────────┘

    Claude-Flow CLI output (JSON):

    {
      "routing": {
        "recommended_agents": ["security-architect", "coder", "tester"],
        "complexity_score": 7,
        "topology": "hierarchical",
        "model_recommendation": "sonnet"
      },
      "memory": {
        "related_patterns": ["JWT refresh token pattern", "Auth middleware"],
        "past_solutions": ["Similar auth in user-service repo"]
      },
      "coordination": {
        "max_agents": 8,
        "strategy": "specialized"
      }
    }
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 4: Claude Reads Recommendation and Decides                        │
└─────────────────────────────────────────────────────────────────────────┘

    Claude Decision Engine:

    - Complexity score 7 → Multi-agent needed
    - Model recommendation "sonnet" → Use Sonnet
    - Recommended agents: security-architect, coder, tester
    - Strategy: Spawn agents in parallel with Task tool
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 5: Claude Calls Task Tool with Recommended Agents                 │
└─────────────────────────────────────────────────────────────────────────┘

    Claude Code executes (in ONE message):

    Task({
      prompt: "Design auth architecture with JWT tokens...",
      subagent_type: "security-architect",
      model: "sonnet",
      run_in_background: true
    })

    Task({
      prompt: "Implement JWT auth based on architect design...",
      subagent_type: "coder",
      model: "sonnet",
      run_in_background: true
    })

    Task({
      prompt: "Write tests for auth implementation...",
      subagent_type: "tester",
      model: "sonnet",
      run_in_background: true
    })
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 6: Task Tool Reads Agent Definitions and Injects Context          │
└─────────────────────────────────────────────────────────────────────────┘

    For each Task call, Task tool:

    1. Reads: .claude/agents/security/security-architect.md
       ├─ Role definition
       ├─ Responsibilities
       ├─ Coordination patterns
       └─ Example workflows

    2. Injects combined prompt:
       ┌──────────────────────────────────────────────────┐
       │ [Agent Definition from .md file]                 │
       │                                                  │
       │ + [User's task-specific prompt]                 │
       │                                                  │
       │ + [Memory patterns from claude-flow]            │
       └──────────────────────────────────────────────────┘

    3. Spawns NEW Claude instance with full context
      │
      v
┌─────────────────────────────────────────────────────────────────────────┐
│ STEP 7: Agents Execute Concurrently                                    │
└─────────────────────────────────────────────────────────────────────────┘

    ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
    │ security-       │  │     coder       │  │     tester      │
    │ architect       │  │                 │  │                 │
    │                 │  │                 │  │                 │
    │ - Design auth   │  │ - Implement JWT │  │ - Write tests   │
    │   flow          │  │   middleware    │  │   for auth      │
    │ - Security      │  │ - Add endpoints │  │ - Test edge     │
    │   analysis      │  │ - Error handling│  │   cases         │
    │ - Store design  │  │                 │  │                 │
    │   in memory     │  │                 │  │                 │
    └────────┬────────┘  └────────┬────────┘  └────────┬────────┘
             │                    │                    │
             └────────────────────┴────────────────────┘
                                  │
                                  v
                    ┌──────────────────────────┐
                    │  Results Return to       │
                    │  Claude (orchestrator)   │
                    │                          │
                    │  Claude synthesizes and  │
                    │  presents to user        │
                    └──────────────────────────┘
```

---

## System Boundaries and Responsibilities

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     CLAUDE CODE (Main Process)                          │
│  Boundary: Single process, orchestrates everything                     │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                         │
│  RESPONSIBILITIES:                                                      │
│  ✓ User interaction                                                    │
│  ✓ Decision making (which agents, when, how)                           │
│  ✓ Calling claude-flow CLI for advice (via Bash)                       │
│  ✓ Spawning agents (via Task tool)                                     │
│  ✓ Synthesizing agent results                                          │
│  ✓ File operations (Read, Write, Edit, Glob, Grep)                     │
│  ✓ Git operations                                                       │
│  ✓ Final user response                                                 │
│                                                                         │
│  TOOLS AVAILABLE:                                                       │
│  - Task tool (spawn agents with API calls)                             │
│  - Bash (call external commands including claude-flow CLI)             │
│  - Read/Write/Edit (file operations)                                   │
│  - Glob/Grep (search operations)                                       │
│  - TodoWrite (internal task tracking)                                  │
│                                                                         │
└─────────────────────────────────────────────────────────────────────────┘
              │                                     │
              │ Bash call                           │ Task call
              │ (advisory)                          │ (execution)
              v                                     v
┌──────────────────────────┐           ┌──────────────────────────┐
│  CLAUDE-FLOW CLI         │           │  .claude/agents/*.md     │
│  (Separate Node.js)      │           │  (Agent Definitions)     │
│  Boundary: Advisory only │           │  Boundary: Static files  │
├──────────────────────────┤           ├──────────────────────────┤
│                          │           │                          │
│  RESPONSIBILITIES:       │           │  RESPONSIBILITIES:       │
│  ✓ Routing advice        │           │  ✓ Define agent roles    │
│  ✓ Complexity scoring    │           │  ✓ Specify capabilities  │
│  ✓ Model recommendation  │           │  ✓ Provide examples      │
│  ✓ Memory operations     │           │  ✓ Coordination patterns │
│  ✓ Pattern search        │           │  ✓ Single source of      │
│  ✓ Coordination strategy │           │    truth for agents      │
│  ✓ Hooks execution       │           │                          │
│  ✓ Background workers    │           │  FORMATS:                │
│                          │           │  - Markdown files        │
│  OUTPUTS:                │           │  - YAML frontmatter      │
│  - JSON (structured)     │           │  - Natural language      │
│  - Exit codes            │           │    instructions          │
│  - Log messages          │           │                          │
│                          │           │  READ BY:                │
│  DOES NOT:               │           │  - Task tool             │
│  ✗ Make API calls        │           │  - Claude (via Read)     │
│  ✗ Spawn agents          │           │  - Documentation tools   │
│  ✗ Execute code          │           │                          │
│  ✗ Modify files          │           │                          │
│                          │           │                          │
└──────────────────────────┘           └──────────────────────────┘
```

---

## Data Flow Diagram

### JSON Recommendation Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│  1. ROUTING ADVICE REQUEST                                              │
└─────────────────────────────────────────────────────────────────────────┘

    Claude Code (Bash):
    ┌──────────────────────────────────────────────────────────────┐
    │ npx @claude-flow/cli@latest hooks pre-task \                 │
    │   --description "Implement user authentication"              │
    └──────────────────────────────────────────────────────────────┘
                            │
                            v
    Claude-Flow CLI (Node.js process):
    ┌──────────────────────────────────────────────────────────────┐
    │ 1. Parse task description                                    │
    │ 2. Search memory for similar patterns                        │
    │ 3. Calculate complexity score (1-11)                         │
    │ 4. Recommend agents based on complexity                      │
    │ 5. Recommend model (haiku/sonnet/opus)                       │
    │ 6. Suggest coordination strategy                             │
    │ 7. Return JSON to stdout                                     │
    └──────────────────────────────────────────────────────────────┘
                            │
                            v
┌─────────────────────────────────────────────────────────────────────────┐
│  2. JSON RESPONSE (captured by Claude Code via Bash)                   │
└─────────────────────────────────────────────────────────────────────────┘

    {
      "routing": {
        "task_id": "task_abc123",
        "complexity_score": 7,
        "recommended_agents": [
          {
            "type": "security-architect",
            "role": "Design authentication architecture",
            "priority": 1
          },
          {
            "type": "coder",
            "role": "Implement authentication logic",
            "priority": 2
          },
          {
            "type": "tester",
            "role": "Write authentication tests",
            "priority": 3
          }
        ],
        "topology": "hierarchical",
        "max_agents": 8,
        "strategy": "specialized",
        "model_recommendation": "sonnet",
        "reasoning": "Security-critical feature requires architecture design"
      },
      "memory": {
        "related_patterns": [
          {
            "key": "pattern-jwt-auth",
            "description": "JWT authentication with refresh tokens",
            "namespace": "patterns",
            "relevance": 0.92
          }
        ],
        "past_solutions": [
          {
            "task": "OAuth integration",
            "approach": "Middleware-based auth flow",
            "namespace": "solutions"
          }
        ]
      },
      "coordination": {
        "suggested_sequence": [
          "security-architect → coder → tester",
          "reviewer (parallel with coder/tester)"
        ],
        "dependencies": {
          "coder": ["security-architect"],
          "tester": ["coder"]
        }
      },
      "intelligence": {
        "neural_prediction": "High success probability with this team",
        "learned_optimizations": ["Use middleware pattern", "Centralized error handling"]
      }
    }
                            │
                            v
┌─────────────────────────────────────────────────────────────────────────┐
│  3. CLAUDE DECISION (reads JSON, makes execution plan)                 │
└─────────────────────────────────────────────────────────────────────────┘

    Claude Code Decision Engine:
    ┌──────────────────────────────────────────────────────────────┐
    │ 1. Parse JSON recommendation                                 │
    │ 2. Decide: complexity 7 → multi-agent needed                 │
    │ 3. Extract: Use sonnet model                                 │
    │ 4. Plan: Spawn 3 agents (security-architect, coder, tester)  │
    │ 5. Prepare: Task tool calls with agent types                 │
    │ 6. Execute: Spawn all in ONE message (parallel)              │
    └──────────────────────────────────────────────────────────────┘
                            │
                            v
┌─────────────────────────────────────────────────────────────────────────┐
│  4. TASK TOOL EXECUTION (spawns agents with agent definitions)         │
└─────────────────────────────────────────────────────────────────────────┘

    For each agent, Task tool:
    ┌──────────────────────────────────────────────────────────────┐
    │ 1. Look up: .claude/agents/{type}.md                         │
    │ 2. Read: Full agent definition file                          │
    │ 3. Extract: Role, responsibilities, patterns                 │
    │ 4. Combine:                                                  │
    │    - Agent definition                                        │
    │    - User's task description                                 │
    │    - Memory patterns from claude-flow                        │
    │ 5. Inject: Combined prompt into NEW Claude instance          │
    │ 6. Call: Anthropic API with injected prompt                  │
    │ 7. Return: Agent's response to orchestrator                  │
    └──────────────────────────────────────────────────────────────┘
```

### Agent Definition Flow

```
┌─────────────────────────────────────────────────────────────────────────┐
│  AGENT DEFINITION FILE (.claude/agents/development/coder.md)           │
└─────────────────────────────────────────────────────────────────────────┘

    ---
    name: Code Implementation Agent
    type: coder
    category: development
    complexity_range: [3, 9]
    model_preference: sonnet
    ---

    # Code Implementation Agent

    You are a senior software engineer specialized in writing clean,
    maintainable code following best practices.

    ## Core Responsibilities
    1. Code Implementation
    2. API Design
    3. Refactoring
    4. Optimization
    5. Error Handling

    ## Coordination Patterns
    - Report status via memory: mcp__claude-flow__memory_usage
    - Share decisions via coordination namespace
    - Check dependencies before implementing

    ## Example Workflows
    [detailed examples...]
                            │
                            │ Read by Task tool
                            v
┌─────────────────────────────────────────────────────────────────────────┐
│  TASK TOOL PROMPT INJECTION                                             │
└─────────────────────────────────────────────────────────────────────────┘

    Combined Prompt =
    ┌──────────────────────────────────────────────────────────────┐
    │ [SECTION 1: Agent Definition from .md file]                  │
    │                                                              │
    │ You are a Code Implementation Agent.                         │
    │ Your role: Write clean, maintainable code...                 │
    │ Your responsibilities: 1. Code Implementation...             │
    │ Coordination: Report via memory...                           │
    │                                                              │
    ├──────────────────────────────────────────────────────────────┤
    │ [SECTION 2: Task-Specific Prompt from User]                 │
    │                                                              │
    │ Task: Implement JWT authentication middleware                │
    │ Requirements:                                                │
    │ - Express.js middleware                                      │
    │ - Verify JWT tokens                                          │
    │ - Handle token refresh                                       │
    │ - Error handling for expired tokens                          │
    │                                                              │
    ├──────────────────────────────────────────────────────────────┤
    │ [SECTION 3: Memory Context from Claude-Flow]                │
    │                                                              │
    │ Related patterns from memory:                                │
    │ - JWT refresh token pattern (middleware-based)               │
    │ - Centralized auth error handling                            │
    │                                                              │
    │ Past solutions:                                              │
    │ - OAuth integration used similar middleware pattern          │
    │                                                              │
    ├──────────────────────────────────────────────────────────────┤
    │ [SECTION 4: Coordination Instructions]                      │
    │                                                              │
    │ After implementation:                                        │
    │ - Store implementation decisions in coordination memory     │
    │ - Report completion status                                   │
    │ - Signal dependencies (tester can now run)                   │
    └──────────────────────────────────────────────────────────────┘
                            │
                            │ Sent to Anthropic API
                            v
┌─────────────────────────────────────────────────────────────────────────┐
│  SPAWNED AGENT EXECUTION (NEW Claude instance)                         │
└─────────────────────────────────────────────────────────────────────────┘

    Agent receives full context and executes:
    ┌──────────────────────────────────────────────────────────────┐
    │ 1. Read combined prompt                                      │
    │ 2. Understand role (from agent definition)                   │
    │ 3. Understand task (from user prompt)                        │
    │ 4. Leverage memory patterns (from claude-flow)               │
    │ 5. Implement solution                                        │
    │ 6. Store decisions in memory (coordination)                  │
    │ 7. Return results to orchestrator                            │
    └──────────────────────────────────────────────────────────────┘
```

---

## Component Details

### 1. Claude Code (Orchestrator)

**Process Type**: Main Claude instance receiving user input

**Key Functions**:
- User interaction and conversation management
- Decision making based on task complexity
- Calling claude-flow CLI for advisory data
- Spawning agents via Task tool
- Synthesizing multi-agent results
- File and git operations

**Available Tools**:
```
Task        → Spawn agents with full context
Bash        → Execute commands (including claude-flow CLI)
Read        → Read files (including agent definitions)
Write       → Create new files
Edit        → Modify existing files
Glob        → Find files by pattern
Grep        → Search file contents
TodoWrite   → Internal task tracking
WebSearch   → Search the web
WebFetch    → Fetch web content
```

**Does NOT**:
- Directly manage memory (delegates to claude-flow)
- Define agent capabilities (reads from .claude/agents/)
- Handle background workers (delegates to claude-flow daemon)

---

### 2. Claude-Flow CLI (Advisory Service)

**Process Type**: Separate Node.js process invoked via npx

**Invocation Pattern**:
```bash
# Via Bash tool from Claude Code
npx @claude-flow/cli@latest <command> [options]
```

**Key Commands**:
```
hooks pre-task    → Get routing advice before task
hooks post-task   → Record task completion for learning
memory store      → Store patterns/solutions
memory search     → Semantic search in memory
memory retrieve   → Get specific memory entry
swarm init        → Initialize coordination strategy
agent spawn       → Register agent (coordination only)
```

**Output Format**: JSON to stdout (captured by Bash tool)

**Responsibilities**:
- Calculate task complexity (1-11 scale)
- Recommend agents based on task type
- Recommend model (haiku/sonnet/opus) via ADR-026 routing
- Search memory for related patterns
- Coordinate multi-agent strategy
- Execute hooks (pre-task, post-task, etc.)
- Manage background workers (via daemon)

**Does NOT**:
- Make Anthropic API calls
- Spawn actual agent instances
- Execute code or modify files
- Make final decisions (only advises)

---

### 3. Agent Definition Files (.claude/agents/*.md)

**Location**: `.claude/agents/{category}/{agent-type}.md`

**Format**: Markdown with YAML frontmatter

**Structure**:
```markdown
---
name: Agent Name
type: agent-type
category: development|architecture|testing|etc
complexity_range: [min, max]
model_preference: haiku|sonnet|opus
---

# Agent Name

[Role description in natural language]

## Core Responsibilities
[List of responsibilities]

## Coordination Patterns
[How to coordinate with other agents]

## MCP Tool Integration
[Which MCP tools to use and how]

## Example Workflows
[Step-by-step examples]
```

**60+ Available Agents**:
- **Development**: coder, reviewer, tester, debugger
- **Architecture**: system-architect, security-architect, performance-engineer
- **Specialized**: api-docs, mobile-dev, ml-developer, cicd-engineer
- **Swarm**: hierarchical-coordinator, mesh-coordinator
- **GitHub**: pr-manager, issue-tracker, release-manager
- **SPARC**: sparc-coord, specification, pseudocode, architecture, refinement
- [See full list in CLAUDE.md]

**Read By**:
- Task tool (during agent spawn)
- Claude Code (when researching agent capabilities)
- Documentation generators

---

### 4. Task Tool (Agent Executor)

**Process Type**: Built-in Claude Code tool

**Function**: Spawn NEW Claude instances with injected prompts

**Execution Flow**:
```
1. Receive Task() call with:
   - prompt (user's task description)
   - subagent_type (agent type, e.g., "coder")
   - model (haiku/sonnet/opus)
   - run_in_background (true for parallel)

2. Locate agent definition:
   → Search .claude/agents/ for {subagent_type}.md
   → Example: subagent_type="coder" → .claude/agents/development/coder.md

3. Read agent definition:
   → Extract YAML frontmatter (metadata)
   → Extract markdown body (role, responsibilities, examples)

4. Construct combined prompt:
   ┌─────────────────────────────────────┐
   │ Agent definition (from .md file)    │
   │ +                                   │
   │ User's task prompt (from Task call) │
   │ +                                   │
   │ Memory context (optional)           │
   └─────────────────────────────────────┘

5. Make Anthropic API call:
   → Use specified model (haiku/sonnet/opus)
   → Send combined prompt
   → Receive agent's response

6. Return result:
   → If run_in_background=false: return immediately
   → If run_in_background=true: return task ID, notify when done
```

**Key Parameters**:
```javascript
Task({
  prompt: string,              // Task description
  subagent_type: string,       // Agent type (maps to .md file)
  model: string,               // "haiku" | "sonnet" | "opus"
  description: string,         // Optional task description
  run_in_background: boolean   // true = parallel, false = sequential
})
```

---

## Integration Points

### Integration Point 1: Routing Advice

```
┌──────────────────┐
│ Claude Code      │
│                  │
│ User: "Fix bug"  │
└────────┬─────────┘
         │
         │ Bash("npx @claude-flow/cli hooks pre-task --description 'Fix bug'")
         v
┌──────────────────┐
│ Claude-Flow CLI  │
│                  │
│ Analyze task     │
│ Complexity: 3    │
│ Agents: [coder,  │
│         tester]  │
│ Model: haiku     │
└────────┬─────────┘
         │
         │ JSON output (stdout)
         v
┌──────────────────┐
│ Claude Code      │
│                  │
│ Parse JSON       │
│ Decision: Use    │
│ haiku model,     │
│ spawn coder +    │
│ tester agents    │
└──────────────────┘
```

**Data Format**:
```json
{
  "routing": {
    "complexity_score": 3,
    "recommended_agents": ["coder", "tester"],
    "model_recommendation": "haiku",
    "topology": "hierarchical"
  }
}
```

---

### Integration Point 2: Memory Operations

```
┌──────────────────┐
│ Claude Code      │
│                  │
│ Need: Find auth  │
│ patterns         │
└────────┬─────────┘
         │
         │ Bash("npx @claude-flow/cli memory search --query 'authentication'")
         v
┌──────────────────┐
│ Claude-Flow CLI  │
│                  │
│ Vector search in │
│ AgentDB (HNSW)   │
│ Return top 5     │
│ matches          │
└────────┬─────────┘
         │
         │ JSON output (pattern keys + descriptions)
         v
┌──────────────────┐
│ Claude Code      │
│                  │
│ Parse results    │
│ Include in agent │
│ context          │
└──────────────────┘
```

**Data Format**:
```json
{
  "results": [
    {
      "key": "pattern-jwt-auth",
      "namespace": "patterns",
      "value": "JWT authentication with refresh tokens",
      "relevance": 0.92,
      "created": "2026-01-15T10:30:00Z"
    }
  ]
}
```

---

### Integration Point 3: Agent Spawning

```
┌──────────────────┐
│ Claude Code      │
│                  │
│ Task({           │
│   subagent_type: │
│   "coder",       │
│   prompt: "...", │
│   model: "sonnet"│
│ })               │
└────────┬─────────┘
         │
         │ Task tool locates .claude/agents/development/coder.md
         v
┌──────────────────┐
│ .claude/agents/  │
│ coder.md         │
│                  │
│ Read full file   │
│ Extract:         │
│ - Role           │
│ - Responsibilities│
│ - Examples       │
└────────┬─────────┘
         │
         │ Task tool combines: agent def + user prompt + memory
         v
┌──────────────────┐
│ Anthropic API    │
│                  │
│ POST /messages   │
│ model: sonnet    │
│ prompt: [full]   │
└────────┬─────────┘
         │
         │ Agent executes and returns result
         v
┌──────────────────┐
│ Claude Code      │
│                  │
│ Receive result   │
│ Synthesize       │
│ Present to user  │
└──────────────────┘
```

---

## Key Insights

### 1. Clear Separation of Concerns

| System | Role | Analogy |
|--------|------|---------|
| **Claude Code** | Decision maker and executor | CEO (makes final decisions, coordinates work) |
| **Claude-Flow CLI** | Expert advisor | CFO/CTO (provides recommendations, data) |
| **Agent Definitions** | Knowledge base | Employee handbook (defines roles) |
| **Task Tool** | Hiring and management | HR (recruits right people for jobs) |

### 2. Single Source of Truth

**Agent capabilities are defined ONCE** in `.claude/agents/*.md` files:
- Task tool reads these files
- Claude Code reads these files
- Documentation tools read these files
- No duplication, no drift

### 3. Advisory vs Execution

**Claude-Flow CLI**:
- ✓ Provides advice (routing, memory, coordination)
- ✓ Returns JSON recommendations
- ✗ Does NOT spawn agents
- ✗ Does NOT make API calls
- ✗ Does NOT make final decisions

**Claude Code Task Tool**:
- ✓ Makes final execution decisions
- ✓ Spawns actual agent instances
- ✓ Makes Anthropic API calls
- ✓ Injects prompts with full context

### 4. Parallel Execution

All agents spawn in **ONE message** using `run_in_background: true`:

```javascript
// CORRECT: All agents spawn in parallel (ONE message)
Task({ subagent_type: "researcher", run_in_background: true })
Task({ subagent_type: "coder", run_in_background: true })
Task({ subagent_type: "tester", run_in_background: true })

// Tell user and STOP - let agents work

// INCORRECT: Spawning sequentially
Task({ subagent_type: "researcher" })  // Wait for response
// ... later ...
Task({ subagent_type: "coder" })       // Then spawn next
```

### 5. Model Routing (ADR-026)

**3-Tier Routing System**:

| Tier | Handler | Cost | Speed | Use Cases |
|------|---------|------|-------|-----------|
| **1** | Agent Booster | $0 | <1ms | Simple transforms (var→const, add-types) |
| **2** | Haiku | $0.0002 | ~500ms | Bug fixes, simple features |
| **3** | Sonnet/Opus | $0.003-$0.015 | 2-5s | Architecture, security, complex tasks |

**Flow**:
```
Claude-Flow CLI calculates tier → Recommends model → Claude Code uses recommendation
```

### 6. Memory Integration

**Memory operations flow through Claude-Flow**:
- `memory store` → Store patterns after successful tasks
- `memory search` → Find related patterns before starting
- `memory retrieve` → Get specific pattern by key

**Agents can also store/retrieve**:
- Via MCP tools: `mcp__claude-flow__memory_usage`
- Coordination namespace for cross-agent communication

### 7. Swarm Orchestration Protocol

**Initialization** (via Claude-Flow):
```bash
npx @claude-flow/cli swarm init --topology hierarchical --max-agents 8
```

**Execution** (via Claude Code Task tool):
```javascript
// Claude Code spawns agents based on swarm strategy
Task({ ... })  // Agent 1
Task({ ... })  // Agent 2
Task({ ... })  // Agent 3
```

**The pattern**: CLI coordinates strategy, Task tool executes agents.

### 8. Anti-Patterns to Avoid

❌ **WRONG**: Claude-Flow spawning agents
```bash
# This does NOT spawn executable agents
npx @claude-flow/cli agent spawn -t coder
# ^ Only registers coordination, no API call
```

✅ **CORRECT**: Task tool spawning agents
```javascript
// This spawns REAL executable agents
Task({ subagent_type: "coder", ... })
```

❌ **WRONG**: Continuous status polling
```javascript
// Don't do this after spawning
while (!done) {
  Bash("npx @claude-flow/cli swarm status")
}
```

✅ **CORRECT**: Spawn and wait pattern
```javascript
// Spawn all agents
Task({ ... })
Task({ ... })
// Tell user, then STOP
// Let agents work and return naturally
```

---

## Conclusion

The Claude-Flow to Claude Code integration follows a **clear advisory-execution separation**:

1. **User** sends prompt to **Claude Code**
2. **Claude Code** asks **Claude-Flow CLI** for routing advice
3. **Claude-Flow CLI** returns JSON recommendation (agents, model, strategy)
4. **Claude Code** decides and calls **Task tool**
5. **Task tool** reads agent definitions from **`.claude/agents/*.md`**
6. **Task tool** makes Anthropic API call with injected prompt
7. **Spawned agents** execute with full context and return results

**Key principle**: Claude-Flow CLI **coordinates**, Claude Code Task tool **executes**.

---

**References**:
- Main documentation: `/home/anak/dev/ss-automation/CLAUDE.md`
- Agent definitions: `/home/anak/dev/ss-automation/.claude/agents/`
- Command metadata: `/home/anak/dev/ss-automation/.claude/commands/metadata.yaml`
- ADR-026: Model routing specification
