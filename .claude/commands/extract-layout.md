---
name: extract-layout
description: Extract spatial relationships (how things relate) from a target - domain-polymorphic Layer 3 extraction
accepts_args: true
arg_schema:
  - name: target
    required: true
    description: "Target URL, file path, or identifier to extract layout from"

# Agent Kernel Protocol (Principle #29)
domain: polymorphic  # Binds to detected domain at runtime
tuple_binding:
  slot: Constraints
  effect: expand
local_check: "LayoutSpec extracted with spatial relationships"
entities:
  - target
  - element
  - position
  - relationship
  - layout_spec
relations:
  - above
  - below
  - inside
  - adjacent
  - overlapping
  - contains

# Domain Polymorphism (Layer 3 of 4-layer sameness model)
layer: L3_spatial
domain_bindings:
  website:
    tools: [bounding_box_analyzer, flexbox_grid_detector, viewport_observer]
    output: spatial relationships, layout patterns, responsive breakpoints
  api:
    tools: [resource_relationship_mapper, endpoint_hierarchy_analyzer]
    output: resource graph, endpoint relationships
  codebase:
    tools: [dependency_graph, call_hierarchy, import_analyzer]
    output: module dependencies, call graph
  database:
    tools: [foreign_key_mapper, ERD_generator]
    output: entity relationships, table dependencies
---

# Extract Layout Command

**Purpose**: Extract spatial relationships (how things relate spatially) from a target - domain-polymorphic Layer 3 extraction primitive

**Layer**: L3 (Spatial) - "How elements relate spatially"

**Part of**: 4-layer extraction primitive family aligned with Principle #25 (Universal Property Verification)

| Layer | Command | Extracts |
|-------|---------|----------|
| L1 | `/extract-structure` | What exists |
| L2 | `/extract-style` | How it looks |
| L3 | `/extract-layout` (this) | How things relate spatially |
| L4 | `/extract-behavior` | How it responds |

---

## Quick Reference

```bash
# Website: Extract spatial layout
/extract-layout "https://example.com"

# Codebase: Extract dependency graph
/extract-layout "src/" --domain codebase

# API: Extract resource relationships
/extract-layout "openapi.yaml" --domain api
```

---

## Domain-Polymorphic Behavior

### Website Domain (Primary Use Case)

```yaml
# Input: URL
/extract-layout "https://site.com"

# Output: LayoutSpec
layout_spec:
  domain: website
  viewport: { width: 1920, height: 1080 }

  sections:
    - id: "hero"
      order: 1
      bounding_box: { x: 0, y: 0, width: 1920, height: 800 }
      layout_type: "flex-column-center"
      children_layout: "stacked-vertical"

    - id: "features"
      order: 2
      bounding_box: { x: 0, y: 800, width: 1920, height: 600 }
      layout_type: "grid-3-col"
      children_layout: "equal-columns"

  spatial_relationships:
    - subject: "hero"
      predicate: "above"
      object: "features"

    - subject: "logo"
      predicate: "inside"
      object: "header"

    - subject: "nav"
      predicate: "adjacent-right"
      object: "logo"

    - subject: "cta-button"
      predicate: "overlapping"
      object: "hero-image"
      overlap_type: "partial-bottom"

  layout_patterns:
    - pattern: "sticky-header"
      element: "header"
      behavior: "fixed on scroll > 100px"

    - pattern: "centered-container"
      element: ".container"
      max_width: "1200px"
      margin: "auto"

    - pattern: "card-grid"
      element: ".features"
      columns: 3
      gap: "32px"

  responsive_breakpoints:
    - breakpoint: 1024
      changes:
        - element: ".features"
          layout: "grid-2-col"
    - breakpoint: 768
      changes:
        - element: ".features"
          layout: "grid-1-col"
        - element: "nav"
          visibility: "hidden"
```

### Codebase Domain

```yaml
# Input: Source directory
/extract-layout "src/" --domain codebase

# Output: LayoutSpec
layout_spec:
  domain: codebase

  dependency_graph:
    nodes:
      - id: "auto4_code_generator"
        path: "src/fulfillment/auto4_code_generator.py"
      - id: "auto4_page_spec"
        path: "src/fulfillment/auto4_page_spec.py"
      - id: "config"
        path: "src/config.py"

    edges:
      - from: "auto4_code_generator"
        to: "config"
        type: "imports"
      - from: "auto4_code_generator"
        to: "auto4_page_spec"
        type: "imports"

  call_hierarchy:
    - caller: "run_auto4_full"
      calls:
        - "PageSpecGenerator.generate"
        - "run_auto4_code"
    - caller: "run_auto4_code"
      calls:
        - "LandingPageCodeGenerator.generate"
        - "_save_page_local"

  layer_structure:
    - layer: "entry_points"
      modules: ["meta_to_sheets.py"]
    - layer: "orchestration"
      modules: ["src/fulfillment/"]
    - layer: "utilities"
      modules: ["src/config.py"]
```

### API Domain

```yaml
# Input: OpenAPI spec
/extract-layout "openapi.yaml" --domain api

# Output: LayoutSpec
layout_spec:
  domain: api

  resource_graph:
    nodes:
      - resource: "users"
        path: "/users"
      - resource: "posts"
        path: "/posts"
      - resource: "comments"
        path: "/posts/{postId}/comments"

    relationships:
      - from: "posts"
        to: "users"
        type: "belongs_to"
        via: "author_id"
      - from: "comments"
        to: "posts"
        type: "nested_under"
        via: "postId"

  endpoint_hierarchy:
    - /users
      - /users/{id}
    - /posts
      - /posts/{id}
        - /posts/{id}/comments
```

---

## Spatial Relationship Predicates

For website domain, the following spatial predicates are detected:

| Predicate | Meaning |
|-----------|---------|
| `above` | Element A is vertically above element B |
| `below` | Element A is vertically below element B |
| `left-of` | Element A is horizontally left of element B |
| `right-of` | Element A is horizontally right of element B |
| `inside` | Element A is contained within element B |
| `contains` | Element A contains element B |
| `adjacent` | Elements share a border/edge |
| `overlapping` | Elements overlap in space |
| `aligned-with` | Elements share alignment axis |

---

## Anti-Pattern: Spatial Relationship Blindness

This command directly addresses the anti-pattern identified in Principle #25:

```
Anti-pattern: Verifying elements exist without verifying their spatial relationships
- "Video exists, Stats exist" ≠ "Video ABOVE stats (not overlapping)"

This command explicitly extracts and verifies spatial relationships.
```

---

## Integration with /sameness

`/sameness` uses `/extract-layout` internally for Layer 3 comparison:

```bash
# /sameness internally calls:
original_layout = /extract-layout "https://original.com"
clone_layout = /extract-layout "https://clone.com"

L3_delta = compare_spatial_relationships(original_layout, clone_layout)
```

---

## See Also

- `/extract-structure` - Layer 1 (Elements) extraction
- `/extract-style` - Layer 2 (Appearance) extraction
- `/extract-behavior` - Layer 4 (Behavior) extraction
- `/sameness` - Full 4-layer sameness verification
- [Principle #25](../CLAUDE.md) - Universal Property Verification (Spatial Relationship Blindness)
