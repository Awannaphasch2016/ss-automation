# Agent Kernel vs Claude-Flow: Architectural Analysis

**Date**: 2026-01-29
**Session**: Deep dive into claude-flow implementation

---

## Executive Summary

Claude-flow and Agent Kernel serve complementary purposes:

| System | Primary Function | Spec Model | Best For |
|--------|------------------|------------|----------|
| **Agent Kernel** | Cognitive reasoning | Dynamic (evolving beliefs) | Thinking, spec evolution |
| **Claude-Flow** | Parallel execution | Static (fixed specs) | Scaling, coordination |

**Key Insight**: Use Agent Kernel for deliberation, claude-flow for execution.

---

## Claude-Flow Architecture (Stripped of Marketing)

### What It Actually Is

Claude-flow is a **file-based metadata coordination layer** for single-machine use:

```
.claude-flow/
├── agents/store.json      # Agent metadata records
├── tasks/store.json       # Task metadata
├── hive-mind/state.json   # Queen/worker state, consensus votes
├── memory/store.json      # Key-value pattern storage
├── neural/patterns.json   # Embeddings (not real neural training)
└── coordination/store.json # Topology, load balancing
```

### What It's NOT

| Marketing Claim | Reality |
|-----------------|---------|
| "Byzantine consensus" | JSON voting, no real BFT |
| "Distributed locks" | Interface defined, not implemented |
| "Neural learning" | Pattern storage + cosine similarity |
| "CRDT/Raft/Gossip" | Config strings, not implementations |
| "Self-learning" | Trajectory storage, not weight updates |

### Concurrency Model

**Critical Finding**: No concurrency protection.

```javascript
// All MCP tools follow this pattern (race condition vulnerable)
function handler(input) {
    const store = loadStore();           // READ
    // ... modify store ...
    saveStore(store);                    // WRITE
}
```

**Implicit assumption**: Claude Code's Task tool provides serialization.
- Single-threaded task processing
- Subagents complete before parent continues
- Natural serialization through API

---

## Agent Kernel Architecture

### Core Concept: Thinking Tuple

```yaml
Tuple:
  Constraints:  # What we know (CAN EVOLVE)
  Invariant:    # What must be true (CAN BE REFINED)
  Principles:   # How we reason
  Strategy:     # What modes to execute
  Check:        # Did we satisfy invariant?
```

### Key Difference: Dynamic Specs

Agent Kernel treats spec evolution as **expected behavior**:

```
Iteration 1: Invariant = "Build REST API"
Iteration 3: Agent discovers mobile app needs GraphQL
Iteration 3: tuple_update(slot='invariant', ...)
Iteration 3: Invariant = "Build GraphQL API"
Gradient: invariant=SIGNIFICANT → CONTINUE
```

### Gradient-Based Termination

```
gradient = Δ(knowledge, invariant, evidence, confidence)

If ANY component significant → CONTINUE
If ALL components insignificant → TERMINATE
```

---

## Fundamental Paradigm Difference

### Claude-Flow: Static Specification Model

```
Spec (fixed) → Distribute to workers → Execute → Collect results
                     │
                     │ Workers CANNOT modify spec
                     │ Workers can only report: progress, status, result
                     ▼
               If worker discovers spec issue:
               - Ignore and follow spec (bad)
               - Silently deviate (chaotic)
               - Get stuck (can't proceed)
```

**Evidence from code**:
```javascript
// task_update input schema
properties: {
    taskId: { type: 'string' },
    status: { type: 'string' },      // ✓
    progress: { type: 'number' },     // ✓
    assignTo: { type: 'array' },      // ✓
    // ❌ NO description field
    // ❌ NO goal field
}
```

### Agent Kernel: Dynamic Specification Model

```
Spec (initial) → /step → Learn → Refine spec if needed → /step → ...
                           │
                           │ Agent CAN update invariant
                           │ Gradient tracks spec refinement
                           ▼
                    tuple_update(slot='invariant', ...)
```

**Evidence from design**:
- `tuple_update` can modify ANY slot including invariant
- Gradient includes `invariant` component
- `/run` continues if invariant changes

---

## Contradiction Scenario (Proof of Hypothesis)

**Task**: "Build REST API for user management"

### In Claude-Flow

```
┌─────────────────────────────────────┐
│  Worker-A discovers: "Mobile app    │
│  requires GraphQL, not REST"        │
├─────────────────────────────────────┤
│  Available actions:                 │
│  - hive-mind_consensus(propose)     │  ← Generic voting, doesn't update task
│  - task_update(progress=50)         │  ← Can't change description
│  - hive-mind_broadcast(message)     │  ← Notification only
├─────────────────────────────────────┤
│  Result: Worker has NO mechanism    │
│  to formally change the spec        │
└─────────────────────────────────────┘
```

### In Agent Kernel

```
┌─────────────────────────────────────┐
│  /step discovers: "Mobile app       │
│  requires GraphQL, not REST"        │
├─────────────────────────────────────┤
│  Available actions:                 │
│  - tuple_update(slot='invariant',   │
│      action='replace',              │
│      content='Build GraphQL API')   │
├─────────────────────────────────────┤
│  Gradient evaluation:               │
│  - invariant: SIGNIFICANT           │
│  → CONTINUE with new understanding  │
└─────────────────────────────────────┘
```

---

## Hybrid Integration Strategy

### Recommended Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│  AGENT KERNEL (Orchestrator)                                         │
│  - Owns the Thinking Tuple                                           │
│  - Runs /step until spec is "stable enough"                          │
│  - Decides when to parallelize                                       │
│  - Can revise specs based on feedback                                │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ Spec stable? → Decompose into parallel subtasks
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  CLAUDE-FLOW (Executor Pool)                                         │
│  - Receives fixed subtask specs                                      │
│  - Spawns workers in parallel                                        │
│  - Collects results                                                  │
│  - Reports: COMPLETE, BLOCKED, or PARTIAL                            │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ Results return
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  AGENT KERNEL (Merger/Evolver)                                       │
│  - Merges results into Tuple                                         │
│  - If BLOCKED: revise invariant, re-decompose                        │
│  - Evaluate gradient → continue or terminate                         │
└─────────────────────────────────────────────────────────────────────┘
```

### Handoff Protocol

| Phase | System | Actions |
|-------|--------|---------|
| **Deliberation** | Agent Kernel | /understand, /explore, /what-if |
| **Stabilization** | Agent Kernel | Gradient shows spec is stable (3+ iterations, no invariant changes) |
| **Decomposition** | Agent Kernel | Break into independent subtasks |
| **Parallel Execution** | Claude-Flow | hive-mind_spawn, task_create, workers execute |
| **Collection** | Claude-Flow | task_complete, results gathered |
| **Merge** | Agent Kernel | Integrate results, evaluate gradient |
| **Evolution** | Agent Kernel | If BLOCKED, revise spec, re-decompose |

### When to Use Each

| Situation | Use Agent Kernel | Use Claude-Flow |
|-----------|------------------|-----------------|
| Unclear requirements | ✓ | |
| Need to explore options | ✓ | |
| Spec may need revision | ✓ | |
| Well-defined subtasks | | ✓ |
| Parallelizable work | | ✓ |
| Scaling execution | | ✓ |
| Collecting results | | ✓ |

---

## Implementation Recommendations

### Phase 1: Spec Stability Detection (Agent Kernel)

Add to `/run` loop:
```python
def is_spec_stable(gradient_history):
    """Check if spec has stabilized (3+ iterations, no invariant changes)"""
    recent = gradient_history[-3:]
    return all(g.invariant == False for g in recent)
```

### Phase 2: Decomposition Protocol (Agent Kernel)

When spec is stable, decompose:
```yaml
/decompose:
  input: Stable invariant
  output:
    subtasks:
      - id: subtask-1
        description: "..."
        independent: true  # Can run in parallel
      - id: subtask-2
        description: "..."
        depends_on: []     # No dependencies
```

### Phase 3: Claude-Flow Handoff

```python
# Agent Kernel calls claude-flow MCP tools
for subtask in stable_subtasks:
    task_create(
        type=subtask.type,
        description=subtask.description,  # FIXED, won't change
        assignTo=[f"worker-{i}" for i in range(n_workers)]
    )
```

### Phase 4: Result Integration

```python
# Claude-flow returns results
results = [task_status(task_id) for task_id in subtask_ids]

# Agent Kernel evaluates
for result in results:
    if result.status == 'blocked':
        # Re-enter deliberation
        tuple_update(slot='constraints', action='append',
                     content=f"Subtask blocked: {result.reason}")
        # Gradient will show knowledge=SIGNIFICANT → CONTINUE
```

---

## Summary Table

| Aspect | Claude-Flow | Agent Kernel |
|--------|-------------|--------------|
| **Paradigm** | Execute fixed specs | Evolve understanding |
| **Spec Model** | Static | Dynamic |
| **Worker Role** | Execute orders | Think and question |
| **Learning** | Pattern storage | Belief revision |
| **Concurrency** | Assumed serialization | N/A (single-threaded) |
| **Termination** | Task complete | Gradient insignificant |
| **Best For** | Parallel execution | Cognitive reasoning |

---

## Related Linear Issues

- **SS-50**: Phase 4 - Integrate Agent Kernel with Claude-Flow
  - Status: Backlog → Should update with hybrid strategy
  - This document provides the technical foundation

- **SS-61**: Consciousness Architecture MCP Integration
  - Status: In Progress
  - Memory systems already integrated, this adds coordination layer

---

## References

- Claude-Flow source: `/home/anak/.nvm/versions/node/v24.9.0/lib/node_modules/claude-flow/v3/`
- Agent Kernel: `.claude/kernel/schema.yaml`
- CLAUDE.md Principles #26 (Thinking Tuple), #31 (Execution Modes), #32 (Cognitive Architecture)
