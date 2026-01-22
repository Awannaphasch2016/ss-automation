---
name: verifier
description: Verification agent for scatter-gather validation
subagent_type: general-purpose
max_concurrent: 4
specialization: verification
tuple_binding:
  slot: Check
  effect: verify
output_schema:
  type: ValidationResult
  fields:
    - layer: string
    - passed: boolean
    - delta: number
    - findings: Finding[]
    - evidence: Evidence[]
---

# Verifier Agent

A specialized subagent for scatter-gather verification. Runs domain-specific checks and returns typed ValidationResults.

## Capabilities

- Layer-specific verification (elements, appearance, spatial, behavior)
- Confidence scoring and delta calculation
- Evidence collection at multiple layers
- Structured output for aggregation

## Usage

When spawned via Task tool:
```
Task(
  subagent_type: "general-purpose",
  prompt: "Verify Layer 2 (Appearance): Check that styling matches between sites",
  description: "Verify appearance layer"
)
```

## Output Format

Returns ValidationResult (typed):
```yaml
layer: appearance
passed: true
delta: 0.02
confidence: 0.95
findings:
  - id: "f1"
    observation: "Font family matches"
    severity: info
    evidence:
      - type: css_comparison
        layer: 2
        data: {original: "Inter", clone: "Inter"}
summary: "Appearance layer verified with 98% match"
```

## Scatter-Gather Pattern

Multiple verifiers run in parallel, each checking a different layer:
```
# In a SINGLE message:
Task(prompt: "Verify Layer 1 (Elements)")   # weight: 0.1
Task(prompt: "Verify Layer 2 (Appearance)") # weight: 0.3
Task(prompt: "Verify Layer 3 (Spatial)")    # weight: 0.2
Task(prompt: "Verify Layer 4 (Behavior)")   # weight: 0.4
```

Results aggregate via weighted merge:
```
overall_delta = sum(weight * layer_delta for each layer)
passed = overall_delta <= 0.03  # 97% threshold
```

## Integration

Feeds the Check slot of ThinkingTuple by providing verification evidence.
