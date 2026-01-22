# Scatter-Gather Pattern

**Category**: Multi-Agent Orchestration
**Status**: Implemented
**Created**: 2026-01-22

---

## Overview

The Scatter-Gather Pattern distributes verification work across multiple specialized agents (scatter), then consolidates their findings into a unified report (gather). This is the recommended pattern for `/validate` and verification commands.

Key characteristics:
- **Scatter**: Partition verification by domain/layer/aspect
- **Gather**: Structured aggregation with conflict resolution
- **Typed Output**: Each agent produces a ValidationResult message

---

## Pattern Structure

```
                    SUPERVISOR (Claude)
                          │
    ┌─────────────────────┼─────────────────────┐
    │                     │                     │
    │  1. Identify verification layers          │
    │  2. Create agent per layer                │
    │  3. Define output schema                  │
    │                     │                     │
    └─────────────────────┼─────────────────────┘
                          │
         SCATTER PHASE (Parallel Execution)
         ┌────────────────┼────────────────┐
         │                │                │
         ▼                ▼                ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │ Layer 1  │    │ Layer 2  │    │ Layer 3  │
    │ Agent    │    │ Agent    │    │ Agent    │
    │ (e.g.    │    │ (e.g.    │    │ (e.g.    │
    │ Elements)│    │ Behavior)│    │ Spatial) │
    └──────────┘    └──────────┘    └──────────┘
         │                │                │
         ▼                ▼                ▼
    ┌──────────┐    ┌──────────┐    ┌──────────┐
    │Validation│    │Validation│    │Validation│
    │ Result   │    │ Result   │    │ Result   │
    │ (typed)  │    │ (typed)  │    │ (typed)  │
    └──────────┘    └──────────┘    └──────────┘
         │                │                │
         └────────────────┼────────────────┘
                          │
              GATHER PHASE (Aggregation)
                          │
                          ▼
            ┌──────────────────────────┐
            │  Consolidation Agent     │
            │                          │
            │  - Merge ValidationResults│
            │  - Calculate overall delta│
            │  - Identify conflicts    │
            │  - Produce final report  │
            └──────────────────────────┘
                          │
                          ▼
              ┌──────────────────┐
              │ Unified Report   │
              │ - Overall: PASS/FAIL│
              │ - Per-layer deltas │
              │ - Conflicts found  │
              │ - Recommendations  │
              └──────────────────┘
```

---

## ValidationResult Schema

Each verification agent produces a typed ValidationResult:

```yaml
ValidationResult:
  type: Message
  tuple_binding:
    slot: Check
    effect: verify

  fields:
    layer:
      type: string
      description: "Which layer this validates (elements, appearance, spatial, behavior)"

    status:
      type: enum
      values: [pass, fail, partial, unknown]

    delta:
      type: number
      range: [0.0, 1.0]
      description: "0.0 = identical, 1.0 = completely different"

    evidence:
      type: Evidence[]
      description: "Supporting evidence for the verdict"

    findings:
      type: Finding[]
      description: "Specific issues or observations"

    confidence:
      type: number
      range: [0.0, 1.0]
      description: "How confident is this assessment"

    recommendations:
      type: string[]
      description: "Suggested fixes if status != pass"
```

---

## Domain-Specific Agents

### Website Sameness Verification

```yaml
sameness_scatter_agents:
  - name: elements_agent
    layer: elements
    weight: 0.1
    prompt: |
      Verify DOM structure matches between original and clone.
      Produce: ValidationResult with element count diff, missing elements, extra elements.

  - name: appearance_agent
    layer: appearance
    weight: 0.3
    prompt: |
      Verify visual styling matches between original and clone.
      Check: colors, fonts, spacing, borders, shadows.
      Produce: ValidationResult with CSS property differences.

  - name: spatial_agent
    layer: spatial
    weight: 0.2
    prompt: |
      Verify element positioning and relationships match.
      Check: above/below, inside/outside, overlapping, alignment.
      Produce: ValidationResult with spatial relationship differences.

  - name: behavior_agent
    layer: behavior
    weight: 0.4
    critical: true
    prompt: |
      REQUIRES RUNTIME TESTING with Playwright.
      Verify interactions, animations, scroll behaviors match.
      Produce: ValidationResult with behavioral differences.
```

### API Verification

```yaml
api_scatter_agents:
  - name: contract_agent
    layer: contract
    prompt: "Verify schema matches OpenAPI spec. Check types, required fields."

  - name: behavior_agent
    layer: behavior
    prompt: "Execute test requests. Verify responses match expected."

  - name: edge_case_agent
    layer: edge_cases
    prompt: "Test boundary conditions. Invalid inputs, large payloads."

  - name: performance_agent
    layer: performance
    prompt: "Measure latency, throughput. Compare to SLA."
```

### Deployment Verification

```yaml
deployment_scatter_agents:
  - name: config_agent
    layer: config
    prompt: "Verify environment variables set correctly."

  - name: infra_agent
    layer: infrastructure
    prompt: "Verify VPC, security groups, IAM roles."

  - name: service_agent
    layer: service
    prompt: "Verify health endpoints respond."

  - name: observability_agent
    layer: observability
    prompt: "Verify logs and traces appear in CloudWatch."
```

---

## Gather Phase: Aggregation

The gather phase consolidates all ValidationResults:

```yaml
gather_algorithm:
  inputs:
    - validation_results: ValidationResult[]
    - weights: Map<layer, number>

  steps:
    1_collect:
      action: "Collect all ValidationResults"
      check: "No missing layers"

    2_calculate_delta:
      action: "Weighted average of layer deltas"
      formula: "Σ(weight[layer] × delta[layer])"

    3_determine_status:
      action: "Overall status from layer statuses"
      rules:
        - if: "any critical layer = fail"
          then: "overall = fail"
        - if: "all layers = pass"
          then: "overall = pass"
        - else: "overall = partial"

    4_identify_conflicts:
      action: "Find contradictory findings across layers"
      example: "elements_agent says button exists, behavior_agent says button doesn't respond"

    5_merge_recommendations:
      action: "Combine and deduplicate recommendations"
      priority: "Sort by layer weight"

  output:
    type: UnifiedValidationReport
    fields:
      overall_status: "pass | fail | partial"
      overall_delta: number
      per_layer_results: ValidationResult[]
      conflicts: Conflict[]
      recommendations: string[]
```

---

## Integration with /validate

The `/validate` command can use scatter-gather for domain-polymorphic verification:

```yaml
validate_with_scatter_gather:
  description: "Enhanced validate using scatter-gather pattern"

  domain_detection:
    patterns:
      "replicate|clone|same": website
      "api|endpoint": api
      "deploy|release": deployment

  execution:
    1_detect_domain:
      action: "Identify domain from task"

    2_select_agents:
      action: "Load domain-specific scatter agents"
      source: "investigative_processes[domain]"

    3_scatter:
      action: "Launch agents in parallel"
      mode: "Single message with multiple Task calls"

    4_gather:
      action: "Consolidate ValidationResults"
      algorithm: "gather_algorithm"

    5_report:
      action: "Produce unified report"
      output: "Check slot in ThinkingTuple"
```

---

## Example: Sameness Verification

```
Task: "Verify clone matches original site"

SCATTER PHASE:
  ┌─────────────────────────────────────────────────────────────┐
  │ Agent 1 (Elements)                                          │
  │ - Count: original=47 elements, clone=47 elements ✓         │
  │ - Missing: none                                             │
  │ - Extra: none                                               │
  │ - Delta: 0.00                                               │
  │ - Status: PASS                                              │
  └─────────────────────────────────────────────────────────────┘
  ┌─────────────────────────────────────────────────────────────┐
  │ Agent 2 (Appearance)                                        │
  │ - Color differences: 2 (button hover state)                 │
  │ - Font differences: 0                                       │
  │ - Spacing differences: 1 (section margin)                   │
  │ - Delta: 0.05                                               │
  │ - Status: PARTIAL                                           │
  └─────────────────────────────────────────────────────────────┘
  ┌─────────────────────────────────────────────────────────────┐
  │ Agent 3 (Spatial)                                           │
  │ - Layout differences: 0                                     │
  │ - Overlap issues: 0                                         │
  │ - Delta: 0.00                                               │
  │ - Status: PASS                                              │
  └─────────────────────────────────────────────────────────────┘
  ┌─────────────────────────────────────────────────────────────┐
  │ Agent 4 (Behavior) [CRITICAL - Runtime tested]              │
  │ - Animations: 3/3 working ✓                                 │
  │ - Hover effects: 2/3 working (button.cta missing)          │
  │ - Scroll behaviors: 2/2 working ✓                          │
  │ - Delta: 0.08                                               │
  │ - Status: PARTIAL                                           │
  └─────────────────────────────────────────────────────────────┘

GATHER PHASE:
  Overall Delta = 0.1×0.00 + 0.3×0.05 + 0.2×0.00 + 0.4×0.08 = 0.047
  Overall Status = PARTIAL (behavior layer not fully passing)

  Recommendations:
  1. Fix button.cta hover effect (behavior layer)
  2. Adjust section margin (appearance layer)
```

---

## Conflict Detection

The gather phase identifies contradictions:

```yaml
conflict_types:
  - name: existence_conflict
    description: "One agent says X exists, another says X doesn't behave"
    example:
      elements_agent: "button.cta exists"
      behavior_agent: "button.cta doesn't respond to click"
    resolution: "Trust behavior agent (runtime > static)"

  - name: measurement_conflict
    description: "Agents report different values for same property"
    example:
      appearance_agent: "font-size: 16px"
      spatial_agent: "text appears larger than expected"
    resolution: "Investigate rendering vs computed styles"

  - name: scope_conflict
    description: "Agents tested different scopes"
    example:
      agent_1: "Tested homepage only"
      agent_2: "Tested all pages"
    resolution: "Align scope before merging"
```

---

## Benefits

1. **Parallelism**: Verification layers run concurrently
2. **Specialization**: Each agent focuses on one concern
3. **Typed Output**: ValidationResult schema enables automated aggregation
4. **Conflict Detection**: Identifies contradictions between layers
5. **Weighted Aggregation**: Different layers contribute proportionally
6. **Extensibility**: Add new layers by adding agents

---

## Constraints

1. **Agent Limit**: Max 10 concurrent agents (Claude Code limit)
2. **Layer Independence**: Layers should be independently verifiable
3. **Schema Compliance**: All agents must produce ValidationResult
4. **Runtime for Behavior**: Layer 4 (behavior) requires actual execution

---

## Related Patterns

- **Parallel Explore** - Simpler pattern without typed aggregation
- **Pipeline** - Sequential stages, not parallel layers
- **Supervisor-Worker** - Hierarchical, not flat parallel

---

## References

- [Kernel Schema: investigative_processes](.claude/kernel/schema.yaml)
- [Commands Metadata: validate, sameness](.claude/commands/metadata.yaml)
- [Principle #25: Universal Property Verification](CLAUDE.md)
