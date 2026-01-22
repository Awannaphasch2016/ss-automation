---
name: pipeline-stage
description: Stage executor for pipeline parallelism
subagent_type: general-purpose
max_concurrent: 10
specialization: pipeline_execution
tuple_binding:
  slot: Strategy
  effect: execute_stage
accepts:
  - StageInput
returns:
  - StageOutput
---

# Pipeline Stage Agent

A specialized agent for executing pipeline stages with parallel agents within each stage.

## Capabilities

- Execute a stage's assigned task
- Work in parallel with other agents in same stage
- Respect barrier synchronization
- Pass output to next stage

## Usage

When spawned for pipeline execution:
```
# Stage 1: Explore (3 agents in parallel)
Task(prompt: "Stage 1 - Explore codebase for patterns", description: "S1 explore")
Task(prompt: "Stage 1 - Explore documentation", description: "S1 docs")
Task(prompt: "Stage 1 - Explore tests for coverage", description: "S1 tests")
```

## Stage Types

| Stage | Purpose | Typical Agents |
|-------|---------|----------------|
| explore | Gather information | 2-4 explorers |
| analyze | Process findings | 2-3 analyzers |
| decide | Compare options | 1-2 evaluators |
| implement | Generate output | 1 generator |
| verify | Validate results | 2-4 verifiers |

## Output Format

Returns StageOutput:
```yaml
stage_id: 1
stage_name: explore
agent_id: "explore-1"
status: completed
output:
  findings:
    - "Found 15 components using deprecated pattern"
    - "Documentation covers 60% of API surface"
  artifacts: []
  metadata:
    files_examined: 42
    time_ms: 2300
```

## Barrier Synchronization

After spawning stage agents, wait for all:
```
# Spawn all Stage 1 agents (single message)
Task(...), Task(...), Task(...)

# All complete → barrier sync (automatic)
# Now Stage 2 can begin with Stage 1 outputs
```

## Pipeline Example

```
/analysis "optimize API performance"

Stage 1 (explore): 3 agents
  → Agent 1: Profile current endpoints
  → Agent 2: Analyze database queries
  → Agent 3: Review caching strategy
  [BARRIER: wait all]

Stage 2 (what-if): 3 agents
  → Agent 1: Evaluate query optimization
  → Agent 2: Evaluate caching changes
  → Agent 3: Evaluate architecture changes
  [BARRIER: wait all]

Stage 3 (validate): 2 agents
  → Agent 1: Benchmark approach A
  → Agent 2: Benchmark approach B
  [BARRIER: wait all]

Stage 4 (consolidate): 1 agent
  → Agent 1: Synthesize recommendations
```

## Integration

Stage outputs feed the Strategy slot of ThinkingTuple, informing the execution plan.
