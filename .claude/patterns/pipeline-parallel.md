# Pipeline Parallel Pattern

**Category**: Multi-Agent Orchestration
**Status**: Implemented
**Created**: 2026-01-22

---

## Overview

The Pipeline Parallel Pattern enables sequential stages with parallel execution within each stage. This combines the benefits of ordered processing (stages) with the efficiency of parallel execution (within stages).

Key characteristics:
- **Stages**: Sequential phases that must complete in order
- **Parallel Within**: Multiple agents within each stage run concurrently
- **Data Flow**: Output of stage N becomes input of stage N+1
- **Barrier Sync**: All agents in a stage must complete before next stage

---

## Pattern Structure

```
                    PIPELINE EXECUTOR
                          │
    ┌─────────────────────┼─────────────────────┐
    │                                           │
    │  Stage 1: GATHER (Parallel Exploration)   │
    │  ┌─────────┬─────────┬─────────┐          │
    │  │ Agent A │ Agent B │ Agent C │          │
    │  │ (logs)  │ (config)│ (code)  │          │
    │  └─────────┴─────────┴─────────┘          │
    │          └──────┬──────┘                  │
    │       [Barrier: Wait for all]             │
    │                 │                         │
    │  Stage 2: ANALYZE (Parallel Analysis)     │
    │  ┌─────────┬─────────┐                    │
    │  │ Agent D │ Agent E │                    │
    │  │(patterns)│(anomalies)                  │
    │  └─────────┴─────────┘                    │
    │          └──────┬──────┘                  │
    │       [Barrier: Wait for all]             │
    │                 │                         │
    │  Stage 3: SYNTHESIZE (Single Agent)       │
    │  ┌─────────────────────┐                  │
    │  │     Agent F         │                  │
    │  │   (consolidate)     │                  │
    │  └─────────────────────┘                  │
    │                 │                         │
    └─────────────────┼─────────────────────────┘
                      │
                      ▼
              Final Output
```

---

## Process Definition with execution_mode

Processes can now specify execution modes:

```yaml
Process:
  fields:
    # ... existing fields ...

    execution_mode:
      type: enum
      values:
        - sequential      # Default: step → step → step
        - parallel        # All steps run simultaneously
        - pipeline        # Stages sequential, within-stage parallel
        - adaptive        # Claude decides based on dependencies
      default: sequential

    stages:
      type: "Stage[]"
      required: false
      description: "For pipeline mode: ordered stages with parallel agents"
```

---

## Stage Schema

```yaml
Stage:
  description: "A phase in a pipeline with parallel agents"

  fields:
    name:
      type: string
      required: true

    description:
      type: string
      required: false

    agents:
      type: "Agent[]"
      required: true
      max_length: 10
      description: "Agents to run in parallel within this stage"

    barrier:
      type: enum
      values:
        - all_complete    # Default: wait for all agents
        - any_complete    # Proceed when first completes
        - majority        # Proceed when >50% complete
        - quorum          # Proceed when N agents complete
      default: all_complete

    quorum_count:
      type: number
      required: false
      description: "For barrier=quorum: how many agents needed"

    timeout:
      type: number
      required: false
      description: "Stage timeout in ms"

    on_timeout:
      type: enum
      values:
        - fail            # Fail the pipeline
        - continue        # Use partial results
        - retry           # Retry failed agents
      default: fail

    output:
      type: "Message[]"
      required: false
      description: "Combined output from stage agents"
```

---

## /analysis with Pipeline Parallel

The `/analysis` process enhanced with pipeline parallelism:

```yaml
analysis:
  execution_mode: pipeline

  stages:
    - name: explore
      description: "Parallel exploration of different aspects"
      agents:
        - name: code_explorer
          domain: code
          prompt: "Find code patterns and structure"
        - name: doc_explorer
          domain: documentation
          prompt: "Find relevant documentation"
        - name: test_explorer
          domain: testing
          prompt: "Find test patterns and coverage"
      barrier: all_complete

    - name: what-if
      description: "Parallel alternative analysis"
      agents:
        - name: approach_a
          prompt: "Analyze approach A (pros/cons)"
        - name: approach_b
          prompt: "Analyze approach B (pros/cons)"
        - name: approach_c
          prompt: "Analyze approach C (pros/cons)"
      barrier: all_complete
      input_from: explore  # Uses explore stage output

    - name: validate
      description: "Parallel validation of approaches"
      agents:
        - name: validate_approach_a
          prompt: "Verify approach A claims"
        - name: validate_approach_b
          prompt: "Verify approach B claims"
      barrier: all_complete
      input_from: what-if

    - name: consolidate
      description: "Single agent synthesis"
      agents:
        - name: synthesizer
          prompt: "Synthesize all findings into recommendation"
      barrier: all_complete
      input_from: [validate]
```

---

## Data Flow Between Stages

### Output Aggregation

Each stage produces aggregated output for the next stage:

```yaml
stage_output_aggregation:
  mode: union
  format: |
    ## Stage: {stage_name} Complete

    ### Agent Outputs:
    {for each agent}
    #### {agent.name}
    {agent.output}
    {end for}

    ### Summary:
    {auto_summarize(agent_outputs)}
```

### Input Injection

Next stage receives previous stage output:

```yaml
input_injection:
  template: |
    ## Context from {previous_stage}
    {previous_stage.output}

    ## Your Task
    {agent.prompt}
```

---

## Barrier Synchronization

### all_complete (Default)

```
Stage N:  Agent1 ──────────────────┐
          Agent2 ────────────┐     │
          Agent3 ──────┐     │     │
                       │     │     │
                       ▼     ▼     ▼
                    [Barrier: Wait for ALL]
                              │
                              ▼
                         Stage N+1
```

### any_complete (Racing)

```
Stage N:  Agent1 ──────────────────┐
          Agent2 ────────────┐     X (not used)
          Agent3 ──────┐     X     X (not used)
                       │
                       ▼
                [Use first result]
                       │
                       ▼
                  Stage N+1
```

### majority (Democratic)

```
Stage N:  Agent1 ──────────────────┐
          Agent2 ────────────┐     │
          Agent3 ──────┐     │     X (too slow, skip)
                       │     │
                       ▼     ▼
              [2/3 = majority reached]
                       │
                       ▼
                  Stage N+1
```

---

## Example: Bug Investigation Pipeline

```yaml
bug_hunt_pipeline:
  execution_mode: pipeline

  stages:
    - name: observe
      description: "Gather evidence in parallel"
      agents:
        - name: log_observer
          prompt: "Extract relevant log entries"
        - name: trace_observer
          prompt: "Extract stack traces and error messages"
        - name: state_observer
          prompt: "Capture system state at time of bug"
      barrier: all_complete

    - name: trace
      description: "Trace causality in parallel"
      agents:
        - name: backward_tracer
          prompt: "Trace backward: what caused this state?"
        - name: forward_tracer
          prompt: "Trace forward: what are the effects?"
      barrier: all_complete
      input_from: observe

    - name: hypothesis
      description: "Generate hypotheses in parallel"
      agents:
        - name: hypothesis_a
          prompt: "Hypothesize: code bug"
        - name: hypothesis_b
          prompt: "Hypothesize: configuration issue"
        - name: hypothesis_c
          prompt: "Hypothesize: external dependency"
      barrier: all_complete
      input_from: trace

    - name: validate
      description: "Test hypotheses in parallel"
      agents:
        - name: validator_a
          prompt: "Test code bug hypothesis"
        - name: validator_b
          prompt: "Test configuration hypothesis"
        - name: validator_c
          prompt: "Test dependency hypothesis"
      barrier: all_complete
      input_from: hypothesis
```

---

## Execution Trace

```
Pipeline: bug_hunt started
├── Stage: observe
│   ├── [PARALLEL] Launching 3 agents...
│   ├── log_observer: COMPLETED (2.3s)
│   ├── trace_observer: COMPLETED (1.8s)
│   ├── state_observer: COMPLETED (3.1s)
│   └── [BARRIER] All complete, proceeding
│
├── Stage: trace
│   ├── [PARALLEL] Launching 2 agents...
│   ├── backward_tracer: COMPLETED (4.2s)
│   ├── forward_tracer: COMPLETED (3.5s)
│   └── [BARRIER] All complete, proceeding
│
├── Stage: hypothesis
│   ├── [PARALLEL] Launching 3 agents...
│   ├── hypothesis_a: COMPLETED (2.1s)
│   ├── hypothesis_b: COMPLETED (1.9s)
│   ├── hypothesis_c: COMPLETED (2.4s)
│   └── [BARRIER] All complete, proceeding
│
├── Stage: validate
│   ├── [PARALLEL] Launching 3 agents...
│   ├── validator_a: COMPLETED (5.2s) → CONFIRMED
│   ├── validator_b: COMPLETED (4.8s) → REJECTED
│   ├── validator_c: COMPLETED (6.1s) → REJECTED
│   └── [BARRIER] All complete
│
└── Pipeline: bug_hunt COMPLETED
    Result: Code bug confirmed (hypothesis A validated)
    Total time: 31.4s (vs ~120s sequential)
    Speedup: 3.8x
```

---

## Benefits

1. **Ordered Execution**: Stages enforce logical ordering
2. **Parallel Efficiency**: Multiple agents within stages
3. **Clear Data Flow**: Stage outputs feed next stage
4. **Flexible Barriers**: Control synchronization behavior
5. **Fault Tolerance**: Can continue with partial results

---

## Constraints

1. **Stage Ordering**: Stages always sequential
2. **Max 10 Agents**: Per stage (Claude Code limit)
3. **Barrier Overhead**: Synchronization adds latency
4. **Memory**: All stage outputs must fit in context

---

## Integration with Process Type

Add execution_mode to existing Process definitions:

```yaml
# In metadata.yaml, update processes section
processes:
  analysis:
    execution_mode: pipeline  # NEW
    stages:
      - name: explore
        parallel_agents: 3
      - name: what-if
        parallel_agents: 3
      - name: validate
        parallel_agents: 2
      - name: consolidate
        parallel_agents: 1
    # Original steps become stage names:
    steps: [explore, what-if, validate, consolidate]

  bug-hunt:
    execution_mode: pipeline  # NEW
    stages:
      - name: observe
        parallel_agents: 3
      - name: trace
        parallel_agents: 2
      - name: hypothesis
        parallel_agents: 3
      - name: validate
        parallel_agents: 3
    steps: [observe, trace, hypothesis, validate]
```

---

## Related Patterns

- **Parallel Explore** - Simpler, no stages
- **Scatter-Gather** - Single parallel phase
- **Supervisor-Worker** - Hierarchical, no stages

---

## References

- [Kernel Schema: Process, Stage](.claude/kernel/schema.yaml)
- [Commands Metadata: processes](.claude/commands/metadata.yaml)
- [Principle #27: Commands as Strategy Modes](CLAUDE.md)
