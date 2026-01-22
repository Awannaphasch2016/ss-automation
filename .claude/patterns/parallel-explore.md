# Parallel Explore Pattern

**Category**: Multi-Agent Orchestration
**Status**: Implemented
**Created**: 2026-01-22

---

## Overview

The Parallel Explore Pattern enables Claude to launch multiple specialized agents concurrently using the Task tool, then synthesize their results into a unified Thinking Tuple.

This is the simplest multi-agent pattern available in Claude Code and should be the first choice when:
- A task can be decomposed into independent subtasks
- Different perspectives or domains need to be explored
- Time efficiency matters (parallel execution is faster)

---

## Pattern Structure

```
                     SUPERVISOR (Claude)
                           │
    1. Decompose task into independent subtasks
    2. Launch Task agents in parallel (single message)
    3. Wait for all agents to complete
    4. Synthesize results into ThinkingTuple
                           │
         ┌─────────────────┼─────────────────┐
         │                 │                 │
         ▼                 ▼                 ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │ Agent 1  │    │ Agent 2  │    │ Agent 3  │
    │ (Explore)│    │ (Explore)│    │ (Explore)│
    │ subarea A│    │ subarea B│    │ subarea C│
    └──────────┘    └──────────┘    └──────────┘
         │                 │                 │
         └─────────────────┼─────────────────┘
                           │
                           ▼
              SYNTHESIS (Supervisor)
    - Route messages to tuple slots by binding
    - Merge results using MergeStrategy
    - Check for conflicts and resolve
    - Produce unified ThinkingTuple
```

---

## Implementation

### Step 1: Identify Decomposition Points

Before launching parallel agents, identify:
1. **Independent subtasks** - Can be executed without waiting for each other
2. **Domain boundaries** - Each agent can focus on one domain
3. **Output schema** - What each agent should produce

### Step 2: Launch Agents in Single Message

**CRITICAL**: To achieve parallelism, all Task tool calls must be in a SINGLE message.

```python
# Pseudo-code showing the pattern
# In practice, Claude uses XML tool calls

# BAD - Sequential (slow)
result1 = Task("explore auth")  # waits...
result2 = Task("explore db")    # then waits...
result3 = Task("explore cache") # then waits...

# GOOD - Parallel (fast)
# All three Task calls in ONE message
results = parallel([
    Task("explore auth"),
    Task("explore db"),
    Task("explore cache")
])
```

### Step 3: Synthesize Results

After agents complete, synthesize their outputs:

```yaml
synthesis:
  strategy: merge_by_slot
  steps:
    - Extract tuple_binding from each agent result
    - Group messages by slot (Constraints, Invariant, etc.)
    - Apply MergeStrategy for conflicts
    - Produce unified ThinkingTuple
```

---

## Use Cases

### 1. Multi-Domain Research

```yaml
task: "Research options for new feature"
agents:
  - domain: authentication
    focus: "OAuth vs JWT vs Session"
  - domain: database
    focus: "Postgres vs DynamoDB vs Aurora"
  - domain: caching
    focus: "Redis vs ElastiCache vs DynamoDB"
synthesis: "Combine all alternatives with cross-domain compatibility analysis"
```

### 2. Parallel Code Search

```yaml
task: "Find all usages of deprecated API"
agents:
  - scope: "src/**/*.py"
    pattern: "old_api_call"
  - scope: "tests/**/*.py"
    pattern: "old_api_call"
  - scope: "scripts/**/*.py"
    pattern: "old_api_call"
synthesis: "Aggregate all file locations, deduplicate"
```

### 3. Multi-Perspective Analysis

```yaml
task: "Analyze PR for issues"
agents:
  - perspective: security
    checklist: "OWASP Top 10"
  - perspective: performance
    checklist: "Big-O, N+1 queries"
  - perspective: testing
    checklist: "Coverage, edge cases"
synthesis: "Unified review with categorized findings"
```

---

## Constraints

1. **Max 10 concurrent agents** - Claude Code limit
2. **No agent nesting** - Agents cannot spawn sub-agents
3. **Context isolation** - Each agent has its own 200k context
4. **File-based communication** - Use files to pass data between agents
5. **No shared state** - Agents cannot directly communicate

---

## Integration with Thinking Tuple

The Parallel Explore pattern integrates with the Thinking Tuple Protocol:

```yaml
parallel_explore:
  tuple_slot: Constraints
  effect: expand

  routing:
    each_agent_produces: Message
    message.tuple_binding:
      slot: Constraints
      effect: expand

  synthesis:
    merge_strategy: union
    conflict_resolution: child_wins
    output: "Combined Constraints from all agents"
```

---

## Example Usage in Commands

### /explore (enhanced with parallel)

```yaml
explore_parallel:
  description: "Parallel exploration across domains"

  decomposition:
    if: "task spans multiple domains"
    then: "launch parallel agents per domain"
    else: "single agent exploration"

  agents:
    - subagent_type: Explore
      prompt: "domain-specific exploration"

  synthesis:
    merge: union
    output: ".claude/explorations/{task}-parallel.md"
```

---

## Anti-Patterns

### 1. Sequential When Parallel Possible

```yaml
# BAD: Tasks that could be parallel are run sequentially
Step 1: Explore auth options
Step 2: Explore database options  # doesn't depend on Step 1!
Step 3: Explore caching options   # doesn't depend on Step 1 or 2!

# GOOD: Independent tasks run in parallel
Parallel: [Explore auth, Explore database, Explore caching]
```

### 2. Over-Parallelization

```yaml
# BAD: Too many tiny agents (overhead exceeds benefit)
agents:
  - explore file1.py
  - explore file2.py
  - explore file3.py
  # ... 50 agents for 50 files

# GOOD: Reasonable batching
agents:
  - explore src/api/  # batch by directory
  - explore src/core/
  - explore src/utils/
```

### 3. Ignoring Dependencies

```yaml
# BAD: Agent B depends on Agent A's output
parallel:
  - Agent A: "Identify API endpoints"
  - Agent B: "Test all API endpoints"  # needs A's output!

# GOOD: Respect dependencies
sequential:
  - Agent A: "Identify API endpoints"
  - Agent B: "Test identified endpoints"
```

---

## Related Patterns

- **Scatter-Gather** - Parallel exploration with structured aggregation
- **Supervisor-Worker** - Hierarchical task delegation
- **Pipeline** - Sequential stages with parallel within stages

---

## References

- [Kernel Schema: orchestrate operation](.claude/kernel/schema.yaml)
- [Commands Metadata: explore](.claude/commands/metadata.yaml)
- [Templates Registry: explorer](.claude/templates/registry.yaml)
