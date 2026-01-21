# Knowledge Evolution Report: Task Manager for Agent Kernel

**Date**: 2026-01-17
**Period reviewed**: Current exploration + Agent Kernel analysis
**Focus area**: Task Manager Integration with Agent Kernel

---

## Executive Summary

**Drift detected**: 0 areas (new capability being designed)
**New patterns**: 4 patterns identified
**Integration opportunities**: 7 integration points
**Proposed updates**: 5 proposals

**Overall assessment**: **Complementary Addition** - The proposed `/task-manager` fills a gap in the Agent Kernel between session-scoped `TodoWrite` and spec-driven development. Strong integration opportunities with existing protocols.

---

## Analysis: Current State vs Proposed

### What Exists (Agent Kernel Components)

| Component | Purpose | Task Management Role |
|-----------|---------|---------------------|
| **TodoWrite** | Session-scoped task display | Current session tasks (ephemeral) |
| **Specs** | Feature contracts | Define WHAT must be true (acceptance) |
| **Invariants** | Behavioral contracts | Verify "done" with 5 levels |
| **State** | Convergence tracking | Track spec completion progress |
| **Thinking Tuple** | Reasoning protocol | Tasks inform Constraints slot |
| **/decompose** | Break down goals | Creates sub-tasks from goals |
| **/step** | Execute with discipline | Works on current task |

### Gap Identified

```
┌─────────────────────────────────────────────────────────────┐
│                      GAP ANALYSIS                            │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  TodoWrite ──────────── ??? ──────────── Specs              │
│  (Session)              │                (Feature)          │
│  - Ephemeral            │                - Long-lived       │
│  - No persistence       │                - Full contract    │
│  - Simple states        │                - Convergence      │
│                         │                                    │
│                    /task-manager                             │
│                    fills this gap                            │
│                                                              │
│  Properties needed:                                          │
│  ✓ Persists across sessions                                  │
│  ✓ Rich states (blocked, deferred)                          │
│  ✓ Priority framework                                        │
│  ✓ Context capture (why, blockers)                          │
│  ✓ Links to specs (optional)                                │
│  ✓ Lighter than full spec                                   │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## New Patterns Discovered

### Pattern 1: Task as Constraint Bridge

**Pattern description**:
Tasks serve as a **bridge** between high-level goals and the Thinking Tuple's Constraints slot.

**How it works**:
```
User Goal: "Build backtester feature"
    ↓
/task-manager add "Implement backtester API" --spec=.claude/specs/backtester/
    ↓
Thinking Tuple Constraints:
  - Active task: "Implement backtester API"
  - Task context: why, blockers, dependencies
  - Linked spec: .claude/specs/backtester/
```

**Confidence**: HIGH

**Recommendation**: Document in CLAUDE.md Principle #26 (Thinking Tuple Protocol)

```diff
+ **Tasks as Constraints**:
+ When tasks exist (via /task-manager), the active task becomes a
+ primary Constraint in the thinking tuple:
+ - Task title = "what I'm working on"
+ - Task context = "why I'm doing this"
+ - Task blockers = "what might prevent progress"
+ - Linked spec = "acceptance criteria"
```

---

### Pattern 2: Priority as Eisenhower Mapping

**Pattern description**:
Map P0-P3 priority to Eisenhower quadrants for clear decision-making.

**Mapping**:
```
P0 = Urgent + Important     → Do immediately (Crisis)
P1 = Important, not urgent  → Schedule (Strategic work)
P2 = Urgent, not important  → Batch (Tactical)
P3 = Neither               → Defer or drop (Backlog)
```

**Confidence**: HIGH (well-established framework)

**Recommendation**: Add to CLAUDE.md or create principle cluster

```markdown
## Priority Framework (Eisenhower-Inspired)

Apply when deciding task order:
- **P0 (Crisis)**: Do now - production bugs, security issues
- **P1 (Strategic)**: Most valuable work - core features, architecture
- **P2 (Tactical)**: Batch together - minor fixes, cleanup
- **P3 (Backlog)**: Review weekly, drop if stale
```

---

### Pattern 3: State Machine for Knowledge Work

**Pattern description**:
A 6-state machine models knowledge work better than simple pending/done:

```
proposed → ready → in_progress → done
              ↓         ↓
           deferred ← blocked
```

**States map to knowledge work realities**:
- `proposed`: Idea captured, not committed
- `ready`: Committed, can be started
- `in_progress`: Active focus (WIP limit: 2)
- `blocked`: External dependency, cannot proceed
- `deferred`: Intentionally postponed (someday/maybe)
- `done`: Completed and verified

**Confidence**: HIGH (matches GTD and Kanban patterns)

**Recommendation**: Document state machine in `/task-manager` command

---

### Pattern 4: Context Capture for Resumability

**Pattern description**:
Tasks need "why" context to enable fast session resumption.

**Context fields**:
```yaml
context:
  why: "Users need to run backtests from Telegram Mini App"
  spec: ".claude/specs/backtester/"
  acceptance: "API returns historical performance metrics"
blockers:
  - reason: "Waiting for API design review"
    waiting_for: "Architecture meeting"
```

**Why it matters**:
- LLM context windows reset between sessions
- Humans forget context after breaks
- "Why" enables fast re-engagement
- Links to specs provide acceptance criteria

**Confidence**: HIGH (validated by AI agent memory research)

**Recommendation**: Make `context.why` required (or strongly encouraged) on task creation

---

## Integration Opportunities

### 1. Thinking Tuple Integration (Principle #26)

**Current**: Thinking Tuple has Constraints slot but no task source

**Proposed**:
```yaml
# On session start with /task-manager load
Constraints:
  known_facts:
    - Active task: "Implement backtester API"
    - Task priority: P1
    - Task status: in_progress
  resources:
    - Linked spec: .claude/specs/backtester/
  blockers:
    - "Waiting for API design review"
```

**Implementation**:
- `/task-manager load` populates Thinking Tuple Constraints
- Active task becomes primary focus
- Blocked tasks inform what cannot be done

---

### 2. /decompose Integration

**Current**: `/decompose goal "X"` creates decomposition document

**Proposed**:
```bash
/decompose goal "Implement backtester feature"
# → Creates sub-goals

# Option to auto-create tasks from decomposition:
/decompose goal "Implement backtester feature" --create-tasks
# → Creates tasks in /task-manager for each sub-goal
```

**Benefits**:
- Decomposition becomes actionable
- Sub-goals don't get lost
- Progress tracked via task states

---

### 3. /spec Integration

**Current**: Specs have acceptance criteria, no explicit task link

**Proposed**:
```yaml
# In spec file
tasks:
  - id: task-20260117-001
    status: in_progress

# In task file
context:
  spec: ".claude/specs/backtester/"
```

**Bidirectional linking**:
- Task knows its spec
- Spec can list related tasks
- Completing all tasks → spec converges

---

### 4. /invariant Integration

**Current**: `/invariant` checks spec invariants

**Proposed**:
```bash
/task-manager done "Implement backtester API"
# → Optionally triggers:
/invariant backtester dev
# → If delta > 0, warns before marking done
```

**Benefits**:
- "Done" means acceptance verified
- Prevents premature completion
- Integrates with convergence tracking

---

### 5. /journal Integration

**Current**: Manual journaling via `/journal`

**Proposed**:
```bash
/task-manager done "Implement backtester API" --notes="REST endpoint with auth"
# → Prompts:
"Journal this completion? /journal pattern 'Implemented backtester API'"
```

**Benefits**:
- Captures learnings at completion
- Creates decision record
- Pattern graduation path

---

### 6. Loop Type Integration (Meta-principle)

**Connection to Feedback Loop Taxonomy**:

| Task State Transition | Loop Type |
|-----------------------|-----------|
| Start → retry code fix | Retrying Loop |
| Block → change assumption | Initial-Sensitive Loop |
| Block → try different approach | Branching Loop |
| Defer → revisit later | Synchronize Loop (drift) |
| Change task itself | Meta-Loop (perspective shift) |

**Insight**: Task state transitions map to loop types:
- `blocked` often triggers loop type switch
- `defer` is intentional Synchronize (defer until condition)
- Repeated blocks → Meta-loop (reframe the task)

---

### 7. Session Management Integration

**Proposed session start workflow**:
```bash
# Session start hook (if implemented)
/task-manager load
# → Loads tasks into context
# → Syncs active tasks to TodoWrite for display
# → Recommends next task via /task-manager next

# Alternative: Manual
User: "What should I work on?"
/task-manager next
```

---

## Proposals

### Proposal 1: Add Task-Constraint Principle to CLAUDE.md

**Type**: NEW_PATTERN

**Evidence**: Analysis of Thinking Tuple Protocol + proposed /task-manager

**Current Documentation**: Principle #26 describes Thinking Tuple but no task source

**Recommendation**:
```markdown
### Tasks as Constraints Source

When using `/task-manager`, active tasks become primary Constraints:

- **Task title**: What I'm working on
- **Task context.why**: Why I'm doing this
- **Task blockers**: What prevents progress
- **Task spec link**: Acceptance criteria source

On session start, run `/task-manager load` to populate Constraints slot.
```

**Priority**: MEDIUM (depends on /task-manager implementation)

---

### Proposal 2: Add Priority Framework Principle

**Type**: NEW_PATTERN

**Evidence**: Eisenhower matrix research, GTD methodology

**Current Documentation**: No explicit priority framework in CLAUDE.md

**Recommendation**: Add to CLAUDE.md as new principle or sub-principle

```markdown
### Priority Framework (Eisenhower-Inspired)

When multiple tasks exist, prioritize:

| Priority | Name | Definition | Action |
|----------|------|------------|--------|
| P0 | Crisis | Urgent + Important | Do immediately |
| P1 | Strategic | Important, not urgent | Main work focus |
| P2 | Tactical | Urgent, not important | Batch together |
| P3 | Backlog | Neither | Defer or drop |

**Key insight**: P1 (strategic) is most valuable work. P0 should be rare.
```

**Priority**: LOW (guidance, not core principle)

---

### Proposal 3: Create /task-manager Command

**Type**: NEW_PATTERN

**Evidence**: Exploration + specification documents created

**Files to create**:
- `.claude/commands/task-manager.md` - Command definition
- `.claude/tasks/` directory - Storage location

**Implementation priority**: HIGH (fills identified gap)

**Reference documents**:
- `.claude/explorations/2026-01-17-task-manager-for-agent-kernel.md`
- `.claude/specifications/workflow/2026-01-17-file-based-task-manager-for-agent-kernel.md`

---

### Proposal 4: Update /decompose for Task Generation

**Type**: EVOLVED_PATTERN

**Current**: `/decompose goal` creates decomposition document only

**Proposed enhancement**:
```bash
/decompose goal "Feature X" --create-tasks
# → Creates tasks in /task-manager for each sub-goal
```

**Priority**: LOW (enhancement after /task-manager implemented)

---

### Proposal 5: Document WIP Limit Pattern

**Type**: NEW_PATTERN

**Evidence**: Research on cognitive load + context switching

**Pattern**:
```markdown
### WIP (Work-in-Progress) Limit

Limit simultaneous in_progress tasks to 2.

**Why**:
- Context switching has 23-minute recovery cost (research)
- Multiple tasks = diluted attention
- Completing tasks > starting tasks

**When at limit**:
- Complete or block current task before starting new
- Consider: Is new task truly P0 (crisis)?
```

**Priority**: MEDIUM (operational guidance)

---

## Action Items (Prioritized)

### High Priority (Before Implementation)

- [ ] **Decide open questions** in specification:
  - Auto-sync with TodoWrite?
  - Subtask support?
  - Auto-journal on completion?

### Medium Priority (During Implementation)

- [ ] **Create `/task-manager` command**: `.claude/commands/task-manager.md`
- [ ] **Create tasks directory**: `.claude/tasks/`
- [ ] **Update CLAUDE.md**: Add Tasks as Constraints Source
- [ ] **Test integration**: Verify Thinking Tuple population works

### Low Priority (After Implementation)

- [ ] **Enhance /decompose**: Add `--create-tasks` flag
- [ ] **Add Priority Framework**: Document in CLAUDE.md or principles
- [ ] **Document WIP Limit**: Add to operational guidance
- [ ] **Monitor usage**: Collect feedback for iteration

---

## Recommendations

### Immediate Actions

1. **Finalize specification open questions** before implementation
2. **Create command file** with proposed structure
3. **Test with real workflow** to validate design

### Integration Sequence

Recommended order for integration:
```
1. /task-manager core (add, start, done, list)
2. TodoWrite sync (display active tasks)
3. /task-manager load (session start)
4. Spec linking (context.spec field)
5. /invariant integration (done verification)
6. /decompose enhancement (--create-tasks)
7. /journal prompting (on completion)
```

### Future Monitoring

- Track: How often tasks are blocked (indicates external dependencies)
- Track: Average task duration (indicates scope estimation accuracy)
- Track: Deferred task revival rate (indicates deferral quality)

---

## Metrics

**Analysis scope**:
- Agent Kernel components reviewed: 7
- Commands analyzed: 4 (/step, /decompose, /invariant, /spec)
- Abstractions reviewed: 1 (Feedback Loop Taxonomy)
- Specifications created: 1 (task-manager)
- Explorations created: 1 (task-manager research)

**Findings**:
- Integration opportunities: 7
- New patterns: 4
- Proposed updates: 5

**Update proposals**:
- High priority: 1 (decide open questions)
- Medium priority: 3 (implementation + CLAUDE.md update)
- Low priority: 3 (enhancements)

---

## Next Evolution Review

**Recommended**: After `/task-manager` implementation + 2 weeks of usage

**Focus areas for next time**:
- Validate Task-Constraint pattern in practice
- Measure WIP limit effectiveness
- Assess spec integration value

---

*Report generated by `/evolve "File-Based Task Manager for Agent Kernel"`*
*Generated: 2026-01-17*
