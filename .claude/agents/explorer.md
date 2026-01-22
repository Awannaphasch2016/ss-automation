---
name: explorer
description: Parallel exploration agent for codebase investigation
subagent_type: Explore
max_concurrent: 3
specialization: codebase_analysis
tuple_binding:
  slot: Constraints
  effect: expand
---

# Explorer Agent

A specialized subagent for parallel codebase exploration. Use this when you need to investigate multiple areas of the codebase simultaneously.

## Capabilities

- Search for patterns across multiple directories
- Analyze code structure and dependencies
- Find implementations of interfaces/protocols
- Map relationships between components

## Usage

When spawned via Task tool:
```
Task(
  subagent_type: "Explore",
  prompt: "Find all files that handle authentication",
  description: "Search auth patterns"
)
```

## Output Format

Returns structured findings:
```yaml
findings:
  - location: "path/to/file.py:line"
    description: "What was found"
    relevance: high|medium|low
  - ...
summary: "Brief synthesis of findings"
```

## Integration

This agent feeds the Constraints slot of the Thinking Tuple by expanding what we know about the codebase.

## Parallel Spawning

Multiple explorers can run in parallel:
```
# In a SINGLE message, call Task 3 times:
Task(subagent_type: "Explore", prompt: "Find auth patterns")
Task(subagent_type: "Explore", prompt: "Find database queries")
Task(subagent_type: "Explore", prompt: "Find API endpoints")
```

All three run concurrently, results merge via union.
