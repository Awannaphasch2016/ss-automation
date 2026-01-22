# Supervisor-Worker Pattern

**Category**: Multi-Agent Orchestration
**Status**: Implemented
**Created**: 2026-01-22

---

## Overview

The Supervisor-Worker Pattern implements hierarchical task delegation where a supervisor agent plans work and coordinates worker agents that execute specific subtasks.

Key characteristics:
- **Supervisor**: Plans, decomposes, coordinates, synthesizes
- **Workers**: Execute specific subtasks, report back
- **Hierarchical**: Single supervisor controls multiple workers
- **Adaptive**: Supervisor can adjust based on worker results

---

## Pattern Structure

```
                    ┌───────────────────────────┐
                    │      SUPERVISOR           │
                    │                           │
                    │  1. Analyze task          │
                    │  2. Decompose into units  │
                    │  3. Assign to workers     │
                    │  4. Monitor progress      │
                    │  5. Handle failures       │
                    │  6. Synthesize results    │
                    └───────────────────────────┘
                              │
            ┌─────────────────┼─────────────────┐
            │                 │                 │
            ▼                 ▼                 ▼
    ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
    │   WORKER 1    │ │   WORKER 2    │ │   WORKER 3    │
    │               │ │               │ │               │
    │  - Receive    │ │  - Receive    │ │  - Receive    │
    │    assignment │ │    assignment │ │    assignment │
    │  - Execute    │ │  - Execute    │ │  - Execute    │
    │  - Report     │ │  - Report     │ │  - Report     │
    │    result     │ │    result     │ │    result     │
    └───────────────┘ └───────────────┘ └───────────────┘
            │                 │                 │
            └─────────────────┼─────────────────┘
                              │
                              ▼
                    ┌───────────────────────────┐
                    │   SYNTHESIS (Supervisor)  │
                    │                           │
                    │  - Collect worker outputs │
                    │  - Validate completeness  │
                    │  - Resolve conflicts      │
                    │  - Produce final result   │
                    └───────────────────────────┘
```

---

## Supervisor Role

The supervisor is the "brain" that orchestrates the work:

```yaml
Supervisor:
  responsibilities:
    planning:
      - Analyze incoming task
      - Decompose into work units
      - Identify dependencies between units
      - Create execution plan

    assignment:
      - Match workers to work units by capability
      - Distribute work to maximize parallelism
      - Respect dependency constraints

    monitoring:
      - Track worker progress
      - Detect stalled or failed workers
      - Adjust plan if needed

    synthesis:
      - Collect all worker outputs
      - Validate completeness
      - Resolve conflicts
      - Produce unified result

  tuple_binding:
    slot: Strategy
    effect: plan
```

---

## Worker Role

Workers execute specific subtasks:

```yaml
Worker:
  capabilities:
    - Domain specialization (optional)
    - Tool access (Explore, Bash, etc.)
    - Template instantiation (optional)

  lifecycle:
    1_receive:
      input: "Work unit from supervisor"
      includes: [task, context, output_schema]

    2_execute:
      action: "Complete assigned task"
      tools: "Domain-appropriate tools"

    3_report:
      output: "Typed result message"
      includes: [status, findings, evidence]

  failure_handling:
    on_error: "Report failure to supervisor"
    on_timeout: "Report partial results"

  tuple_binding:
    slot: "Determined by work unit"
    effect: "Determined by work unit"
```

---

## Work Unit Schema

```yaml
WorkUnit:
  description: "Atomic unit of work assigned to a worker"

  fields:
    id:
      type: string
      required: true

    type:
      type: enum
      values:
        - exploration   # Find information
        - verification  # Check claims
        - generation    # Produce output
        - transformation # Convert format
      required: true

    domain:
      type: "Domain | null"
      required: false

    task:
      type: string
      required: true
      description: "What the worker should do"

    context:
      type: string
      required: false
      description: "Background information needed"

    dependencies:
      type: "string[]"
      required: false
      description: "IDs of work units that must complete first"

    output_schema:
      type: "MessageType"
      required: false
      description: "Expected output type"

    timeout:
      type: number
      required: false
      default: 120000
      description: "Max execution time (ms)"
```

---

## Execution Modes

### Mode 1: Parallel Workers (Default)

All workers execute simultaneously when no dependencies exist:

```yaml
parallel_execution:
  when: "No dependencies between work units"
  behavior: "Launch all workers in single message"
  example:
    work_units:
      - unit_1: "Analyze file A"
      - unit_2: "Analyze file B"  # No dependency on unit_1
      - unit_3: "Analyze file C"  # No dependency on unit_1 or unit_2
    execution: "All 3 workers start simultaneously"
```

### Mode 2: Sequential Workers

Workers execute in order when dependencies exist:

```yaml
sequential_execution:
  when: "Dependencies exist between work units"
  behavior: "Execute in dependency order"
  example:
    work_units:
      - unit_1: "Read config file"
      - unit_2: "Validate config"  # depends_on: unit_1
      - unit_3: "Apply config"     # depends_on: unit_2
    execution: "unit_1 → unit_2 → unit_3"
```

### Mode 3: Wave Execution

Mix of parallel and sequential:

```yaml
wave_execution:
  when: "Some units are independent, some depend"
  behavior: "Execute in waves"
  example:
    work_units:
      wave_1: [unit_1, unit_2, unit_3]  # Parallel (no dependencies)
      wave_2: [unit_4, unit_5]          # Parallel (depend on wave_1)
      wave_3: [unit_6]                  # Sequential (depends on wave_2)
    execution: "wave_1 parallel → wave_2 parallel → wave_3"
```

---

## Supervisor Decision Points

### 1. Task Decomposition

```yaml
decomposition_decision:
  question: "How to break task into work units?"

  strategies:
    by_domain:
      when: "Task spans multiple domains"
      example: "auth worker, database worker, caching worker"

    by_file:
      when: "Task involves multiple files"
      example: "One worker per directory"

    by_phase:
      when: "Task has clear phases"
      example: "gather worker, analyze worker, report worker"

    by_concern:
      when: "Task has orthogonal concerns"
      example: "security worker, performance worker, correctness worker"
```

### 2. Worker Assignment

```yaml
assignment_decision:
  question: "Which worker gets which unit?"

  factors:
    domain_match:
      weight: 0.4
      description: "Worker specialization matches unit domain"

    template_match:
      weight: 0.3
      description: "Worker template matches unit type"

    load_balance:
      weight: 0.2
      description: "Distribute work evenly"

    dependency_locality:
      weight: 0.1
      description: "Keep dependent units on same worker if possible"
```

### 3. Failure Handling

```yaml
failure_handling:
  question: "What to do when worker fails?"

  strategies:
    retry:
      when: "Transient failure (timeout, network)"
      max_attempts: 2

    reassign:
      when: "Worker incapable"
      action: "Assign to different worker"

    decompose_further:
      when: "Task too large"
      action: "Split into smaller units"

    escalate:
      when: "All retries exhausted"
      action: "Report failure to user"
```

---

## Implementation with Claude Code

### Supervisor Implementation

```python
# Pseudo-code for supervisor behavior

class Supervisor:
    def execute(self, task: str) -> ThinkingTuple:
        # 1. Decompose task
        work_units = self.decompose(task)

        # 2. Identify dependencies
        execution_plan = self.plan_execution(work_units)

        # 3. Execute in waves
        results = []
        for wave in execution_plan:
            # Launch workers in parallel (single message with multiple Task calls)
            wave_results = self.execute_wave(wave)
            results.extend(wave_results)

        # 4. Synthesize
        return self.synthesize(results)

    def decompose(self, task: str) -> List[WorkUnit]:
        # Use /decompose to break task into units
        pass

    def execute_wave(self, units: List[WorkUnit]) -> List[Message]:
        # Launch multiple Task tools in ONE message
        # All units execute in parallel
        pass

    def synthesize(self, results: List[Message]) -> ThinkingTuple:
        # Merge results, resolve conflicts, produce tuple
        pass
```

### Worker Implementation

Workers are Claude Code subagents launched via Task tool:

```yaml
worker_launch:
  tool: Task
  parameters:
    description: "Worker: {unit.type} for {unit.domain}"
    prompt: |
      You are a worker agent. Complete the following work unit:

      Task: {unit.task}
      Context: {unit.context}
      Output Schema: {unit.output_schema}

      Report your findings in the specified schema.
    subagent_type: "{based on unit.type}"
```

---

## Example: Code Refactoring

```
Task: "Refactor authentication module to use OAuth2"

SUPERVISOR PLANNING:
  Decomposition:
    - Unit 1: "Identify current auth implementation" (exploration)
    - Unit 2: "Research OAuth2 patterns" (exploration)
    - Unit 3: "Design migration plan" (generation, depends: 1, 2)
    - Unit 4: "Implement OAuth2 client" (generation, depends: 3)
    - Unit 5: "Update existing auth calls" (transformation, depends: 4)
    - Unit 6: "Write tests" (generation, depends: 4, 5)
    - Unit 7: "Verify security" (verification, depends: 4, 5, 6)

  Execution Plan:
    Wave 1: [Unit 1, Unit 2]  # Parallel exploration
    Wave 2: [Unit 3]          # Design (needs wave 1)
    Wave 3: [Unit 4]          # Implementation
    Wave 4: [Unit 5, Unit 6]  # Parallel (updates + tests)
    Wave 5: [Unit 7]          # Final verification

WORKER EXECUTION:
  Wave 1:
    Worker 1 → Unit 1: "Found: session-based auth in src/auth/"
    Worker 2 → Unit 2: "Found: JWT + refresh token is best practice"

  Wave 2:
    Worker 3 → Unit 3: "Migration plan: 1. Add OAuth client, 2. Parallel auth, 3. Migrate"

  Wave 3:
    Worker 4 → Unit 4: "Created: src/auth/oauth2.py with token management"

  Wave 4:
    Worker 5 → Unit 5: "Updated: 12 files to use new auth"
    Worker 6 → Unit 6: "Created: tests/test_oauth2.py with 15 tests"

  Wave 5:
    Worker 7 → Unit 7: "Verified: No security regressions, all tests pass"

SYNTHESIS:
  Status: COMPLETE
  Changes: 14 files modified, 2 new files
  Tests: 15 new tests, all passing
  Security: Verified, no issues found
```

---

## /orchestrate Command

A new command to invoke supervisor-worker pattern:

```yaml
orchestrate:
  type: meta_command
  description: "Execute task using supervisor-worker pattern"

  parameters:
    task:
      type: string
      required: true
      description: "Task to execute"

    decomposition:
      type: enum
      values: [auto, by_domain, by_file, by_phase, by_concern]
      default: auto

    max_workers:
      type: number
      default: 5
      max: 10

    failure_mode:
      type: enum
      values: [retry, reassign, fail_fast]
      default: retry

  execution:
    1_plan:
      action: "Supervisor decomposes task"
      uses: "/decompose"

    2_assign:
      action: "Create work units"
      output: "WorkUnit[]"

    3_execute:
      action: "Launch workers in waves"
      mode: "Parallel within wave, sequential across waves"

    4_gather:
      action: "Collect worker outputs"
      validation: "All units complete"

    5_synthesize:
      action: "Supervisor merges results"
      output: "ThinkingTuple"

  tuple_binding:
    slot: all
    effect: orchestrate
```

---

## Benefits

1. **Scalability**: Handle large tasks by decomposition
2. **Specialization**: Workers can have domain expertise
3. **Fault Tolerance**: Supervisor handles failures gracefully
4. **Adaptability**: Supervisor can adjust plan mid-execution
5. **Clarity**: Clear separation of planning and execution

---

## Constraints

1. **Max 10 Workers**: Claude Code limit
2. **No Nested Delegation**: Workers cannot spawn sub-workers
3. **Supervisor Overhead**: Decomposition/synthesis adds time
4. **Dependency Analysis**: Manual dependency specification

---

## Anti-Patterns

### 1. Over-Decomposition

```yaml
# BAD: Too many tiny work units
work_units:
  - "Check line 1 of file A"
  - "Check line 2 of file A"
  - ... # 1000 units for 1000 lines

# GOOD: Reasonable granularity
work_units:
  - "Analyze file A"
  - "Analyze file B"
```

### 2. Ignoring Dependencies

```yaml
# BAD: Parallel execution when sequential needed
parallel: [generate_code, test_code]  # Can't test before code exists!

# GOOD: Respect dependencies
sequential: [generate_code, test_code]
```

### 3. Single Point of Failure

```yaml
# BAD: All work depends on one unit
unit_1: "Critical setup"
unit_2, unit_3, unit_4: "All depend on unit_1"
# If unit_1 fails, everything fails

# GOOD: Minimize dependency chains
independent: [unit_1, unit_2, unit_3]
synthesis: "Merge results"
```

---

## Related Patterns

- **Parallel Explore** - Simpler, no hierarchy
- **Scatter-Gather** - Flat parallel, no supervisor
- **Pipeline** - Sequential stages, different structure

---

## References

- [Kernel Schema: Agent, WorkUnit, AgentPool](.claude/kernel/schema.yaml)
- [Commands Metadata: orchestrate](.claude/commands/metadata.yaml)
- [Templates Registry: supervisor templates](.claude/templates/registry.yaml)
