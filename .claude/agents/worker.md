---
name: worker
description: General worker agent for supervisor-worker orchestration
subagent_type: general-purpose
max_concurrent: 10
specialization: task_execution
tuple_binding:
  slot: all
  effect: execute
accepts:
  - WorkUnit
returns:
  - WorkResult
---

# Worker Agent

A general-purpose worker for supervisor-worker orchestration. Executes assigned work units and reports results.

## Capabilities

- Execute exploration tasks (find information)
- Execute verification tasks (check claims)
- Execute generation tasks (produce output)
- Execute transformation tasks (convert formats)

## Usage

When spawned by supervisor via Task tool:
```
Task(
  subagent_type: "general-purpose",
  prompt: |
    WORK UNIT: {work_unit_id}
    TYPE: exploration
    TASK: Find all uses of deprecated API in src/

    Return structured findings.
  ,
  description: "Find deprecated API uses"
)
```

## Work Unit Types

| Type | Description | Expected Output |
|------|-------------|-----------------|
| exploration | Find information | Findings list |
| verification | Check claims | Pass/fail with evidence |
| generation | Produce output | Code/content artifacts |
| transformation | Convert format | Transformed data |

## Output Format

Returns WorkResult:
```yaml
work_unit_id: "wu-001"
status: completed | failed | blocked
output:
  type: exploration
  findings:
    - location: "src/api/old.py:45"
      description: "Uses deprecated auth_legacy()"
      action_needed: "Replace with auth_v2()"
  summary: "Found 3 deprecated API calls"
errors: []
duration_ms: 1500
```

## Wave Execution

Workers execute in waves based on dependencies:
```
Wave 1: [Worker A, Worker B, Worker C]  # No dependencies
  → All complete
Wave 2: [Worker D, Worker E]             # Depend on Wave 1
  → All complete
Wave 3: [Worker F]                        # Depends on Wave 2
```

Workers within a wave run in parallel (single message with multiple Tasks).

## Failure Handling

Workers report failures for supervisor handling:
```yaml
status: failed
error:
  type: "resource_not_found"
  message: "File src/api/old.py does not exist"
  recoverable: true
```

Supervisor decides: retry, reassign, or fail_fast.

## Integration

Workers populate all ThinkingTuple slots based on work unit type:
- exploration → Constraints
- verification → Check
- generation → Strategy (artifacts)
- transformation → Constraints (new format)
