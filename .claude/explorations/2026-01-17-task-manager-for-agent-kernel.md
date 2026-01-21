# Exploration: Task Manager for Agent Kernel

**Date**: 2026-01-17
**Focus**: Productive task/project management for Claude workflow
**Status**: Complete

---

## Problem Statement

Claude workflows could benefit from a `/task-manager` command that:
1. **Records all tasks** across sessions (persistence)
2. **Manages priority** so Claude can quickly understand scope when starting new tasks
3. **Supports postponement** of tasks for future execution (parking lot / backlog)
4. **Complements the Agent Kernel** (Thinking Tuple, Commands, Skills, Specs)

**Current State**: The built-in `TodoWrite` tool is session-scoped and lacks:
- Cross-session persistence
- Rich state transitions (blocked, deferred, waiting)
- Context capture for resumability
- Priority frameworks beyond ordering
- Relationship tracking between tasks

---

## Problem Decomposition

### Core Requirements
- [ ] Persist tasks across Claude sessions (survive context window reset)
- [ ] Capture task context (why, dependencies, blockers)
- [ ] Support multiple task states (not just pending/in_progress/completed)
- [ ] Enable quick scope understanding when resuming work
- [ ] Integrate with Agent Kernel protocols (Thinking Tuple, `/invariant`, `/spec`)

### Constraints
- Must work within Claude Code's file-based environment
- Should not require external services (databases, APIs)
- Must be queryable/readable by both human and Claude
- Should leverage existing `.claude/` directory structure
- Token-efficient (minimize context window usage when loading)

### Success Criteria
- [ ] Claude can resume a project after days/weeks with full context
- [ ] Tasks can be deferred without losing context
- [ ] Priority is explicit and queryable
- [ ] Task relationships (blocks, depends-on) are tracked
- [ ] Integration with `/spec`, `/invariant`, `/journal` is seamless

### Stakeholders
- **Claude (agent)**: Needs fast task loading, clear next actions
- **Developer (human)**: Needs visibility into task state, ability to reprioritize
- **Agent Kernel**: Needs integration with existing protocols

---

## Research Findings

### 1. GTD (Getting Things Done) - David Allen

**Source**: [Asana GTD Guide](https://asana.com/resources/getting-things-done-gtd), [GTD Official](https://gettingthingsdone.com/), [Float GTD Explained](https://www.float.com/resources/getting-things-done-method)

**Five Stages**:
1. **Capture**: Collect everything into an inbox
2. **Clarify**: Process items - is it actionable? What's the next action?
3. **Organize**: Put items in appropriate lists/contexts
4. **Reflect**: Weekly review to update and reprioritize
5. **Engage**: Do the work based on context, time, energy, priority

**Key Principles**:
- **Two-Minute Rule**: If task < 2 min, do it now (overhead of tracking > doing)
- **Next Physical Action**: Always define concrete next step, not vague outcome
- **Context-Based Batching**: Group tasks by context (@computer, @phone, @offline)
- **Weekly Review**: Critical for system maintenance

**Applicability to Agent Kernel**:
- Capture → Tasks captured via `/task add "description"`
- Clarify → Claude processes: actionable? blocked? deferred?
- Organize → Tasks organized by project, priority, context
- Reflect → `/task review` for weekly/session review
- Engage → `/task next` for what to do now

---

### 2. Eisenhower Matrix (Urgent/Important)

**Source**: [Kanban Zone Eisenhower](https://kanbanzone.com/2020/simplifying-task-prioritization-with-eisenhower-matrix/), [ClickUp Eisenhower Guide](https://clickup.com/blog/eisenhower-matrix/)

**Four Quadrants**:

| | Urgent | Not Urgent |
|---|--------|------------|
| **Important** | Q1: DO (Crisis, deadlines) | Q2: SCHEDULE (Planning, growth) |
| **Not Important** | Q3: DELEGATE (Interruptions) | Q4: ELIMINATE (Time wasters) |

**Key Insight**: "What is important is seldom urgent, and what is urgent is seldom important." - Eisenhower

**Applicability to Agent Kernel**:
- Q1 (Do) → `priority: P0` - Do immediately
- Q2 (Schedule) → `priority: P1` - Important but not urgent (most valuable work)
- Q3 (Delegate) → `priority: P2` - Can be batched or automated
- Q4 (Eliminate) → Remove from task list entirely

---

### 3. AI Agent Memory Patterns

**Source**: [Dust.tt Agent Memory](https://dust.tt/blog/agent-memory-building-persistence-into-ai-collaboration), [IBM AI Agent Memory](https://www.ibm.com/think/topics/ai-agent-memory), [Mem0 Memory Guide](https://mem0.ai/blog/memory-in-agents-what-why-and-how), [Letta Agent Memory](https://www.letta.com/blog/agent-memory)

**Memory Types**:
- **Short-term (Working) Memory**: Current task context, in-prompt
- **Long-term (Persistent) Memory**: Survives sessions, stored externally
- **Episodic Memory**: Past experiences, what happened
- **Semantic Memory**: Facts, knowledge, relationships

**Key Patterns**:
- **Vector Store for Long-term**: Persist knowledge, query by semantic similarity
- **Scoped Memory Objects**: Define which components read/write which memory type
- **RAM vs Disk Analogy**: Core memory (in-context) vs archival memory (file-based)

**Applicability to Agent Kernel**:
- Tasks stored in `.claude/tasks/` (long-term/archival)
- Active tasks loaded into prompt (short-term/working)
- Task context captures "why" (episodic memory)
- Task relationships capture dependencies (semantic memory)

---

### 4. Task State Machines

**Source**: [Azure DevOps Workflow States](https://learn.microsoft.com/en-us/azure/devops/boards/work-items/workflow-and-state-categories), [Symfony Workflow](https://symfony.com/doc/current/workflow/workflow-and-state-machine.html)

**State Categories**:
- **Proposed**: Not yet committed (backlog, ideas)
- **Ready**: Committed but not started
- **In Progress**: Actively being worked
- **Blocked**: Cannot proceed (waiting on external)
- **Resolved**: Completed but not verified
- **Closed**: Done and verified

**Transitions**:
```
Proposed → Ready → In Progress → Resolved → Closed
                 ↓          ↑
              Blocked ──────┘
```

**Applicability to Agent Kernel**:
- States map to task lifecycle
- Blocked state captures why (waiting for what?)
- Transitions require reason (audit trail)

---

### 5. Context Window Management

**Source**: [JetBrains Context Management](https://blog.jetbrains.com/research/2025/12/efficient-context-management/), [16x Engineer Context Guide](https://eval.16x.engineer/blog/llm-context-management-guide), [David Lozzi Context Switching](https://davidlozzi.com/2025/05/19/context-switching-and-llms-a-cognitive-parallel/)

**Key Findings**:
- Structured context improves accuracy by 19% and reduces latency by 12% (Google Research)
- Priority-based context allocation improves task completion by 33% (Princeton NLP)
- Unnecessary information increases cognitive load and hallucination risk
- Focus architecture reduces token usage by 22.7% through compression

**Applicability to Agent Kernel**:
- Task summaries should be token-efficient
- Priority-based loading: load P0 tasks fully, P2 tasks as titles only
- Context capture should include "why" to enable fast resumption

---

## Solution Space (Divergent Phase)

### Option 1: Enhanced TodoWrite (Minimal Change)

**Description**: Extend existing TodoWrite with persistence via automatic file sync.

**How it works**:
- TodoWrite continues to work as-is in session
- On session end, todos auto-save to `.claude/state/todos.yaml`
- On session start, todos auto-load from file
- Add optional priority field to todo schema

**Pros**:
- Minimal change to existing workflow
- Uses existing tool (no new command)
- Backward compatible

**Cons**:
- Limited state model (pending/in_progress/completed only)
- No rich context capture
- No relationship tracking
- Tied to Claude Code's TodoWrite implementation

**Effort**: Low (1-2 hours)

---

### Option 2: File-Based Task Manager (`/task-manager`)

**Description**: New command with YAML-based task storage and rich state model.

**How it works**:
```bash
/task-manager add "Implement backtester API" --priority=P1 --project=backtester
/task-manager start "Implement backtester API"
/task-manager block "Implement backtester API" --reason="Waiting for API design review"
/task-manager defer "Fix edge case" --until="after backtester"
/task-manager list --status=ready --priority=P0,P1
/task-manager next  # Get next recommended task
/task-manager review  # Weekly review workflow
```

**Storage** (`.claude/tasks/`):
```yaml
# .claude/tasks/backlog.yaml
tasks:
  - id: task-001
    title: "Implement backtester API"
    description: "Expose backtesting functionality via REST endpoint"
    status: blocked
    priority: P1
    project: backtester
    created: 2026-01-17
    context:
      why: "Users need to run backtests from Telegram Mini App"
      spec: ".claude/specs/backtester/"
      blockers:
        - "Waiting for API design review"
    history:
      - date: 2026-01-17T10:00
        from: ready
        to: in_progress
        reason: "Started implementation"
      - date: 2026-01-17T12:00
        from: in_progress
        to: blocked
        reason: "Need design approval"
```

**Pros**:
- Rich state model (proposed, ready, in_progress, blocked, deferred, done)
- Context capture (why, blockers, dependencies)
- Relationship tracking (blocks, depends-on)
- Priority framework (P0-P3 or Eisenhower quadrants)
- History/audit trail
- Integrates with `.claude/specs/`

**Cons**:
- New command to learn
- More complex than TodoWrite
- Requires migration if switching mid-project

**Effort**: Medium (4-8 hours)

---

### Option 3: Spec-Integrated Task System

**Description**: Tasks are derived from specs, with tasks as "work items" toward spec convergence.

**How it works**:
- Each spec (`.claude/specs/{feature}/`) has associated tasks
- Tasks are automatically generated from spec acceptance criteria
- Task completion contributes to spec convergence (delta tracking)
- `/invariant` checks update task status

**Storage** (integrated into specs):
```yaml
# .claude/specs/backtester/tasks.yaml
tasks:
  - id: backtester-001
    acceptance_criterion: "API endpoint returns historical performance"
    status: ready
    priority: P1

  - id: backtester-002
    acceptance_criterion: "Support multiple ticker inputs"
    status: pending
    depends_on: backtester-001
```

**Pros**:
- Deep integration with Agent Kernel
- Tasks tied to acceptance criteria (clear "done" definition)
- Convergence tracking automatic
- Spec-driven development enforced

**Cons**:
- Requires spec for every task (overhead for small tasks)
- Less flexible for ad-hoc work
- Tightly coupled to spec system

**Effort**: High (8-16 hours)

---

### Option 4: Hybrid Approach (TodoWrite + Task Archive)

**Description**: TodoWrite for current session, Task Archive for persistence.

**How it works**:
- TodoWrite used for active session (fast, in-context)
- `/task archive` moves completed/deferred todos to persistent storage
- `/task restore "title"` brings archived task back to TodoWrite
- Automatic session summary on `/task snapshot`

**Storage**:
```
.claude/tasks/
├── archive.yaml        # Completed tasks (reference)
├── deferred.yaml       # Postponed tasks (future)
├── snapshots/          # Session snapshots
│   ├── 2026-01-17-session-001.yaml
│   └── ...
└── index.md           # Human-readable task overview
```

**Pros**:
- Uses existing TodoWrite (minimal friction)
- Persistence where needed (deferred, archive)
- Session snapshots for resumability
- Gradual adoption path

**Cons**:
- Two systems to understand (TodoWrite + Archive)
- Manual archive/restore operations
- May drift out of sync

**Effort**: Medium (4-6 hours)

---

### Option 5: GTD-Inspired Inbox + Projects

**Description**: Full GTD implementation with inbox processing workflow.

**How it works**:
```bash
/gtd capture "random idea"           # Add to inbox
/gtd process                         # Process inbox items one by one
/gtd list @computer                  # List by context
/gtd list project:backtester         # List by project
/gtd next                            # Get next action for current context
/gtd review                          # Weekly review workflow
```

**Storage** (GTD lists):
```
.claude/gtd/
├── inbox.yaml              # Unclarified items
├── next-actions.yaml       # Actionable items with next physical action
├── projects/               # Multi-step outcomes
│   ├── backtester.yaml
│   └── ...
├── waiting-for.yaml        # Delegated/blocked items
├── someday-maybe.yaml      # Deferred items
├── reference/              # Non-actionable but useful info
└── calendar.yaml           # Date-specific items
```

**Pros**:
- Proven methodology (GTD has decades of validation)
- Comprehensive (handles all work types)
- Context-based work selection
- Weekly review ritual built-in

**Cons**:
- Most complex option
- Learning curve for GTD methodology
- May be overkill for simple projects
- Inbox processing overhead

**Effort**: High (12-20 hours)

---

## Evaluation Matrix

| Criterion | Opt 1: Enhanced TodoWrite | Opt 2: /task-manager | Opt 3: Spec-Integrated | Opt 4: Hybrid | Opt 5: GTD |
|-----------|---------------------------|----------------------|------------------------|---------------|------------|
| **Persistence** | 6/10 | 9/10 | 9/10 | 8/10 | 9/10 |
| **Context Capture** | 3/10 | 8/10 | 9/10 | 6/10 | 8/10 |
| **Quick Scope Understanding** | 5/10 | 8/10 | 7/10 | 7/10 | 8/10 |
| **State Richness** | 3/10 | 9/10 | 7/10 | 5/10 | 9/10 |
| **Agent Kernel Integration** | 4/10 | 7/10 | 10/10 | 6/10 | 6/10 |
| **Simplicity** | 9/10 | 7/10 | 5/10 | 7/10 | 4/10 |
| **Effort to Implement** | 9/10 | 7/10 | 4/10 | 7/10 | 3/10 |
| **Flexibility** | 4/10 | 8/10 | 5/10 | 7/10 | 9/10 |
| **Total** | **43** | **63** | **56** | **53** | **56** |

**Scoring Rationale**:
- **Persistence**: Can tasks survive session boundaries?
- **Context Capture**: Does system capture "why" and blockers?
- **Quick Scope Understanding**: Can Claude quickly load and understand task state?
- **State Richness**: Beyond pending/done, does it support blocked, deferred, waiting?
- **Agent Kernel Integration**: Does it work with specs, invariants, thinking tuple?
- **Simplicity**: How easy to learn and use?
- **Effort**: Implementation complexity
- **Flexibility**: Can it handle diverse task types?

---

## Ranked Recommendations

### 1. Option 2: File-Based Task Manager (`/task-manager`) - Score: 63/80

**Why**:
- Best balance of features, simplicity, and integration potential
- Rich state model addresses core limitation of TodoWrite
- Context capture enables fast session resumption
- Priority framework (Eisenhower-inspired) provides clear guidance
- YAML storage is human-readable and Claude-parseable

**Trade-offs**:
- Gain: Persistence, rich states, context, priority
- Lose: Simplicity of current TodoWrite (but manageable)

**When to choose**:
- Projects with multi-day/week timelines
- Need to defer tasks without losing context
- Multiple interleaved workstreams

**Implementation approach**:
1. Create command: `.claude/commands/task-manager.md`
2. Define state machine: proposed → ready → in_progress → blocked → done
3. Create storage: `.claude/tasks/` with YAML format
4. Add subcommands: add, start, block, defer, list, next, review

---

### 2. Option 3: Spec-Integrated Task System - Score: 56/80

**Why**:
- Deepest Agent Kernel integration
- Tasks tied to acceptance criteria (clear definition of done)
- Automatic convergence tracking

**When to choose instead of Option 2**:
- Already using spec-driven development extensively
- Every task maps to a feature spec
- Want automatic convergence tracking

**Trade-off**: Less flexible for ad-hoc tasks, requires spec overhead

---

### 3. Option 5: GTD-Inspired Inbox + Projects - Score: 56/80

**Why**:
- Most comprehensive methodology
- Proven in personal productivity for decades
- Handles all work types (actionable, waiting, someday)

**When to choose instead of Option 2**:
- Very diverse task types (not just coding)
- Value weekly review ritual
- Comfortable with GTD methodology

**Trade-off**: Highest complexity, steepest learning curve

---

## Proposed `/task-manager` Design

### Command Structure

```bash
# Core Operations
/task-manager add "title" [--priority=P0|P1|P2|P3] [--project=name] [--context="why"]
/task-manager start "title"                    # → in_progress
/task-manager block "title" --reason="why"     # → blocked
/task-manager defer "title" [--until="when"]   # → deferred
/task-manager done "title"                     # → done
/task-manager drop "title"                     # Remove from list

# Querying
/task-manager list [--status=X] [--priority=X] [--project=X]
/task-manager next                             # Recommended next task
/task-manager status                           # Summary of all tasks

# Session Management
/task-manager load                             # Load tasks into context
/task-manager snapshot                         # Save current state

# Review
/task-manager review                           # Interactive review workflow
```

### State Machine

```
                    ┌─────────────────────────────┐
                    │                             │
                    ▼                             │
┌─────────┐    ┌─────────┐    ┌─────────────┐    │
│ proposed │───►│  ready  │───►│ in_progress │────┤
└─────────┘    └─────────┘    └─────────────┘    │
                    │               │             │
                    │               ▼             │
                    │         ┌─────────┐         │
                    │         │ blocked │─────────┤
                    │         └─────────┘         │
                    │               │             │
                    ▼               ▼             │
               ┌─────────┐    ┌─────────┐         │
               │ deferred │    │  done   │◄───────┘
               └─────────┘    └─────────┘
```

**States**:
- `proposed`: Idea captured, not yet committed
- `ready`: Committed, can be started
- `in_progress`: Actively being worked (limit: 1-2)
- `blocked`: Cannot proceed, waiting on external
- `deferred`: Intentionally postponed (someday/maybe)
- `done`: Completed

### Storage Format

```yaml
# .claude/tasks/tasks.yaml
version: 1
last_updated: 2026-01-17T14:30:00Z

tasks:
  - id: task-20260117-001
    title: "Implement backtester REST API"
    description: |
      Expose backtesting functionality via REST endpoint.
      Users should be able to run backtests from Telegram Mini App.
    status: blocked
    priority: P1  # P0=urgent+important, P1=important, P2=urgent, P3=neither
    project: backtester
    context:
      why: "Enable users to run backtests from mobile"
      spec: ".claude/specs/backtester/"
      acceptance: "API returns historical performance metrics"
    blockers:
      - reason: "Waiting for API design approval"
        since: 2026-01-17
        waiting_for: "Architecture review"
    dependencies: []
    created: 2026-01-17T10:00:00Z
    history:
      - timestamp: 2026-01-17T10:00:00Z
        transition: "proposed → ready"
        reason: "Committed to sprint"
      - timestamp: 2026-01-17T12:00:00Z
        transition: "ready → in_progress"
        reason: "Started implementation"
      - timestamp: 2026-01-17T14:00:00Z
        transition: "in_progress → blocked"
        reason: "Need design approval"

  - id: task-20260117-002
    title: "Fix edge case in data parser"
    status: deferred
    priority: P3
    context:
      why: "Rare edge case, low impact"
    deferred_until: "after backtester launch"
    created: 2026-01-17T09:00:00Z
```

### Integration with Agent Kernel

| Agent Kernel Component | Integration Point |
|------------------------|-------------------|
| **Thinking Tuple** | Tasks are Constraints (what we must do) |
| **`/invariant`** | Task completion = invariant check for acceptance |
| **`/spec`** | Task.context.spec links to spec file |
| **`/journal`** | Task completion auto-journals decision |
| **`TodoWrite`** | Active task syncs to TodoWrite for display |
| **Session start** | `/task-manager load` populates context |

### Priority Framework (Eisenhower-Inspired)

| Priority | Name | Definition | Action |
|----------|------|------------|--------|
| **P0** | Crisis | Urgent + Important | Do immediately |
| **P1** | Strategic | Important, not urgent | Schedule (most valuable) |
| **P2** | Tactical | Urgent, not important | Batch or automate |
| **P3** | Backlog | Neither urgent nor important | Defer or drop |

---

## Resources Gathered

### Official Documentation / Methodologies
- [GTD Official - David Allen](https://gettingthingsdone.com/)
- [Asana GTD Guide](https://asana.com/resources/getting-things-done-gtd)
- [Todoist GTD with Todoist](https://www.todoist.com/help/articles/getting-things-done-gtd-with-todoist-e5j2h3)

### AI Agent Memory Patterns
- [Dust.tt - Agent Memory Building Persistence](https://dust.tt/blog/agent-memory-building-persistence-into-ai-collaboration)
- [IBM - AI Agent Memory](https://www.ibm.com/think/topics/ai-agent-memory)
- [Mem0 - Memory in Agents](https://mem0.ai/blog/memory-in-agents-what-why-and-how)
- [Letta - Agent Memory How to Build](https://www.letta.com/blog/agent-memory)

### Task State Machines
- [Azure DevOps Workflow States](https://learn.microsoft.com/en-us/azure/devops/boards/work-items/workflow-and-state-categories)
- [Symfony Workflow Documentation](https://symfony.com/doc/current/workflow/workflow-and-state-machine.html)

### Context Management
- [JetBrains - Smarter Context Management](https://blog.jetbrains.com/research/2025/12/efficient-context-management/)
- [16x Engineer - LLM Context Management Guide](https://eval.16x.engineer/blog/llm-context-management-guide)
- [David Lozzi - Context Switching and LLMs](https://davidlozzi.com/2025/05/19/context-switching-and-llms-a-cognitive-parallel/)

### Prioritization Frameworks
- [Kanban Zone - Eisenhower Matrix](https://kanbanzone.com/2020/simplifying-task-prioritization-with-eisenhower-matrix/)
- [ClickUp - Eisenhower Matrix Guide](https://clickup.com/blog/eisenhower-matrix/)
- [AFFiNE - Kanban + Eisenhower Integration](https://affine.pro/blog/kanban-boards-and-eisenhower-grids)

---

## Next Steps

```bash
# Recommended: Create the /task-manager command
/specify "File-Based Task Manager for Agent Kernel"
# → Output: specifications/2026-01-17-task-manager.md
# → Detailed command design, storage schema, integration points

# Alternative: Start with minimal TodoWrite enhancement
# If full task-manager feels too heavy, implement Option 4 (Hybrid) first

# Optional: Validate assumptions
/validate "hypothesis: YAML storage is fast enough for 100+ tasks"
```

---

## Summary

The exploration identified **Option 2: File-Based Task Manager** as the best approach because it:

1. **Addresses core limitations**: Persistence, rich states, context capture
2. **Integrates with Agent Kernel**: Links to specs, supports thinking tuple
3. **Uses proven patterns**: Eisenhower priority, GTD-inspired states
4. **Balances complexity**: More powerful than TodoWrite, simpler than full GTD

**Key design decisions**:
- YAML storage in `.claude/tasks/` for persistence
- 6-state model: proposed → ready → in_progress → blocked → deferred → done
- Priority framework: P0-P3 (Eisenhower-mapped)
- Context capture: why, spec link, blockers, history
- Subcommands: add, start, block, defer, done, list, next, review

**Implementation recommendation**: Create `/task-manager` command following the proposed design, then iterate based on actual usage patterns.
