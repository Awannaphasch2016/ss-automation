---
name: extract-style
description: Extract visual style (how it looks) from a target - domain-polymorphic Layer 2 extraction
accepts_args: true
arg_schema:
  - name: target
    required: true
    description: "Target URL, file path, or identifier to extract style from"

# Agent Kernel Protocol (Principle #29)
domain: polymorphic  # Binds to detected domain at runtime
tuple_binding:
  slot: Constraints
  effect: expand
local_check: "StyleSpec extracted with design tokens"
entities:
  - target
  - color
  - typography
  - spacing
  - style_spec
relations:
  - styles
  - presents
  - extracts
  - documents

# Domain Polymorphism (Layer 2 of 4-layer sameness model)
layer: L2_appearance
domain_bindings:
  website:
    tools: [CSS_extractor, computed_styles, design_token_parser]
    output: design tokens, color palette, typography scale
  api:
    tools: [response_format_analyzer, content_type_parser]
    output: response formats, content styles
  codebase:
    tools: [linter_rules, naming_convention_detector]
    output: code style rules, naming patterns
  database:
    tools: [type_analyzer, naming_convention_detector]
    output: data type patterns, naming conventions
---

# Extract Style Command

**Purpose**: Extract visual style and presentation (how it looks) from a target - domain-polymorphic Layer 2 extraction primitive

**Layer**: L2 (Appearance) - "How each element looks"

**Part of**: 4-layer extraction primitive family aligned with Principle #25 (Universal Property Verification)

| Layer | Command | Extracts |
|-------|---------|----------|
| L1 | `/extract-structure` | What exists |
| L2 | `/extract-style` (this) | How it looks |
| L3 | `/extract-layout` | How things relate spatially |
| L4 | `/extract-behavior` | How it responds |

---

## Quick Reference

```bash
# Website: Extract design tokens and CSS
/extract-style "https://example.com"

# Codebase: Extract code style patterns
/extract-style "src/" --domain codebase

# Save output as reusable design tokens
/extract-style "https://site.com" --output design-tokens.json
```

---

## Domain-Polymorphic Behavior

### Website Domain (Primary Use Case)

```yaml
# Input: URL
/extract-style "https://site.com"

# Output: StyleSpec
style_spec:
  domain: website

  colors:
    primary: "#1e40af"
    secondary: "#3b82f6"
    accent: "#f59e0b"
    text: "#1f2937"
    text_muted: "#6b7280"
    background: "#ffffff"
    background_alt: "#f9fafb"
    error: "#dc2626"
    success: "#16a34a"

  typography:
    heading_font: "Inter, sans-serif"
    body_font: "system-ui, sans-serif"
    base_size: "16px"
    scale: [12, 14, 16, 18, 20, 24, 30, 36, 48, 60, 72]
    weights: [400, 500, 600, 700]
    line_heights:
      tight: 1.25
      normal: 1.5
      relaxed: 1.75

  spacing:
    unit: "4px"
    scale: [4, 8, 12, 16, 24, 32, 48, 64, 96, 128]
    section_padding: "80px 0"
    container_max: "1200px"

  borders:
    radius_sm: "4px"
    radius_md: "8px"
    radius_lg: "16px"
    radius_full: "9999px"
    width: "1px"
    color: "#e5e7eb"

  shadows:
    sm: "0 1px 2px rgba(0,0,0,0.05)"
    md: "0 4px 6px rgba(0,0,0,0.1)"
    lg: "0 10px 15px rgba(0,0,0,0.1)"
    xl: "0 20px 25px rgba(0,0,0,0.15)"

  effects:
    transition_fast: "150ms"
    transition_normal: "300ms"
    transition_slow: "500ms"
    easing: "cubic-bezier(0.4, 0, 0.2, 1)"
```

### Codebase Domain

```yaml
# Input: Source directory
/extract-style "src/" --domain codebase

# Output: StyleSpec
style_spec:
  domain: codebase

  naming:
    classes: "PascalCase"
    functions: "snake_case"
    constants: "UPPER_SNAKE_CASE"
    files: "snake_case.py"
    modules: "snake_case"

  formatting:
    indent: "4 spaces"
    max_line_length: 88
    quote_style: "double"
    trailing_comma: true

  documentation:
    docstring_style: "Google"
    type_hints: "required"
    comments: "inline for complex logic"

  patterns:
    imports: "grouped (stdlib, third-party, local)"
    error_handling: "explicit try/except"
    logging: "module-level logger"
```

---

## Extraction Methods

### Website Style Extraction

Uses Playwright to extract computed styles:

```javascript
// Extract colors from key elements
const colors = await page.evaluate(() => {
  const elements = document.querySelectorAll('h1, h2, p, a, button, .btn');
  const colorSet = new Set();
  elements.forEach(el => {
    const style = getComputedStyle(el);
    colorSet.add(style.color);
    colorSet.add(style.backgroundColor);
  });
  return [...colorSet];
});

// Extract typography
const typography = await page.evaluate(() => {
  const fonts = new Set();
  const sizes = new Set();
  document.querySelectorAll('*').forEach(el => {
    const style = getComputedStyle(el);
    fonts.add(style.fontFamily);
    sizes.add(style.fontSize);
  });
  return { fonts: [...fonts], sizes: [...sizes] };
});
```

---

## Output Formats

### JSON (for code consumption)

```bash
/extract-style "https://site.com" --format json --output tokens.json
```

### Tailwind Config (for Tailwind projects)

```bash
/extract-style "https://site.com" --format tailwind --output tailwind.config.js
```

### CSS Variables (for vanilla CSS)

```bash
/extract-style "https://site.com" --format css --output variables.css
```

---

## Integration with Fulfillment

The extracted StyleSpec can be used directly by Auto4/WF-06 landing page generation:

```yaml
# workflow: Style Library → Fulfillment
1. /extract-style "https://reference-site.com"
   → saves to .claude/styles/{name}.json

2. Auto4/WF-06 loads style from library
   → design_tokens = load_style("{name}")

3. Generation uses extracted tokens
   → consistent visual style with reference
```

---

## Integration with /sameness

`/sameness` uses `/extract-style` internally for Layer 2 comparison:

```bash
# /sameness internally calls:
original_style = /extract-style "https://original.com"
clone_style = /extract-style "https://clone.com"

L2_delta = compare(original_style, clone_style)
```

---

## See Also

- `/extract-structure` - Layer 1 (Elements) extraction
- `/extract-layout` - Layer 3 (Spatial) extraction
- `/extract-behavior` - Layer 4 (Behavior) extraction
- `/sameness` - Full 4-layer sameness verification
- [Principle #25](../CLAUDE.md) - Universal Property Verification
