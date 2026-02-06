# Claude-Flow Hive-Mind: Visual Mental Model

**Date**: 2026-01-29
**Session**: Live CLI demonstration

---

## Critical Finding: Metadata-Only Coordination

**Claude-flow does NOT spawn actual processes.** When you run `hive-mind spawn -n 3`, it creates **metadata records** in JSON files - no actual Claude instances, no child processes, no network connections.

```
┌─────────────────────────────────────────────────────────────────────┐
│  What Claude-Flow APPEARS to do        vs    What it ACTUALLY does  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌─────────┐                              .claude-flow/              │
│  │  Queen  │──spawns──▶ Workers?     →    └─ hive-mind/              │
│  └─────────┘                                  └─ state.json          │
│       │                                         {                    │
│       ▼                                           "workers": [       │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐             "worker-abc",     │
│  │Worker 1│  │Worker 2│  │Worker 3│              "worker-def",     │
│  └─────────┘  └─────────┘  └─────────┘             "worker-ghi"      │
│       ▲            ▲            ▲                ]                   │
│       │            │            │              }                     │
│  Real processes?  NO - just IDs in a JSON file                       │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Step-by-Step: What Happens When You Run Hive-Mind

### Step 1: Initialize Claude-Flow

```bash
$ cd /tmp/test-project
$ claude-flow init --minimal
```

**Creates directory structure:**
```
.claude-flow/
├── config.yaml       # Basic config (topology, memory, hooks)
├── agents/           # Empty - agents created on demand
├── data/             # Persistence directory
├── hooks/            # Empty hooks config
├── logs/             # Log files
├── sessions/         # Session tracking
└── workflows/        # Workflow definitions
```

**No processes started.** Just files created.

---

### Step 2: Initialize Hive-Mind

```bash
$ claude-flow hive-mind init -t hierarchical
```

**Creates:**
```
.claude-flow/hive-mind/state.json
```

**Contents:**
```json
{
  "initialized": true,
  "topology": "hierarchical-mesh",
  "workers": [],                      ← Empty array
  "consensus": {
    "pending": [],
    "history": []
  },
  "sharedMemory": {},
  "queen": {
    "agentId": "queen-1769685534261",
    "electedAt": "2026-01-29T11:18:54.261Z",
    "term": 1
  }
}
```

**Reality check:**
- `queen-1769685534261` is just a **string ID**, not a process
- No actual queen process running
- No network listener, no subprocess

---

### Step 3: Spawn Workers

```bash
$ claude-flow hive-mind spawn -n 3
```

**Updates two files:**

1. `.claude-flow/hive-mind/state.json` - adds worker IDs to array
2. `.claude-flow/agents.json` - creates agent metadata records

**agents.json after spawn:**
```json
{
  "agents": {
    "hive-worker-1769685923064-a4hs": {
      "agentId": "hive-worker-1769685923064-a4hs",
      "agentType": "worker",
      "status": "idle",           ← Just a string, not real status
      "health": 1,
      "taskCount": 0,
      "config": {
        "role": "worker",
        "hiveRole": "worker"
      },
      "createdAt": "2026-01-29T11:25:23.064Z",
      "domain": "hive-mind"
    },
    // ... more workers
  }
}
```

**Reality check:**
- `status: "idle"` - No process to be idle
- `health: 1` - No health check happening
- `taskCount: 0` - Correct, but trivially so

---

### Step 4: Create a Task

```bash
$ claude-flow task create -t implementation -d "Create hello.txt"
```

**Creates/updates:** `.claude-flow/tasks/store.json`

```json
{
  "tasks": {
    "task-1769686491286-mvmac5": {
      "taskId": "task-1769686491286-mvmac5",
      "type": "implementation",
      "description": "Create hello.txt with greeting",
      "priority": "normal",
      "status": "pending",        ← Just metadata
      "progress": 0,
      "assignedTo": [],
      "createdAt": "2026-01-29T11:34:51.286Z"
    }
  }
}
```

---

### Step 5: The Missing Link - Who Executes?

**Q: If workers are just JSON records, who does the work?**

**A: YOU DO.** Or more precisely:
- **Claude Code** (the CLI tool) reads the task metadata
- **Claude Code** spawns actual Claude instances via the Task tool
- The JSON files are **bookkeeping**, not orchestration

```
┌─────────────────────────────────────────────────────────────────────┐
│  The REAL execution model:                                           │
│                                                                      │
│  ┌─────────────────┐                                                 │
│  │   Claude Code   │ ─── reads ──▶ .claude-flow/*.json               │
│  │   (You/Human)   │                    │                            │
│  └────────┬────────┘                    │ metadata                   │
│           │                             ▼                            │
│           │ spawns               ┌─────────────┐                     │
│           │ (Task tool)          │ Task record │                     │
│           ▼                      │ Worker IDs  │                     │
│  ┌─────────────────┐             │ Status      │                     │
│  │  Claude Agent   │             └─────────────┘                     │
│  │  (Subprocess)   │                    ▲                            │
│  └────────┬────────┘                    │                            │
│           │                             │ updates                    │
│           │ actual work                 │                            │
│           ▼                      ┌─────────────┐                     │
│  ┌─────────────────┐             │ MCP Tools   │                     │
│  │   Files/Code    │ ◀───────────│ task_update │                     │
│  │   (Output)      │             │ memory_store│                     │
│  └─────────────────┘             └─────────────┘                     │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## The Claude Code + Claude-Flow Integration

When you run:
```bash
$ claude-flow hive-mind spawn --claude -o "Build a feature"
```

This is the ONE command that actually spawns a real Claude process:

```
┌─────────────────────────────────────────────────────────────────────┐
│  spawn --claude                                                      │
│                                                                      │
│  1. Creates metadata in .claude-flow/agents.json                     │
│  2. Generates a prompt with hive-mind context                        │
│  3. Launches: claude --prompt "<system prompt with MCP tools>"       │
│     ──────────────────────────────────────────────────────────────   │
│     This is the ONLY part that creates an actual process!            │
│  4. The spawned Claude has access to:                                │
│     - task_* MCP tools (to read/update tasks)                        │
│     - memory_* MCP tools (to share knowledge)                        │
│     - hive-mind_* MCP tools (to coordinate)                          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Coordination Model: File-Based Message Passing

When workers need to "coordinate", they:

1. **Read** from shared JSON files
2. **Write** updates back
3. **No locking** - race conditions possible

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Worker A   │     │  Worker B   │     │  Worker C   │
│  (Claude)   │     │  (Claude)   │     │  (Claude)   │
└──────┬──────┘     └──────┬──────┘     └──────┬──────┘
       │                   │                   │
       │ read/write        │ read/write        │ read/write
       ▼                   ▼                   ▼
┌─────────────────────────────────────────────────────┐
│           .claude-flow/hive-mind/state.json         │
│           .claude-flow/tasks/store.json             │
│           .claude-flow/memory/store.json            │
└─────────────────────────────────────────────────────┘
       ▲
       │ No atomicity
       │ No locking
       │ Race conditions possible
```

**Implicit Serialization**: The reason this "works" is that Claude Code's Task tool waits for each subagent to complete before returning. This provides natural serialization at the orchestrator level.

---

## Consensus: Voting, Not BFT

The "Byzantine consensus" is simple JSON voting:

```bash
$ claude-flow hive-mind consensus propose --topic "Should we use REST or GraphQL?"
```

**state.json update:**
```json
{
  "consensus": {
    "pending": [
      {
        "proposalId": "proposal-123",
        "topic": "Should we use REST or GraphQL?",
        "votes": []
      }
    ]
  }
}
```

**Voting:**
```bash
$ claude-flow hive-mind consensus vote --proposal proposal-123 --vote "GraphQL"
```

**No quorum enforcement.** No timeouts. No view changes. Just vote tallying.

---

## Visual Mental Model

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CLAUDE-FLOW MENTAL MODEL                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Layer 0: ACTUAL EXECUTION (Claude Code)                             │
│  ─────────────────────────────────────────                           │
│  ┌────────────────────────────────────────┐                          │
│  │  Claude Code CLI or Claude Instance    │                          │
│  │  - This is the ONLY thing that runs    │                          │
│  │  - Makes API calls to Claude API       │                          │
│  │  - Spawns subagents via Task tool      │                          │
│  └────────────────────────────────────────┘                          │
│              │                                                       │
│              │ reads/writes                                          │
│              ▼                                                       │
│  Layer 1: COORDINATION METADATA                                      │
│  ───────────────────────────────                                     │
│  ┌────────────────────────────────────────┐                          │
│  │  .claude-flow/                         │                          │
│  │    hive-mind/state.json  ← Queen/worker IDs, consensus            │
│  │    tasks/store.json      ← Task records                           │
│  │    agents.json           ← Agent metadata                         │
│  │    memory/store.json     ← Shared memory                          │
│  └────────────────────────────────────────┘                          │
│              │                                                       │
│              │ exposed via                                           │
│              ▼                                                       │
│  Layer 2: MCP TOOLS                                                  │
│  ──────────────────                                                  │
│  ┌────────────────────────────────────────┐                          │
│  │  hive-mind_*, task_*, memory_*         │                          │
│  │  - Read/write to JSON files            │                          │
│  │  - No process control                  │                          │
│  │  - No networking                       │                          │
│  └────────────────────────────────────────┘                          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Key Takeaways

| Concept | What You Might Think | What It Actually Is |
|---------|---------------------|---------------------|
| **Queen** | Process coordinating workers | String ID in JSON |
| **Workers** | Spawned processes | Metadata records |
| **Spawning** | Creating processes | Adding to JSON array |
| **Task Assignment** | Message passing | Updating assignedTo field |
| **Consensus** | BFT protocol | JSON array of votes |
| **Load Balancing** | CPU/memory measurement | Counter that increments |
| **Neural Learning** | Weight updates | Pattern storage |
| **Coordination** | Network protocol | File read/write |

---

## When Claude-Flow IS Useful

Despite being metadata-only, claude-flow provides value for:

1. **State Persistence**: Tracking what work has been done across sessions
2. **Pattern Storage**: Remembering successful approaches
3. **Task Registry**: Central place to see all tasks
4. **Coordination Protocol**: Agreed-upon format for multi-agent work

The key is understanding that **YOU** (or Claude Code) are the orchestrator. Claude-flow is the **shared blackboard**, not the **execution engine**.

---

## Integration with Agent Kernel

This understanding clarifies the hybrid strategy:

```
┌─────────────────────────────────────────────────────────────────────┐
│  Agent Kernel (Orchestrator)                                         │
│  ─────────────────────────────                                       │
│  - Runs /step, evaluates gradient                                    │
│  - ACTUALLY spawns subagents (via Claude Code Task tool)             │
│  - Can revise specs based on subagent feedback                       │
│                                                                      │
│           │ uses                                                     │
│           ▼                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐ │
│  │  Claude-Flow (Shared Blackboard)                                │ │
│  │  ─────────────────────────────────                              │ │
│  │  - Tracks tasks and their status                                │ │
│  │  - Stores patterns for reuse                                    │ │
│  │  - Records agent metadata                                       │ │
│  │  - Provides MCP tools for reading/updating state                │ │
│  └─────────────────────────────────────────────────────────────────┘ │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

**Agent Kernel = Brain** (decides what to do, spawns workers)
**Claude-Flow = Notebook** (writes down what happened, shares notes)

---

## Live Demo Evidence

From actual CLI runs in `/tmp/claude-flow-test`:

```bash
# 1. Init creates files, no processes
$ claude-flow init --minimal
→ Created 12 directories, 14 files

# 2. Hive-mind init creates state.json
$ claude-flow hive-mind init -t hierarchical
→ Hive ID: hive-1769685534261-trp12j
→ Queen ID: queen-1769685534261  (just a string!)

# 3. Spawn adds to JSON, no processes
$ claude-flow hive-mind spawn -n 3
→ 3 agents added to agents.json
→ No ps -aux showing new processes

# 4. Task create is metadata only
$ claude-flow task create -t implementation -d "Create hello.txt"
→ Task ID in tasks/store.json
→ File does NOT exist

# 5. No one does the work unless you spawn --claude
$ ls hello.txt
→ No such file
```

**The work only happens when Claude Code actually runs code.**

---

*Document created: 2026-01-29*
*Evidence: Live CLI execution in /tmp/claude-flow-test*
