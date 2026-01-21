---
name: run
description: Execute /step in a loop with gradient-based termination—the thinking engine that runs until Claude stops learning
accepts_args: true
composition:
  - meta

# Agent Kernel Protocol (Principle #29)
domain: null
tuple_binding:
  slot: All
  effect: loop
local_check: "Gradient insignificant or invariant satisfied with termination reason documented"
entities:
  - gradient
  - iteration
  - runtime_state
  - termination
relations:
  - loops
  - evaluates
  - terminates
  - persists
---

# Run Command (Thinking Engine)

**Purpose**: Execute `/step` in a loop with gradient-based termination—the "thinking engine" that runs until Claude stops learning.

**Core Principle**: Terminate when gradient becomes insignificant, not after fixed iterations. This enables adaptive thinking that stops when it should, not when an arbitrary counter says so.

**When to use**:
- Complex tasks requiring multiple thinking iterations
- Tasks where you don't know how many steps needed
- When you want autonomous goal pursuit
- Long-running reasoning that should self-terminate

**When NOT to use**:
- Simple single-step tasks (use `/step` directly)
- When you need manual control of each iteration
- Quick lookups or single queries

---

## Relationship to /step

```
/run = /step in a gradient-based loop

┌─────────────────────────────────────────────────────────────┐
│  /run (The Thinking Engine)                                  │
│  - Loop control                                              │
│  - Gradient evaluation                                       │
│  - Termination decision                                      │
│  - RuntimeState management                                   │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ calls repeatedly until gradient → 0
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  /step (Single Tuple Execution)                              │
│  - Intent detection                                          │
│  - Command routing                                           │
│  - Slot filling                                              │
│  - Single-pass result                                        │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ routes to primitives
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Primitives (/explore, /validate, /trace, etc.)              │
└─────────────────────────────────────────────────────────────┘
```

---

## The Gradient Concept

### What is Gradient?

The **gradient** measures "change in knowledge/understanding" between iterations:

```
gradient = Δ(TupleState_n, TupleState_n-1)

When gradient is significant: Keep learning
When gradient is insignificant: Stop (converged)
```

### Gradient Components

| Component | Measures | Significant If |
|-----------|----------|----------------|
| **Knowledge** | New entities, relations, insights | At least 1 new insight |
| **Invariant** | Refinement of success criteria | More precise or testable |
| **Evidence** | Strengthening of evidence layers | Moved up 1+ evidence layer |
| **Confidence** | Change in certainty | Uncertainty meaningfully reduced |

### Termination Rule

```
If ALL gradient components = insignificant → TERMINATE
If ANY gradient component = significant → CONTINUE
```

### Todo Completion Gate (CRITICAL)

**Before evaluating gradient for termination, always check pending todos.**

```
If has_pending_todos() → CANNOT TERMINATE (regardless of gradient)
   - Pending todos represent committed work
   - Gradient evaluation only applies AFTER all todos complete
   - This prevents "declared done but work remains" bug
```

**Anti-pattern** (the bug this fixes):
```
1. Write todos: [..., {status: "pending", content: "update file X"}]
2. Evaluate gradient: "insignificant"
3. Declare "converged"  ← BUG: pending todo ignored!
```

**Correct pattern**:
```
1. Write todos: [..., {status: "pending", content: "update file X"}]
2. Check pending todos: YES → CONTINUE (cannot evaluate convergence yet)
3. Complete todo: update file X
4. Mark todo complete
5. Check pending todos: NO → Now evaluate gradient
6. Gradient insignificant + no pending todos → TERMINATE
```

---

## Execution Flow

### 1. Initialize

```yaml
RuntimeState:
  task: "user's task"
  iteration: 0
  max_iterations: 20  # Safety net
  status: running
  tuple: ThinkingTuple(task)
```

### 2. Loop

```
LOOP:
  │
  ├── Execute /step with current tuple
  │     └── Routes to primitives based on intent
  │
  ├── Evaluate gradient
  │     └── "Did we learn something new?"
  │
  ├── Check termination conditions
  │     ├── Invariant satisfied? → EXIT (success)
  │     ├── Gradient insignificant? → EXIT (converged)
  │     ├── Zero gradient (stuck)? → EXIT (stuck)
  │     ├── Max iterations? → EXIT (limit)
  │     └── Continue? → LOOP
  │
  └── Update state
        └── iteration++, record gradient
```

### 3. Terminate

```yaml
Output:
  status: success | converged | stuck | limit_reached
  iterations: N
  termination_reason: "why we stopped"
  final_tuple: ThinkingTuple
  gradient_history: [...]
  summary: "human-readable summary"
```

---

## Gradient Evaluation

At each iteration, Claude evaluates:

```markdown
## Gradient Evaluation (Iteration N)

**Before**: [summary of tuple state before /step]
**After**: [summary of tuple state after /step]

### Component Analysis

1. **Knowledge gradient**: Did we discover new knowledge?
   - New entities/relations/properties?
   - New insights that change understanding?
   → Significant: YES / NO

2. **Invariant gradient**: Did we refine the invariant?
   - More precise success criteria?
   - More testable conditions?
   → Significant: YES / NO

3. **Evidence gradient**: Did we strengthen evidence?
   - Higher evidence layer reached?
   - More confidence in claims?
   → Significant: YES / NO

4. **Confidence gradient**: Did our certainty change?
   - Hypotheses confirmed or refuted?
   - Assumptions validated?
   → Significant: YES / NO

### Overall

- Components: [knowledge=YES, invariant=NO, evidence=YES, confidence=NO]
- Overall gradient: SIGNIFICANT (2/4 components)
- Recommendation: CONTINUE
```

---

## Termination Conditions

| Condition | Priority | When | Status |
|-----------|----------|------|--------|
| **User interrupt** | 0 (highest) | User signals stop | `interrupted` |
| **Pending todos** | 0.5 | Any todo status = pending | `blocked` (cannot terminate) |
| **Invariant satisfied** | 1 | Check slot = PASS with Layer 3+ | `success` |
| **Gradient insignificant** | 2 | All components = NO | `converged` |
| **Zero gradient** | 2 | 2+ consecutive insignificant | `stuck` |
| **Max iterations** | 3 (safety) | iteration >= 20 | `limit_reached` |

**Note**: Pending todos at priority 0.5 means they block ALL other termination conditions except user interrupt. You cannot claim "converged" or "success" while work remains uncommitted.

---

## Quick Reference

```bash
# Basic usage
/run "implement user authentication"

# With options
/run "refactor payment module" --max-iterations=10
/run "investigate timeout bug" --verbose
```

---

## Example Execution

```
User: /run "implement a caching layer for the API"

═══════════════════════════════════════════════════════════════
ITERATION 1
═══════════════════════════════════════════════════════════════

/step: Detected intent = goal-oriented
       Running: /understand, /explore

Tuple after iteration 1:
  Constraints: 3 caching approaches identified (Redis, in-memory, DynamoDB)
  Invariant: "API response time < 100ms for cached data"
  Strategy: (empty)
  Check: (empty)

Gradient evaluation:
  - Knowledge: SIGNIFICANT (3 new alternatives discovered)
  - Invariant: SIGNIFICANT (success criteria defined)
  - Evidence: insignificant (no verification yet)
  - Confidence: insignificant (no claims tested)

Overall: SIGNIFICANT → CONTINUE

═══════════════════════════════════════════════════════════════
ITERATION 2
═══════════════════════════════════════════════════════════════

/step: Detected intent = need strategy
       Running: /what-if

Tuple after iteration 2:
  Constraints: (unchanged)
  Invariant: (unchanged)
  Strategy: "Use Redis with 5-minute TTL, fallback to DB"
  Check: (empty)

Gradient evaluation:
  - Knowledge: insignificant (no new knowledge)
  - Invariant: insignificant (unchanged)
  - Evidence: insignificant (no verification)
  - Confidence: SIGNIFICANT (decided on approach)

Overall: SIGNIFICANT → CONTINUE

═══════════════════════════════════════════════════════════════
ITERATION 3
═══════════════════════════════════════════════════════════════

/step: Detected intent = need validation
       Running: /validate

Tuple after iteration 3:
  Constraints: (unchanged)
  Invariant: (unchanged)
  Strategy: (unchanged)
  Check: PASS - Redis achieves 45ms response (Layer 3 evidence)

Gradient evaluation:
  - Knowledge: insignificant
  - Invariant: insignificant
  - Evidence: SIGNIFICANT (Layer 3 verification achieved)
  - Confidence: SIGNIFICANT (hypothesis confirmed)

Overall: SIGNIFICANT → CONTINUE

═══════════════════════════════════════════════════════════════
ITERATION 4
═══════════════════════════════════════════════════════════════

/step: Detected intent = done (invariant satisfied)
       Running: (none)

Gradient evaluation:
  - Knowledge: insignificant
  - Invariant: insignificant
  - Evidence: insignificant (no change)
  - Confidence: insignificant (no change)

Overall: INSIGNIFICANT → TERMINATE

═══════════════════════════════════════════════════════════════
RESULT
═══════════════════════════════════════════════════════════════

Status: converged
Iterations: 4
Termination reason: Gradient insignificant (goal achieved)

Final tuple:
  - Constraints: 3 caching approaches analyzed
  - Invariant: API response < 100ms
  - Strategy: Redis with 5-min TTL
  - Check: PASS (45ms actual, Layer 3 evidence)

Summary: Implemented Redis caching layer. Verified 45ms response time
meets the 100ms requirement. Ready to proceed with implementation.
```

---

## Zero Gradient Detection

If 2+ consecutive iterations have insignificant gradient, `/run` detects a "stuck" state:

```
Iteration 5: Gradient = insignificant
Iteration 6: Gradient = insignificant

Zero gradient detected!
Status: stuck
Message: "Thinking loop is stuck - no progress for 2 iterations"
Recommendation: Consider reframing the problem or seeking user input
```

---

## RuntimeState Persistence

Each `/run` execution saves state to `.claude/state/runs/`:

```
.claude/state/runs/
└── 2026-01-20-implement-caching-layer.yaml
    ├── task: "implement a caching layer for the API"
    ├── iterations: 4
    ├── status: converged
    ├── gradient_history: [...]
    └── final_tuple: {...}
```

This enables:
- Resuming interrupted runs
- Analyzing thinking patterns
- Learning from past executions

---

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `task` | string | required | The task to accomplish |
| `--max-iterations` | number | 20 | Safety limit |
| `--verbose` | boolean | false | Show gradient evaluation each iteration |
| `--save-state` | boolean | true | Save RuntimeState to .claude/state/ |

---

## Integration with Agent Kernel

`/run` uses the full Agent Kernel Protocol:

- **GradientProtocol**: For termination decisions
- **LoopProtocol**: For execution flow
- **SlotCompletionCriteria**: For /step command selection
- **CommandSelectionRules**: For adaptive routing

See `.claude/kernel/schema.yaml` for full protocol definitions.

---

## See Also

- `/step` - Single tuple execution (what /run calls in loop)
- `kernel/schema.yaml` - GradientProtocol and LoopProtocol definitions
- `AGENT-KERNEL.md` - Architecture overview
- `CLAUDE.md` - Thinking Tuple Protocol (Principle #26)
