---
title: File-Based Task Manager for Agent Kernel
focus: workflow
date: 2026-01-17
status: draft
tags: [task-management, agent-kernel, persistence, gtd, productivity]
related_exploration: .claude/explorations/2026-01-17-task-manager-for-agent-kernel.md
---

# Workflow Specification: File-Based Task Manager for Agent Kernel

## Goal

**What does this workflow accomplish?**

Create a `/task-manager` command that enables Claude to:
1. **Persist tasks** across sessions (survive context window reset)
2. **Manage priority** using Eisenhower-inspired P0-P3 framework
3. **Track rich states** (proposed, ready, in_progress, blocked, deferred, done)
4. **Capture context** (why, blockers, dependencies) for fast session resumption
5. **Integrate with Agent Kernel** (specs, invariants, thinking tuple)

**Problem Solved**: Current `TodoWrite` tool is session-scoped with limited states (pending/in_progress/completed), no persistence, no context capture, and no priority framework.

---

## Command Structure

### Subcommands Overview

```bash
# ─────────────────────────────────────────────────────────────
# CRUD Operations
# ─────────────────────────────────────────────────────────────
/task-manager add "title" [options]    # Create new task
/task-manager edit "title" [options]   # Modify existing task
/task-manager drop "title"             # Remove task entirely

# ─────────────────────────────────────────────────────────────
# State Transitions
# ─────────────────────────────────────────────────────────────
/task-manager start "title"            # → in_progress
/task-manager block "title" --reason   # → blocked
/task-manager unblock "title"          # → in_progress (from blocked)
/task-manager defer "title" [--until]  # → deferred
/task-manager done "title"             # → done

# ─────────────────────────────────────────────────────────────
# Querying
# ─────────────────────────────────────────────────────────────
/task-manager list [filters]           # List tasks with filters
/task-manager next                     # Get recommended next task
/task-manager status                   # Summary dashboard
/task-manager show "title"             # Show single task details

# ─────────────────────────────────────────────────────────────
# Session Management
# ─────────────────────────────────────────────────────────────
/task-manager load                     # Load tasks into context
/task-manager snapshot                 # Save session checkpoint
/task-manager sync                     # Sync with TodoWrite display

# ─────────────────────────────────────────────────────────────
# Review Workflows
# ─────────────────────────────────────────────────────────────
/task-manager review                   # Interactive review workflow
/task-manager cleanup                  # Archive done tasks, prune stale
```

---

## Detailed Subcommand Specifications

### `/task-manager add`

**Purpose**: Create a new task with context and priority.

**Syntax**:
```bash
/task-manager add "title" \
  [--priority=P0|P1|P2|P3] \
  [--project=name] \
  [--context="why this task matters"] \
  [--spec=path/to/spec] \
  [--depends-on="other task title"] \
  [--status=proposed|ready]
```

**Defaults**:
- `priority`: P2 (tactical)
- `status`: ready
- `project`: none
- `context`: empty (but encouraged)

**Example**:
```bash
/task-manager add "Implement backtester REST API" \
  --priority=P1 \
  --project=backtester \
  --context="Users need to run backtests from Telegram Mini App" \
  --spec=.claude/specs/backtester/
```

**Behavior**:
1. Generate unique ID: `task-{YYYYMMDD}-{seq}`
2. Validate priority is P0-P3
3. Validate depends-on task exists (if specified)
4. Create task entry in `.claude/tasks/tasks.yaml`
5. Display confirmation with task ID

**Validation**:
- Title must be non-empty, max 200 chars
- Priority must be P0, P1, P2, or P3
- Spec path must exist (if specified)
- Depends-on task must exist (if specified)

---

### `/task-manager start`

**Purpose**: Transition task to `in_progress` state.

**Syntax**:
```bash
/task-manager start "title"
```

**Behavior**:
1. Find task by title (exact or fuzzy match)
2. Validate current state allows transition (ready, blocked → in_progress)
3. Check WIP limit (recommend max 2 in_progress)
4. Update state to `in_progress`
5. Record transition in history
6. Sync with TodoWrite for display

**State Transition**:
```
ready    → in_progress  ✅
blocked  → in_progress  ✅ (implies unblock)
proposed → in_progress  ❌ (must go through ready first)
deferred → in_progress  ❌ (must undefer first)
done     → in_progress  ❌ (cannot restart done task)
```

**WIP Limit Warning**:
```
⚠️ You already have 2 tasks in progress:
  - "Implement backtester API" (P1, started 2h ago)
  - "Fix edge case in parser" (P2, started 30m ago)

Consider completing one before starting another.
Proceed anyway? (yes/no)
```

---

### `/task-manager block`

**Purpose**: Mark task as blocked with reason.

**Syntax**:
```bash
/task-manager block "title" --reason="why blocked" [--waiting-for="person/event"]
```

**Behavior**:
1. Find task by title
2. Validate current state is `in_progress`
3. Update state to `blocked`
4. Record blocker reason and waiting-for
5. Record transition in history

**Example**:
```bash
/task-manager block "Implement backtester API" \
  --reason="Need API design approval" \
  --waiting-for="Architecture review meeting"
```

**Blocker Tracking**:
```yaml
blockers:
  - reason: "Need API design approval"
    waiting_for: "Architecture review meeting"
    since: 2026-01-17T14:00:00Z
    resolved: null
```

---

### `/task-manager defer`

**Purpose**: Postpone task for future consideration.

**Syntax**:
```bash
/task-manager defer "title" [--until="condition or date"] [--reason="why deferring"]
```

**Behavior**:
1. Find task by title
2. Update state to `deferred`
3. Record deferral condition/date
4. Move to "someday/maybe" consideration
5. Record transition in history

**Example**:
```bash
/task-manager defer "Optimize database queries" \
  --until="after backtester launch" \
  --reason="Low priority until core features done"
```

**Deferral Types**:
- **Date-based**: `--until="2026-02-01"` (check on this date)
- **Condition-based**: `--until="after backtester launch"` (check when condition met)
- **Indefinite**: No until (someday/maybe list)

---

### `/task-manager done`

**Purpose**: Mark task as completed.

**Syntax**:
```bash
/task-manager done "title" [--notes="completion notes"]
```

**Behavior**:
1. Find task by title
2. Update state to `done`
3. Record completion timestamp and notes
4. Optionally auto-journal: `/journal pattern "Completed: {title}"`
5. Check for dependent tasks to unblock
6. Remove from TodoWrite display

**Auto-Journal Integration**:
```
Task "Implement backtester API" marked as done.

Would you like to journal this completion?
  /journal pattern "Completed backtester API implementation"
```

---

### `/task-manager list`

**Purpose**: Query and display tasks with filters.

**Syntax**:
```bash
/task-manager list \
  [--status=ready,in_progress,blocked] \
  [--priority=P0,P1] \
  [--project=name] \
  [--all]
```

**Default** (no filters): Show ready + in_progress + blocked (active tasks)

**Output Format**:
```
📋 ACTIVE TASKS (5 total)

🔴 P0 - Crisis
  (none)

🟠 P1 - Strategic
  [in_progress] Implement backtester API
                Project: backtester | Started: 2h ago
                Context: Users need to run backtests from TMA

  [blocked] Design database schema
            Project: backtester | Blocked: 1d ago
            Blocker: Waiting for data model review

🟡 P2 - Tactical
  [ready] Fix edge case in parser
          Project: core | Created: 3d ago

  [ready] Add input validation
          Project: backtester | Created: 1d ago

🟢 P3 - Backlog
  [ready] Refactor logging module
          Project: core | Created: 1w ago

─────────────────────────────────────────
Deferred: 3 | Done (recent): 7 | Total: 15
Use `/task-manager list --all` to see all tasks
```

---

### `/task-manager next`

**Purpose**: Recommend the next task to work on.

**Syntax**:
```bash
/task-manager next [--context=focus-area]
```

**Selection Algorithm**:
1. Filter to `ready` or `blocked` (check if unblockable) tasks
2. Sort by:
   - Priority (P0 > P1 > P2 > P3)
   - Age within priority (older first, but not stale)
   - Dependencies satisfied
3. Consider current WIP (don't recommend if at limit)
4. Return top recommendation with rationale

**Output**:
```
🎯 RECOMMENDED NEXT TASK

"Fix edge case in parser" (P2, ready)
  Project: core
  Created: 3d ago
  Context: Rare edge case affecting 0.1% of requests

Why this task?
  - Highest priority ready task
  - No blockers
  - No dependencies
  - You have capacity (1/2 WIP slots used)

Actions:
  /task-manager start "Fix edge case in parser"
  /task-manager show "Fix edge case in parser"  # See details
  /task-manager next --skip                      # See alternative
```

---

### `/task-manager status`

**Purpose**: Dashboard summary of all tasks.

**Syntax**:
```bash
/task-manager status
```

**Output**:
```
📊 TASK MANAGER STATUS

┌─────────────────────────────────────────────────────────────┐
│ ACTIVE WORK                                                 │
├─────────────────────────────────────────────────────────────┤
│ In Progress: 1/2 (WIP limit)                                │
│   • Implement backtester API (P1, 2h)                       │
│                                                             │
│ Blocked: 1                                                  │
│   • Design database schema (waiting: data model review)     │
│                                                             │
│ Ready: 3 (P1: 0, P2: 2, P3: 1)                              │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ BACKLOG                                                     │
├─────────────────────────────────────────────────────────────┤
│ Proposed: 2                                                 │
│ Deferred: 3 (1 has review date)                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ VELOCITY (Last 7 days)                                      │
├─────────────────────────────────────────────────────────────┤
│ Completed: 7 tasks                                          │
│ Avg time in progress: 4.2h                                  │
│ Blocked time: 18% of active time                            │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│ HEALTH INDICATORS                                           │
├─────────────────────────────────────────────────────────────┤
│ ✅ WIP under limit (1/2)                                    │
│ ⚠️ 1 task blocked > 24h (Design database schema)            │
│ ✅ No stale tasks (> 2 weeks without progress)              │
│ ✅ All P0 tasks addressed                                   │
└─────────────────────────────────────────────────────────────┘

Quick Actions:
  /task-manager next              # Get recommendation
  /task-manager list --blocked    # See blocked tasks
  /task-manager review            # Start review workflow
```

---

### `/task-manager load`

**Purpose**: Load tasks into Claude's context at session start.

**Syntax**:
```bash
/task-manager load [--full|--summary]
```

**Behavior**:
1. Read `.claude/tasks/tasks.yaml`
2. Generate context-efficient summary
3. Prioritize P0-P1 tasks (full details)
4. Summarize P2-P3 tasks (titles only)
5. Highlight blocked tasks and their blockers
6. Sync active tasks to TodoWrite

**Output** (summary mode, default):
```
📥 LOADED TASK CONTEXT

Active Tasks (5):
  🔴 P1: Implement backtester API [in_progress, 2h]
  🔴 P1: Design database schema [blocked: data model review]
  🟡 P2: Fix edge case in parser [ready]
  🟡 P2: Add input validation [ready]
  🟢 P3: Refactor logging module [ready]

Deferred (3): Optimize queries, Add caching, Refactor auth

Context loaded. Use `/task-manager show "title"` for details.
```

**Full mode** (`--full`): Load complete task details including context, history.

---

### `/task-manager review`

**Purpose**: Interactive review workflow (GTD-inspired weekly review).

**Syntax**:
```bash
/task-manager review
```

**Workflow Steps**:

```
🔄 TASK REVIEW WORKFLOW

Step 1/5: INBOX PROCESSING
─────────────────────────────────────────
Review 2 proposed tasks:

  1. "Investigate memory leak" (proposed 3d ago)
     → What's the next action?
     Options: [ready] [defer] [drop] [need-info]

  2. "Add dark mode support" (proposed 1w ago)
     → What's the next action?
     Options: [ready] [defer] [drop] [need-info]

─────────────────────────────────────────
Step 2/5: BLOCKED TASKS
─────────────────────────────────────────
Review 1 blocked task:

  1. "Design database schema"
     Blocked: 2d (waiting for data model review)
     → Still blocked? [yes] [unblock] [defer] [drop]

─────────────────────────────────────────
Step 3/5: STALE TASKS
─────────────────────────────────────────
Review 1 task with no progress > 1 week:

  1. "Refactor logging module" (P3, ready, created 2w ago)
     → What to do? [keep] [defer] [drop] [reprioritize]

─────────────────────────────────────────
Step 4/5: DEFERRED TASKS
─────────────────────────────────────────
Review 1 deferred task with review date:

  1. "Optimize database queries"
     Deferred until: "after backtester launch"
     → Is condition met? [activate] [keep-deferred] [drop]

─────────────────────────────────────────
Step 5/5: PRIORITY BALANCE
─────────────────────────────────────────
Current distribution:
  P0: 0 | P1: 2 | P2: 2 | P3: 1

Recommendation: ✅ Healthy distribution

─────────────────────────────────────────
✅ REVIEW COMPLETE

Summary:
  - Processed: 2 inbox items
  - Unblocked: 0 tasks
  - Deferred: 1 task
  - Dropped: 0 tasks

Next review recommended: 2026-01-24
```

---

## State Machine

### States

| State | Icon | Description | Entry Criteria |
|-------|------|-------------|----------------|
| `proposed` | 💭 | Idea captured, not committed | Created with `--status=proposed` |
| `ready` | ⬜ | Committed, can be started | Default on add, or from proposed |
| `in_progress` | 🔵 | Actively being worked | From ready via `start` |
| `blocked` | 🔴 | Cannot proceed | From in_progress via `block` |
| `deferred` | ⏸️ | Intentionally postponed | From any via `defer` |
| `done` | ✅ | Completed | From any active via `done` |

### State Diagram

```
                         ┌──────────────────────────────────────┐
                         │                                      │
                         ▼                                      │
┌──────────┐        ┌─────────┐        ┌─────────────┐          │
│ proposed │───────►│  ready  │───────►│ in_progress │──────────┤
└──────────┘        └─────────┘        └─────────────┘          │
     │                   │                    │                  │
     │                   │                    ▼                  │
     │                   │              ┌─────────┐              │
     │                   │              │ blocked │──────────────┤
     │                   │              └─────────┘              │
     │                   │                    │                  │
     │                   ▼                    ▼                  │
     │              ┌─────────┐         ┌─────────┐              │
     └─────────────►│ deferred │        │  done   │◄─────────────┘
                    └─────────┘         └─────────┘
                         │                    ▲
                         └────────────────────┘
                              (via activate)
```

### Valid Transitions

| From | To | Command | Requires |
|------|-----|---------|----------|
| proposed | ready | `edit --status=ready` | Decision to commit |
| proposed | deferred | `defer` | Decide to postpone |
| proposed | (deleted) | `drop` | Decide not to do |
| ready | in_progress | `start` | Capacity available |
| ready | deferred | `defer` | Decide to postpone |
| ready | done | `done` | Already done (rare) |
| in_progress | blocked | `block --reason` | External blocker |
| in_progress | done | `done` | Work completed |
| in_progress | deferred | `defer` | Deprioritize |
| blocked | in_progress | `unblock` | Blocker resolved |
| blocked | deferred | `defer` | Give up for now |
| blocked | done | `done` | Resolved differently |
| deferred | ready | `edit --status=ready` | Decide to activate |
| deferred | done | `done` | No longer needed |

---

## Priority Framework

### Eisenhower-Inspired Priorities

| Priority | Name | Urgency | Importance | Action | Examples |
|----------|------|---------|------------|--------|----------|
| **P0** | Crisis | High | High | Do immediately | Production bug, security issue |
| **P1** | Strategic | Low | High | Schedule (most valuable) | Core features, architecture |
| **P2** | Tactical | High | Low | Batch or automate | Minor fixes, cleanup |
| **P3** | Backlog | Low | Low | Defer or drop | Nice-to-have, experiments |

### Priority Selection Guide

```
                    IMPORTANT
                        │
            ┌───────────┼───────────┐
            │           │           │
            │    P1     │    P0     │
            │ Strategic │  Crisis   │
            │ (Schedule)│ (Do Now)  │
    NOT     │           │           │     URGENT
   URGENT───┼───────────┼───────────┼───URGENT
            │           │           │
            │    P3     │    P2     │
            │  Backlog  │ Tactical  │
            │  (Defer)  │  (Batch)  │
            │           │           │
            └───────────┼───────────┘
                        │
                  NOT IMPORTANT
```

### Priority Escalation Rules

- **P0 tasks**: Should be rare (< 1 at a time ideally)
- **P1 tasks**: Main focus of work
- **P2 tasks**: Batch together, don't interrupt P1 work
- **P3 tasks**: Review weekly, drop if stale

---

## Storage Schema

### Directory Structure

```
.claude/tasks/
├── tasks.yaml              # Main task storage
├── archive/                # Completed tasks (by month)
│   ├── 2026-01.yaml
│   └── ...
├── snapshots/              # Session snapshots
│   ├── 2026-01-17-session-001.yaml
│   └── ...
└── index.md                # Human-readable overview (auto-generated)
```

### Main Task File (`.claude/tasks/tasks.yaml`)

```yaml
# .claude/tasks/tasks.yaml
version: 1
last_updated: 2026-01-17T14:30:00Z
wip_limit: 2

tasks:
  # ─────────────────────────────────────────────────────────────
  # In Progress
  # ─────────────────────────────────────────────────────────────
  - id: task-20260117-001
    title: "Implement backtester REST API"
    description: |
      Expose backtesting functionality via REST endpoint.
      Users should be able to run backtests from Telegram Mini App.
    status: in_progress
    priority: P1
    project: backtester
    context:
      why: "Enable users to run backtests from mobile"
      spec: ".claude/specs/backtester/"
      acceptance: "API returns historical performance metrics"
    dependencies: []
    blockers: []
    created: 2026-01-15T10:00:00Z
    started: 2026-01-17T09:00:00Z
    history:
      - timestamp: 2026-01-15T10:00:00Z
        transition: "created"
        status: ready
      - timestamp: 2026-01-17T09:00:00Z
        transition: "ready → in_progress"
        reason: "Started implementation"

  # ─────────────────────────────────────────────────────────────
  # Blocked
  # ─────────────────────────────────────────────────────────────
  - id: task-20260115-002
    title: "Design database schema"
    description: "Create schema for storing backtest results"
    status: blocked
    priority: P1
    project: backtester
    context:
      why: "Need persistent storage for backtest history"
    blockers:
      - reason: "Waiting for data model review"
        waiting_for: "Architecture review meeting"
        since: 2026-01-15T14:00:00Z
        resolved: null
    created: 2026-01-14T10:00:00Z
    history:
      - timestamp: 2026-01-14T10:00:00Z
        transition: "created"
        status: ready
      - timestamp: 2026-01-15T09:00:00Z
        transition: "ready → in_progress"
        reason: "Started design"
      - timestamp: 2026-01-15T14:00:00Z
        transition: "in_progress → blocked"
        reason: "Need design approval"

  # ─────────────────────────────────────────────────────────────
  # Ready
  # ─────────────────────────────────────────────────────────────
  - id: task-20260116-001
    title: "Fix edge case in parser"
    description: "Handle malformed date strings in input"
    status: ready
    priority: P2
    project: core
    context:
      why: "Rare edge case affecting 0.1% of requests"
    created: 2026-01-14T10:00:00Z

  # ─────────────────────────────────────────────────────────────
  # Deferred
  # ─────────────────────────────────────────────────────────────
  - id: task-20260110-001
    title: "Optimize database queries"
    description: "Add indexes and query optimization"
    status: deferred
    priority: P3
    project: core
    context:
      why: "Performance improvement, not critical yet"
    deferred:
      until: "after backtester launch"
      reason: "Low priority until core features done"
      review_date: null
    created: 2026-01-10T10:00:00Z
```

### Archive File (`.claude/tasks/archive/2026-01.yaml`)

```yaml
# Archived completed tasks for January 2026
version: 1
archived_date: 2026-01-31T23:59:59Z

tasks:
  - id: task-20260105-001
    title: "Set up project structure"
    status: done
    priority: P1
    project: core
    completed: 2026-01-05T16:00:00Z
    duration_hours: 4
    notes: "Created initial directory structure and configs"
```

### Index File (`.claude/tasks/index.md`)

Auto-generated human-readable overview:

```markdown
# Task Manager Index

**Last Updated**: 2026-01-17 14:30 UTC

## Quick Stats

| Status | Count | P0 | P1 | P2 | P3 |
|--------|-------|----|----|----|----|
| In Progress | 1 | 0 | 1 | 0 | 0 |
| Blocked | 1 | 0 | 1 | 0 | 0 |
| Ready | 3 | 0 | 0 | 2 | 1 |
| Deferred | 3 | 0 | 0 | 1 | 2 |
| **Total Active** | **8** | **0** | **2** | **3** | **3** |

## Active Tasks

### In Progress (1)

- **Implement backtester REST API** (P1, backtester)
  Started: 2026-01-17 09:00 | Duration: 5.5h

### Blocked (1)

- **Design database schema** (P1, backtester)
  Blocked: 2d | Waiting: Architecture review meeting

### Ready (3)

- **Fix edge case in parser** (P2, core)
- **Add input validation** (P2, backtester)
- **Refactor logging module** (P3, core)

## Deferred (3)

- Optimize database queries (until: after backtester launch)
- Add caching layer (until: performance issues arise)
- Refactor authentication (indefinite)

## Recently Completed (7 days)

- [2026-01-16] Set up CI/CD pipeline (P1)
- [2026-01-15] Create API documentation (P2)
- [2026-01-14] Fix login bug (P0)

---

*Auto-generated by `/task-manager`. Edit `.claude/tasks/tasks.yaml` directly for manual changes.*
```

---

## Agent Kernel Integration

### Integration Points

| Agent Kernel Component | Integration | Details |
|------------------------|-------------|---------|
| **Thinking Tuple** | Tasks are Constraints | "What do we have to do?" = active tasks |
| **TodoWrite** | Sync display | Active tasks mirror to TodoWrite for visibility |
| **`/spec`** | Task.context.spec | Tasks can link to feature specifications |
| **`/invariant`** | Task completion = check | Completing task triggers acceptance check |
| **`/journal`** | Auto-journal option | Task completion can auto-create journal entry |
| **Session Start** | Auto-load | `/task-manager load` can be session hook |
| **`/explore`** | Task creation | Exploration can generate proposed tasks |

### Thinking Tuple Integration

When Claude starts a session with tasks:

```
Tuple = (Constraints, Invariant, Principles, Strategy, Check)

Constraints:
  - Active tasks from `/task-manager load`
  - Current in_progress task
  - Blocked tasks and their blockers

Invariant:
  - Task acceptance criteria (from task.context.acceptance)
  - Linked spec invariants (from task.context.spec)

Strategy:
  - Work on highest priority ready task
  - Resolve blockers if possible
  - Complete in_progress before starting new

Check:
  - Task marked done = acceptance verified
  - Spec invariants passing = feature complete
```

### Session Start Hook

Recommended session start sequence:

```bash
# Option 1: Manual load
/task-manager load

# Option 2: Auto-load via .claude/hooks/session-start.md
# (if hooks system is implemented)
```

### Spec Integration Example

```yaml
# Task with spec link
- id: task-20260117-001
  title: "Implement backtester REST API"
  context:
    spec: ".claude/specs/backtester/"
    acceptance: "All spec invariants pass (delta = 0)"
```

When task is marked done:
```bash
/task-manager done "Implement backtester REST API"

# Optionally triggers:
/invariant backtester dev
# → Checks spec invariants
# → If delta > 0, warns before marking done
```

---

## Implementation Notes

### Tech Stack

- **Storage**: YAML files in `.claude/tasks/`
- **Command**: Markdown file in `.claude/commands/task-manager.md`
- **Parsing**: Claude interprets YAML directly
- **Display**: Formatted markdown output

### File Operations

The command needs to:
1. **Read**: Parse `.claude/tasks/tasks.yaml`
2. **Write**: Update tasks, add history entries
3. **Create**: Generate archive files, snapshots, index.md

### Error Handling

| Error | Handling |
|-------|----------|
| Task not found | Fuzzy match suggestion, list similar titles |
| Invalid state transition | Show valid transitions from current state |
| Invalid priority | Show valid options (P0-P3) |
| Duplicate title | Warn and suggest unique title |
| Circular dependency | Reject with explanation |

### Performance Considerations

- **Task limit**: Recommend < 100 active tasks
- **Archive**: Auto-archive done tasks monthly
- **Index regeneration**: On each mutation
- **Load optimization**: Summary mode by default

---

## Open Questions

- [ ] Should `/task-manager` auto-sync with TodoWrite on every operation?
- [ ] Should there be a "waiting-for" list separate from blocked tasks?
- [ ] How to handle subtasks / task decomposition?
- [ ] Should completed tasks auto-journal or prompt user?
- [ ] Integration with git worktrees (`/wt-spin-off` creates task?)?
- [ ] Should deferred tasks have automatic review reminders?

---

## Next Steps

- [ ] Review specification with stakeholders
- [ ] Decide on open questions
- [ ] If approved, create full implementation plan:
  ```bash
  EnterPlanMode
  # Reference this spec for detailed implementation
  ```
- [ ] Implement `/task-manager` command
- [ ] Create initial `.claude/tasks/` directory structure
- [ ] Test with real workflow
- [ ] Iterate based on usage feedback

---

## Example Session Workflow

### Starting a New Session

```bash
# Session start
/task-manager load

# Output:
📥 LOADED TASK CONTEXT

Active Tasks (5):
  🔵 P1: Implement backtester API [in_progress, 2h]
  🔴 P1: Design database schema [blocked: data model review]
  ⬜ P2: Fix edge case in parser [ready]
  ⬜ P2: Add input validation [ready]
  ⬜ P3: Refactor logging module [ready]

Resume work on "Implement backtester API"?
```

### Adding New Task Mid-Session

```bash
User: I just realized we need to handle rate limiting

/task-manager add "Implement rate limiting" \
  --priority=P1 \
  --project=backtester \
  --context="Prevent API abuse, protect backend"

# Output:
✅ Created task: task-20260117-003
   "Implement rate limiting" (P1, ready)

Would you like to:
  - Start now? `/task-manager start "Implement rate limiting"`
  - Continue current work? (Implement backtester API)
```

### Completing a Task

```bash
/task-manager done "Implement backtester API" \
  --notes="REST endpoint implemented, tests passing"

# Output:
✅ Task completed: "Implement backtester API"
   Duration: 6.5 hours

Journal this completion?
  /journal pattern "Implemented backtester REST API with auth"

Next recommended task:
  "Design database schema" (P1, blocked)
  → Blocker: Waiting for data model review

  Or: "Fix edge case in parser" (P2, ready)
```

### Weekly Review

```bash
/task-manager review

# Interactive workflow walks through:
# 1. Inbox processing (proposed tasks)
# 2. Blocked task review
# 3. Stale task review
# 4. Deferred task review
# 5. Priority balance check
```

---

## Related Documents

- **Exploration**: `.claude/explorations/2026-01-17-task-manager-for-agent-kernel.md`
- **Agent Kernel**: `.claude/AGENT-KERNEL.md`
- **Commands Index**: `.claude/commands/README.md`
- **Specs Index**: `.claude/specs/README.md`
