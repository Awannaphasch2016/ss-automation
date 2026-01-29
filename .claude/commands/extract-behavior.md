---
name: extract-behavior
description: Extract behaviors (how it responds) from a target - domain-polymorphic Layer 4 extraction
accepts_args: true
arg_schema:
  - name: target
    required: true
    description: "Target URL, file path, or identifier to extract behavior from"
aliases:
  - squeeze  # Backward compatibility

# Agent Kernel Protocol (Principle #29)
domain: polymorphic  # Binds to detected domain at runtime
tuple_binding:
  slot: Constraints
  effect: expand
local_check: "BehaviorSpec extracted with interaction inventory"
entities:
  - target
  - trigger
  - effect
  - animation
  - behavior_spec
relations:
  - triggers
  - responds
  - animates
  - extracts
  - discovers

# Domain Polymorphism (Layer 4 of 4-layer sameness model)
layer: L4_behavior
domain_bindings:
  website:
    tools: [Playwright_instrumentation, scroll_observer, event_listener_detector]
    output: animations, interactions, scroll behaviors, click handlers
  api:
    tools: [request_pattern_recorder, rate_limit_detector, error_response_analyzer]
    output: request/response patterns, rate limits, error behaviors
  codebase:
    tools: [test_coverage_analyzer, side_effect_detector, runtime_profiler]
    output: test coverage, side effects, performance characteristics
  database:
    tools: [trigger_analyzer, cascade_detector, constraint_validator]
    output: triggers, cascades, constraint behaviors
---

# Extract Behavior Command

**Purpose**: Extract behaviors (how it responds) from a target - domain-polymorphic Layer 4 extraction primitive

**Layer**: L4 (Behavior) - "How elements respond"

**Aliases**: `/squeeze` (backward compatible)

**Part of**: 4-layer extraction primitive family aligned with Principle #25 (Universal Property Verification)

| Layer | Command | Extracts |
|-------|---------|----------|
| L1 | `/extract-structure` | What exists |
| L2 | `/extract-style` | How it looks |
| L3 | `/extract-layout` | How things relate spatially |
| L4 | `/extract-behavior` (this) | How it responds |

---

## Quick Reference

```bash
# Website: Extract all behaviors (animations, interactions)
/extract-behavior "https://example.com"

# Same as above (backward compatible alias)
/squeeze "https://example.com"

# Focus on specific behavior type
/extract-behavior "https://site.com" --focus scroll
/extract-behavior "https://site.com" --focus hover
/extract-behavior "https://site.com" --focus click
```

---

## Domain-Polymorphic Behavior

### Website Domain (Primary Use Case)

Uses the Behavior Squeezing Protocol to discover hidden behaviors:

```yaml
# Input: URL
/extract-behavior "https://site.com"

# Output: BehaviorSpec
behavior_spec:
  domain: website
  target: "https://site.com"

  scroll_behaviors:
    - element: ".hero-stats"
      trigger: "scroll:200px"
      effects:
        - type: animation
          name: "fadeInUp"
          duration: "400ms"
          easing: "ease-out"
        - type: stagger
          delay: "100ms"
          children: ".stat-item"

    - element: ".process-timeline"
      trigger: "scroll:1500px"
      effects:
        - type: animation
          name: "drawLine"
          duration: "1000ms"

  hover_behaviors:
    - element: ".testimonial-card"
      trigger: "hover"
      effects:
        - type: css
          property: "border-color"
          from: "#e5e7eb"
          to: "#3b82f6"
        - type: css
          property: "box-shadow"
          to: "0 10px 25px rgba(0,0,0,0.15)"
        - type: css
          property: "transform"
          to: "scale(1.02)"

    - element: ".cta-button"
      trigger: "hover"
      effects:
        - type: css
          property: "background"
          to: "linear-gradient(90deg, #f59e0b, #d97706)"
        - type: animation
          target: ".arrow-icon"
          name: "translateX"
          value: "4px"

  click_behaviors:
    - element: ".faq-item"
      trigger: "click"
      effects:
        - type: class_toggle
          class: "expanded"
        - type: animation
          name: "slideDown"
          duration: "300ms"
        - type: animation
          target: ".faq-icon"
          name: "rotate"
          value: "180deg"

  intersection_behaviors:
    - element: ".number-counter"
      trigger: "intersection:0.5"
      effects:
        - type: animation
          name: "countUp"
          from: 0
          to: "{data-value}"
          duration: "2000ms"
```

### API Domain

```yaml
# Input: API endpoint or spec
/extract-behavior "https://api.example.com" --domain api

# Output: BehaviorSpec
behavior_spec:
  domain: api

  request_patterns:
    - endpoint: "GET /users"
      behaviors:
        - pagination: "cursor-based"
        - rate_limit: "100 req/min"
        - caching: "ETag with 5min TTL"

    - endpoint: "POST /users"
      behaviors:
        - validation: "400 on invalid email"
        - duplicate_handling: "409 on existing email"
        - rate_limit: "10 req/min"

  error_behaviors:
    - status: 401
      body: { error: "unauthorized", message: "..." }
    - status: 429
      headers: { "Retry-After": "60" }
    - status: 500
      body: { error: "internal_error", request_id: "..." }
```

### Codebase Domain

```yaml
# Input: Source directory
/extract-behavior "src/" --domain codebase

# Output: BehaviorSpec
behavior_spec:
  domain: codebase

  side_effects:
    - function: "run_auto4_code"
      effects:
        - type: file_write
          path: "output/pages/{client}/index.html"
        - type: file_write
          path: "output/pages/{client}/metadata.json"

    - function: "emit_page_generated"
      effects:
        - type: logging
          level: INFO

  error_handling:
    - function: "generate"
      raises: ["requests.HTTPError", "ValueError"]
      handles: ["json.JSONDecodeError"]

  performance:
    - function: "generate"
      timeout: "300s"
      api_calls: 1
```

---

## Behavior Squeezing Protocol

The extraction follows a systematic 4-phase protocol:

### Phase 1: Baseline Capture
```python
run_scenario(page, "full_scroll_desktop")
baseline_trace = collect_trace()
```

### Phase 2: Fuzz Interactions
```python
candidates = find_interactive_elements()
for element in candidates:
    scroll_to(element)
    hover(element)
    click(element)
    fuzz_trace = collect_trace()
```

### Phase 3: Detect New Behaviors
```python
for fuzz_trace in fuzz_traces:
    new_events = fuzz_trace - baseline_trace
    if new_events:
        mark_as_interesting(element, new_events)
```

### Phase 4: Drill Down
```python
for interesting_element in interesting_elements:
    run_focused_scenario(element)
    behavior_spec = extract_behavior_spec()
```

---

## Critical: Runtime Verification Required

From Principle #25 - Layer 4 behavior verification REQUIRES runtime testing:

```
Anti-Pattern: Structural Proxy Bias
- Checking if animation CSS exists → "animations work"
- Checking if event handler defined → "interactions work"

Correct Approach:
1. Execute runtime test (Playwright)
2. Verify behavior works (observe outcome)
3. THEN verify implementation code
```

This command uses Playwright for actual runtime behavior extraction.

---

## Integration with /sameness

`/sameness` uses `/extract-behavior` internally for Layer 4 comparison:

```bash
# /sameness internally calls:
original_behavior = /extract-behavior "https://original.com"
clone_behavior = /extract-behavior "https://clone.com"

L4_delta = compare_behaviors(original_behavior, clone_behavior)
```

---

## Backward Compatibility

`/squeeze` is an alias for `/extract-behavior`:

```bash
# These are equivalent:
/squeeze "https://site.com"
/extract-behavior "https://site.com"
```

The `/squeeze` name is preserved for backward compatibility and because it conveys the "squeezing out hidden behaviors" metaphor well.

---

## See Also

- `/extract-structure` - Layer 1 (Elements) extraction
- `/extract-style` - Layer 2 (Appearance) extraction
- `/extract-layout` - Layer 3 (Spatial) extraction
- `/sameness` - Full 4-layer sameness verification
- [sameness-testing skill](../skills/sameness-testing/) - Playwright instrumentation
- [Principle #25](../CLAUDE.md) - Universal Property Verification (Layer 4)
