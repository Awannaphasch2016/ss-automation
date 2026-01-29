---
name: extract-structure
description: Extract structural elements (what exists) from a target - domain-polymorphic Layer 1 extraction
accepts_args: true
arg_schema:
  - name: target
    required: true
    description: "Target URL, file path, or identifier to extract structure from"

# Agent Kernel Protocol (Principle #29)
domain: polymorphic  # Binds to detected domain at runtime
tuple_binding:
  slot: Constraints
  effect: expand
local_check: "StructureSpec extracted with element inventory"
entities:
  - target
  - element
  - component
  - hierarchy
  - structure_spec
relations:
  - contains
  - composes
  - extracts
  - documents

# Domain Polymorphism (Layer 1 of 4-layer sameness model)
layer: L1_elements
domain_bindings:
  website:
    tools: [DOM_parser, component_detector]
    output: DOM tree, component inventory
  api:
    tools: [OpenAPI_parser, endpoint_discovery]
    output: endpoint list, schema inventory
  codebase:
    tools: [AST_parser, module_graph]
    output: module tree, function inventory
  database:
    tools: [schema_introspection, relation_mapper]
    output: table list, relation inventory
---

# Extract Structure Command

**Purpose**: Extract structural elements (what exists) from a target - domain-polymorphic Layer 1 extraction primitive

**Layer**: L1 (Elements) - "What components exist"

**Part of**: 4-layer extraction primitive family aligned with Principle #25 (Universal Property Verification)

| Layer | Command | Extracts |
|-------|---------|----------|
| L1 | `/extract-structure` (this) | What exists |
| L2 | `/extract-style` | How it looks |
| L3 | `/extract-layout` | How things relate spatially |
| L4 | `/extract-behavior` | How it responds |

---

## Quick Reference

```bash
# Website: Extract DOM structure
/extract-structure "https://example.com"

# API: Extract endpoint structure
/extract-structure "openapi.yaml"

# Codebase: Extract module structure
/extract-structure "src/"

# Specific domain hint
/extract-structure "https://api.example.com" --domain api
```

---

## Domain-Polymorphic Behavior

The command auto-detects domain from target and applies appropriate extraction:

### Website Domain

```yaml
# Input: URL
/extract-structure "https://site.com"

# Output: StructureSpec
structure:
  sections:
    - selector: "header"
      tag: "header"
      children: [".logo", "nav", ".cta-button"]
    - selector: ".hero"
      tag: "section"
      children: ["h1", "p.subtitle", ".hero-image"]
    - selector: ".features"
      tag: "section"
      children: [".feature-card × 3"]
  components:
    - name: "navigation"
      instances: 1
    - name: "feature-card"
      instances: 3
    - name: "testimonial"
      instances: 4
```

### API Domain

```yaml
# Input: OpenAPI spec or URL
/extract-structure "openapi.yaml"

# Output: StructureSpec
structure:
  endpoints:
    - path: "/users"
      methods: [GET, POST]
      schemas: [UserList, CreateUserRequest]
    - path: "/users/{id}"
      methods: [GET, PUT, DELETE]
      schemas: [User, UpdateUserRequest]
  schemas:
    - name: "User"
      properties: [id, email, name, created_at]
    - name: "CreateUserRequest"
      properties: [email, name, password]
```

### Codebase Domain

```yaml
# Input: Directory path
/extract-structure "src/"

# Output: StructureSpec
structure:
  modules:
    - path: "src/fulfillment/"
      files: [auto1.py, auto2.py, auto3.py, auto4.py]
    - path: "src/workflows/"
      files: [handlers.py, triggers.py]
  classes:
    - name: "LandingPageCodeGenerator"
      file: "src/fulfillment/auto4_code_generator.py"
      methods: [generate, _clean_html]
  functions:
    - name: "run_auto4_full"
      file: "src/fulfillment/auto4_code_generator.py"
      calls: [PageSpecGenerator.generate, run_auto4_code]
```

---

## Output: StructureSpec

```yaml
# Universal structure across domains
structure_spec:
  domain: website | api | codebase | database
  target: "original target"
  extracted_at: "timestamp"

  elements:
    - id: "unique identifier"
      type: "element type (section, endpoint, module, table)"
      name: "human-readable name"
      children: ["child ids"]
      metadata: {} # Domain-specific properties

  hierarchy:
    root: "root element id"
    depth: 3
    total_elements: 47

  summary:
    total_elements: 47
    element_types:
      section: 14
      component: 33
```

---

## Integration with /sameness

`/sameness` uses `/extract-structure` internally for Layer 1 comparison:

```bash
# /sameness internally calls:
original_structure = /extract-structure "https://original.com"
clone_structure = /extract-structure "https://clone.com"

L1_delta = compare(original_structure, clone_structure)
```

---

## See Also

- `/extract-style` - Layer 2 (Appearance) extraction
- `/extract-layout` - Layer 3 (Spatial) extraction
- `/extract-behavior` - Layer 4 (Behavior) extraction
- `/sameness` - Full 4-layer sameness verification
- [Principle #25](../CLAUDE.md) - Universal Property Verification
