---
name: "Task Managing"
description: "Domain knowledge for effective task and project management. Includes classification heuristics (task vs project vs epic), priority frameworks (Eisenhower matrix), tagging taxonomies, dependency modeling, and sprint planning patterns. Use when organizing work, deciding granularity, or structuring backlogs."
---

# Task Managing Skill

**Purpose**: Provide domain knowledge for intelligent task management decisions. This skill teaches WHAT to do, while commands like `/task-manager` handle HOW to do it.

**Scope**: Tool-agnostic patterns that apply to Linear, Jira, GitHub Issues, Notion, or any task management system.

---

## When to Use This Skill

Use this skill when you need to:
- Decide if something is a task, project, epic, or initiative
- Choose appropriate priority for work items
- Structure dependencies between work items
- Organize work into sprints/cycles
- Design a tagging/labeling taxonomy
- Plan milestones and checkpoints

**Commands that use this skill**:
- `/task-manager` - Natural language task management
- `/decompose` - Breaking down goals into tasks
- `/feature` - Creating feature specifications

---

## Classification Framework

### Task vs Project vs Epic vs Initiative

```
┌─────────────────────────────────────────────────────────────────────┐
│  Classification Decision Tree                                        │
└─────────────────────────────────────────────────────────────────────┘

Is it a single, atomic action?
├─ YES → TASK
│   - Completable in one work session
│   - Has clear "done" criteria
│   - No sub-work required
│   - Examples: "Fix login bug", "Add rate limiting"
│
└─ NO → Does it have multiple deliverables?
    ├─ NO → LARGE TASK (split it)
    │   - "Implement auth" → [setup, login, logout, tests]
    │
    └─ YES → Does it span multiple weeks?
        ├─ NO → PROJECT
        │   - 2-10 tasks
        │   - Clear objective
        │   - Single team/domain
        │   - Examples: "Add user authentication", "Build reporting dashboard"
        │
        └─ YES → Does it span multiple teams/domains?
            ├─ NO → EPIC
            │   - Multiple projects
            │   - Weeks to months
            │   - Strategic importance
            │   - Examples: "Q1 Platform Modernization"
            │
            └─ YES → INITIATIVE
                - Organization-wide
                - Multiple epics
                - Quarters to years
                - Examples: "Cloud Migration", "International Expansion"
```

### Classification Checklist

| Type | Duration | Tasks | Scope | Example |
|------|----------|-------|-------|---------|
| **Task** | Hours | 1 | Single action | "Fix N+1 query" |
| **Project** | Days-Weeks | 2-10 | Single objective | "Add caching layer" |
| **Epic** | Weeks-Months | 10-50 | Strategic goal | "Performance overhaul" |
| **Initiative** | Months-Year | 50+ | Organization-wide | "Scale to 10x users" |

### When to Promote/Demote

**Promote to Project when**:
- Task has more than 3 subtasks
- Multiple people need to coordinate
- Takes more than one sprint

**Demote to Task when**:
- "Project" has only 1-2 items
- Can be done in one sitting
- No coordination needed

---

## Priority Framework (Eisenhower-Inspired)

### The Four Quadrants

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

### Priority Decision Heuristics

| Priority | Criteria | Action | Time Box |
|----------|----------|--------|----------|
| **P0 (Crisis)** | Broken production, security issue, customer-blocking | Drop everything, fix now | Same day |
| **P1 (Strategic)** | Core feature, architecture, competitive edge | Schedule in sprint | This week |
| **P2 (Tactical)** | Bug fix, minor improvement, maintenance | Batch together | This sprint |
| **P3 (Backlog)** | Nice-to-have, experiment, low-impact | Defer or drop | Someday/never |

### Priority Assignment Checklist

```
□ Is production broken? → P0
□ Is a customer blocked? → P0
□ Is it a security issue? → P0
□ Does it block other work? → P1
□ Is it a core feature? → P1
□ Is it a nice-to-have? → P3
□ Everything else → P2
```

### Anti-Pattern: Everything is P1

If more than 20% of tasks are P1, priorities are inflated. Use this calibration:
- P0: 0-5% (rare crises)
- P1: 15-25% (strategic focus)
- P2: 50-60% (bulk of work)
- P3: 20-30% (backlog/wishlist)

---

## Tagging Taxonomy

### Tag Categories

| Category | Purpose | Examples |
|----------|---------|----------|
| **Type** | What kind of work | `bug`, `feature`, `chore`, `spike` |
| **Domain** | Area of codebase | `frontend`, `backend`, `infra`, `api` |
| **Component** | Specific module | `auth`, `payments`, `search` |
| **Stage** | Development phase | `design`, `dev`, `review`, `deploy` |
| **Risk** | Special attention | `security`, `breaking-change`, `experiment` |

### Effective Tagging Principles

1. **Mutually exclusive within category**: A task can't be both `bug` and `feature`
2. **Orthogonal categories**: Type and Domain are independent
3. **Limit to 3-5 tags per task**: More tags = less signal
4. **Consistent naming**: `auth` vs `authentication` - pick one

### Suggested Taxonomy (Starter)

```yaml
type:
  - bug          # Something broken
  - feature      # New capability
  - improvement  # Enhance existing
  - chore        # Maintenance, cleanup
  - spike        # Research, exploration

domain:
  - frontend
  - backend
  - infrastructure
  - data
  - devops

risk:
  - security     # Security implications
  - breaking     # Breaking changes
  - experiment   # May be reverted
```

---

## Dependency Modeling

### Relation Types

| Relation | Meaning | When to Use |
|----------|---------|-------------|
| **blocks** | A must complete before B starts | Sequential work |
| **relates-to** | A and B are connected | Context linking |
| **duplicates** | A is same as B | Deduplication |
| **parent-of** | A contains B | Hierarchy |

### Dependency Best Practices

1. **Minimize blocking chains**: Max 3 levels deep
2. **Avoid cycles**: A blocks B blocks A = deadlock
3. **Use relates-to liberally**: Context is valuable
4. **Reserve parent-of for hierarchy**: Not for related work

### Dependency Red Flags

```
❌ Task with 5+ blockers → Split or reorganize
❌ Circular dependencies → Resolve immediately
❌ Everything blocks release → Too coupled
❌ No dependencies → Work is too isolated
```

---

## Sprint Planning Patterns

### Sprint Sizing Heuristics

| Sprint Length | Task Count | Focus |
|---------------|------------|-------|
| 1 week | 5-10 tasks | High urgency |
| 2 weeks | 10-20 tasks | Standard |
| 1 month | 20-40 tasks | Long-term |

### Sprint Composition

```
Ideal Sprint Composition:
├── 60% Committed work (P1-P2 planned)
├── 20% Buffer (unexpected P0s, bugs)
└── 20% Stretch goals (P2-P3 if time)
```

### Sprint Health Indicators

| Indicator | Healthy | Unhealthy |
|-----------|---------|-----------|
| Completion rate | 70-90% | <50% or 100% |
| P0 intrusions | 0-10% | >30% |
| Carryover | <20% | >40% |
| Scope creep | <10% | >25% |

---

## Milestone Patterns

### When to Create Milestones

Create a milestone when:
- Multiple tasks contribute to a visible outcome
- There's a release or deployment
- Stakeholder review needed
- Natural checkpoint in a project

### Milestone Naming

```
Good: "v1.0 MVP Release", "Phase 1: Authentication"
Bad: "End of Sprint 3", "Stuff Done"
```

### Milestone Checklist

```
□ Has clear completion criteria
□ Has a target date (even if flexible)
□ Has 3-10 associated tasks
□ Represents visible progress
□ Is achievable in 1-4 weeks
```

---

## Decision Heuristics Summary

### Quick Reference

| Question | Answer |
|----------|--------|
| Task or Project? | Can it be done in one sitting? → Task |
| What priority? | Production impact → P0, Feature work → P1/P2 |
| How to tag? | Type + Domain + Risk (max 3) |
| Create relation? | Sequential work → blocks, Context → relates |
| Create milestone? | Visible outcome with 3+ tasks → yes |

### Common Mistakes

| Mistake | Fix |
|---------|-----|
| Everything is a task | Promote multi-task items to projects |
| Everything is P1 | Recalibrate: P1 should be ~20% |
| Too many tags | Stick to 3-5 per item |
| No dependencies | Link related work explicitly |
| Milestones without criteria | Add "done when" statement |

---

## Integration with /task-manager

When `/task-manager` invokes this skill:

```
User: /task-manager "remember: redesign the authentication system"

Skill invocation:
  1. Classification: "redesign authentication" → PROJECT (multiple tasks implied)
  2. Suggestion: Create project, not single task
  3. Tags: type=improvement, domain=backend, component=auth
  4. Priority: P1 (core feature, no urgency)

/task-manager execution:
  - projectCreate("Redesign Authentication")
  - Add suggested tags
  - Set priority = 2 (High)
```

---

## See Also

- `/task-manager` - Command that uses this skill
- `/decompose` - Breaking goals into tasks
- `/feature` - Creating feature specs with task breakdown
- [Linear Documentation](https://linear.app/docs) - Tool-specific features
