# Multi-Agent Orchestration Patterns

**Status**: Implemented
**Version**: 1.0
**Created**: 2026-01-22

---

## Overview

This directory contains the multi-agent parallel execution patterns for the Agent Kernel. These patterns enable Claude to orchestrate multiple subagents concurrently, dramatically improving throughput for complex tasks.

All patterns are built on Claude Code's Task tool capabilities and integrate with the Thinking Tuple Protocol.

---

## Pattern Catalog

| Pattern | Complexity | Use When | Max Agents |
|---------|------------|----------|------------|
| [Parallel Explore](parallel-explore.md) | Low | Independent subtasks | 10 |
| [Scatter-Gather](scatter-gather.md) | Medium | Verification across layers | 10 |
| [Supervisor-Worker](supervisor-worker.md) | Medium | Hierarchical task delegation | 10 |
| [Pipeline Parallel](pipeline-parallel.md) | High | Sequential stages + parallel within | 10/stage |

---

## Quick Selection Guide

```
Is your task...

├── Independent subtasks that can run simultaneously?
│   └── → Use Parallel Explore
│
├── Verification across multiple layers/domains?
│   └── → Use Scatter-Gather
│
├── Complex task needing decomposition and coordination?
│   └── → Use Supervisor-Worker
│
├── Multi-phase process where phases must be sequential?
│   └── → Use Pipeline Parallel
│
└── Simple single-focus task?
    └── → Don't use multi-agent (use /step or /run)
```

---

## Pattern Comparison

### Parallel Explore

```
    ┌─────────┬─────────┬─────────┐
    │ Agent 1 │ Agent 2 │ Agent 3 │  ← All run simultaneously
    └─────────┴─────────┴─────────┘
              │
              ▼
         [Merge Results]
```

**Best for**: Research, code search, multi-perspective analysis
**Output**: Combined findings (union merge)

### Scatter-Gather

```
    ┌─────────┬─────────┬─────────┐
    │ Layer 1 │ Layer 2 │ Layer 3 │  ← Specialized per layer
    │ (0.1)   │ (0.3)   │ (0.4)   │  ← Weighted
    └─────────┴─────────┴─────────┘
              │
              ▼
         [Weighted Aggregation]
              │
              ▼
         ValidationResult (delta=0.03)
```

**Best for**: Verification, sameness testing, compliance checking
**Output**: Typed ValidationResult with weighted delta

### Supervisor-Worker

```
         ┌──────────────┐
         │  SUPERVISOR  │  ← Plans, coordinates, synthesizes
         └──────────────┘
              │
    ┌─────────┼─────────┐
    ▼         ▼         ▼
┌────────┐┌────────┐┌────────┐
│Worker 1││Worker 2││Worker 3│  ← Execute assigned work units
└────────┘└────────┘└────────┘
    │         │         │
    └─────────┼─────────┘
              │
              ▼
         [SYNTHESIS]
```

**Best for**: Complex tasks, refactoring, feature implementation
**Output**: ThinkingTuple with all slots populated

### Pipeline Parallel

```
Stage 1: [Agent A, Agent B, Agent C]  ← Parallel
              │
         [Barrier: Wait all]
              │
              ▼
Stage 2: [Agent D, Agent E]           ← Parallel
              │
         [Barrier: Wait all]
              │
              ▼
Stage 3: [Agent F]                    ← Single
              │
              ▼
         Final Output
```

**Best for**: Multi-phase workflows (/analysis, /bug-hunt)
**Output**: Stage-by-stage accumulated results

---

## Constraints (Claude Code Limitations)

All patterns must work within these Claude Code constraints:

| Constraint | Limit | Impact |
|------------|-------|--------|
| Max concurrent agents | 10 | Can't spawn more than 10 at once |
| No agent nesting | N/A | Agents cannot spawn sub-agents |
| Context isolation | 200k/agent | Each agent has separate context |
| Communication | File-based | No direct agent-to-agent messaging |
| Parallelism | Single message | All agents must be in one tool call |

---

## Implementation in Commands

| Command | Pattern Used |
|---------|--------------|
| `/orchestrate` | Supervisor-Worker |
| `/analysis` | Pipeline Parallel |
| `/bug-hunt` | Pipeline Parallel |
| `/validate` | Scatter-Gather (optional) |
| `/explore` | Parallel Explore (optional) |

---

## Integration with Kernel

### ThinkingTuple Integration

Agent outputs route to tuple slots based on their `tuple_binding`:

```yaml
agent_output:
  tuple_binding:
    slot: Constraints  # or Invariant, Strategy, Check
    effect: expand     # or define, verify
```

### Gradient Protocol Integration

Agent results feed gradient evaluation in `/run`:

```yaml
gradient_evaluation:
  knowledge: "New findings from agents"
  evidence: "Layer strength from ValidationResults"
  confidence: "Consensus across agents"
```

### Linear Integration

Pipelines can update Linear for team visibility:

```yaml
linear_integration:
  on_stage_complete: "Comment with stage results"
  on_pipeline_complete: "Update issue status"
```

---

## Schema References

All pattern types are defined in the kernel schema:

- `Agent` - Agent specification
- `AgentPool` - Collection for parallel execution
- `Stage` - Pipeline stage definition
- `ValidationResult` - Typed verification output
- `AggregationStrategy` - How to merge results
- `AgentRuntime` - Full orchestration system
- `SupervisorWorkerProtocol` - Supervisor-worker contract
- `PipelineProtocol` - Pipeline execution model

See [kernel/schema.yaml](../kernel/schema.yaml) for complete definitions.

---

## Anti-Patterns

### 1. Over-Parallelization
Don't spawn agents for trivial tasks. The overhead of agent coordination exceeds benefit for simple tasks.

### 2. Ignoring Dependencies
Don't run agents in parallel when they depend on each other's output.

### 3. Wrong Pattern Selection
Don't use Supervisor-Worker for simple parallel search (use Parallel Explore).
Don't use Pipeline when stages don't have dependencies (use Parallel Explore).

### 4. Sequential Tool Calls
Multiple Task calls in separate messages run sequentially, not parallel.
**Always put parallel agents in a SINGLE message.**

---

## Future Extensions

1. **Agent Specialization Registry** - Pre-defined agent types with domain expertise
2. **Dynamic Load Balancing** - Reassign work from slow agents
3. **Checkpoint/Resume** - Continue pipelines across sessions
4. **Agent Memory** - Share learned patterns across agent invocations

---

## References

- [Agent Kernel Architecture](../AGENT-KERNEL.md)
- [Kernel Schema](../kernel/schema.yaml)
- [Commands Metadata](../commands/metadata.yaml)
- [Principle #26: Thinking Tuple Protocol](../../CLAUDE.md)
