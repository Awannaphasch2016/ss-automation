---
name: recommend-style
description: Deduce optimal visual style from brand + audience inputs using established design principles
accepts_args: true
arg_schema:
  - name: client_brief
    required: false
    description: "JSON or YAML client brief, or path to brief file"

# Agent Kernel Protocol (Principle #29)
domain: brand_style_matching
dslp: brand_style_matching
tuple_binding:
  slot: Strategy
  effect: deduce
local_check: "StyleSpec generated with rationale for each decision"
entities:
  - client_brief
  - brand_archetype
  - style_spec
  - design_token
relations:
  - deduces
  - matches
  - recommends
  - harmonizes
---

# Recommend Style Command

**Purpose**: Deduce optimal visual style from brand + audience inputs using established branding, design, and marketing principles.

**DSLP**: `brand_style_matching` - See `.claude/domain_packs/brand_style_matching/`

**Output**: StyleSpec JSON that can be passed to WF-06 or Auto4 for landing page generation.

---

## Quick Reference

```bash
# Interactive mode (prompts for inputs)
/recommend-style

# With inline brief
/recommend-style {industry: "fintech", archetype: "Sage", audience: "45-65"}

# From file
/recommend-style client-brief.yaml
```

---

## The Deduction Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│  CLIENT BRIEF                                                        │
│  - Brand: archetype, values, personality, existing colors           │
│  - Audience: demographics, psychographics                            │
│  - Industry: sector, trust requirement                               │
│  - Conversion: primary action, urgency level                         │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 1. ARCHETYPE RESOLUTION
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Map archetype → base visual language                                │
│  - Sage → navy, serif, spacious, professional imagery               │
│  - Hero → red/black, bold sans, dynamic, action imagery             │
│  - etc. (12 archetypes)                                             │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 2. INDUSTRY CALIBRATION
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Adjust for industry norms                                           │
│  - fintech: +trust signals, prefer blue/navy                        │
│  - saas: allow gradients, modern sans                               │
│  - healthcare: high readability, soft colors                        │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 3. AUDIENCE OPTIMIZATION
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Optimize for target demographics                                    │
│  - 50+: larger type, higher contrast, subtle animations             │
│  - luxury: dramatic whitespace, minimal                             │
│  - analytical: data viz, comparison tables                          │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 4. TRUST ADJUSTMENT
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Add trust signals based on requirement level                        │
│  - critical: logo strip + testimonials + certifications             │
│  - high: logo strip + testimonials                                  │
│  - medium: testimonials                                             │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 5. TEMPLATE MATCHING
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Select best-fit template from pattern library                       │
│  - sage_trust, modern_professional, premium_minimal                 │
│  - bold_challenger, friendly_accessible, playful_creative           │
└─────────────────────────────────────────────────────────────────────┘
         │
         │ 6. COLOR INTEGRATION
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Merge client brand colors with template                             │
│  - Use existing primary if provided                                 │
│  - Generate harmonious secondary/accent                              │
│  - Ensure WCAG contrast compliance                                  │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STYLESPEC OUTPUT                                                    │
│  - colors: {primary, secondary, accent, background, text}           │
│  - typography: {heading_font, body_font, scale}                     │
│  - layout: {density, whitespace, max_width}                         │
│  - effects: {corners, shadows, gradients, animations}               │
│  - trust_patterns: {logo_strip, testimonials, stats}                │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Input: Client Brief Schema

```yaml
client_brief:
  brand:
    archetype: Sage | Hero | Outlaw | Magician | Innocent | Everyman |
               Caregiver | Ruler | Creator | Lover | Jester | Explorer
    values: ["trust", "innovation", "expertise"]  # 3-5 core values
    personality_traits: [professional, friendly, bold, sophisticated, ...]
    existing_colors:  # Optional
      primary: "#1e40af"
      secondary: "#f59e0b"

  audience:
    demographics:
      age_range: "45-65"
      income_level: budget | middle | affluent | luxury
      education: general | college | professional | academic
    psychographics:
      pain_points: ["complexity", "uncertainty"]
      desires: ["security", "status"]
      decision_style: analytical | emotional | impulsive | deliberate

  industry:
    sector: "fintech"
    competitive_position: challenger | leader | niche | disruptor
    trust_requirement: low | medium | high | critical

  conversion:
    primary_action: "book demo"
    urgency_level: none | subtle | moderate | high
```

---

## Output: StyleSpec

```yaml
style_spec:
  template: "sage_trust"
  confidence: "high"
  rationale: "Sage archetype + fintech industry + affluent 45-65 audience"

  colors:
    primary:
      hex: "#1e3a5f"
      psychological_purpose: "Trust, authority, stability"
    secondary:
      hex: "#2d5a87"
      psychological_purpose: "Supporting depth"
    accent:
      hex: "#c9a227"
      psychological_purpose: "Premium, achievement, wisdom"
    background:
      primary: "#ffffff"
      secondary: "#f8fafc"
    text:
      primary: "#1f2937"
      secondary: "#6b7280"
      on_primary: "#ffffff"

  typography:
    heading:
      font: "Playfair Display"
      classification: "serif"
      weight: "semibold"
      rationale: "Serif conveys tradition and trust for finance"
    body:
      font: "Inter"
      classification: "sans_serif"
      weight: "regular"
      size_base: "18px"  # Larger for 45-65 audience
    scale: "major_third"

  layout:
    density: "spacious"
    section_padding: "generous"
    element_spacing: "normal"
    max_width: "1200px"
    rationale: "Generous whitespace for premium feel + older demographic"

  effects:
    corners: "subtle"  # 4px
    shadows: "subtle"
    gradients: "none"
    animations: "subtle"
    rationale: "Conservative for trust-critical industry"

  trust_patterns:
    logo_strip:
      enabled: true
      position: "after_hero"
    testimonials:
      enabled: true
      style: "featured_quote"
    stats:
      enabled: true
      style: "counters"
    certifications:
      enabled: true
      style: "badges"
    rationale: "Critical trust requirement demands full trust suite"
```

---

## Principles Library

The deduction uses these established frameworks:

### 1. Jungian Brand Archetypes (12)

| Archetype | Visual Language | Example Brands |
|-----------|----------------|----------------|
| **Sage** | Navy, serif, spacious | Harvard, Google |
| **Hero** | Red/black, bold, dynamic | Nike, FedEx |
| **Outlaw** | Black/red, edgy, sharp | Harley-Davidson |
| **Magician** | Purple, gradients, sleek | Apple, Tesla |
| **Innocent** | White/light, rounded, clean | Coca-Cola, Dove |
| **Everyman** | Blue/green, accessible | IKEA, Target |
| **Caregiver** | Soft colors, warm, spacious | J&J, UNICEF |
| **Ruler** | Navy/gold, classic, premium | Mercedes, Rolex |
| **Creator** | Varied, creative, unique | Adobe, LEGO |
| **Lover** | Rose/burgundy, elegant | Chanel, Godiva |
| **Jester** | Bright, playful, energetic | M&M's, Old Spice |
| **Explorer** | Earth tones, bold, expansive | Patagonia, Jeep |

### 2. Color Psychology

| Color | Emotions | Best Industries |
|-------|----------|-----------------|
| Blue | Trust, stability | Finance, tech, healthcare |
| Red | Energy, urgency | Food, sports, retail |
| Green | Growth, health | Environment, health, finance |
| Purple | Luxury, creativity | Beauty, luxury, education |
| Navy | Authority, tradition | Finance, legal, corporate |
| Gold | Premium, success | Luxury, awards (accent only) |

### 3. Typography Psychology

| Classification | Perception | Best For |
|---------------|------------|----------|
| Serif | Traditional, trustworthy | Finance, legal, luxury |
| Sans-serif | Modern, accessible | Tech, startups, consumer |
| Display | Unique, memorable | Creative, entertainment |

### 4. Demographic Preferences

| Age Group | Preferences |
|-----------|-------------|
| 18-24 | Bold, dynamic, mobile-first |
| 25-35 | Modern minimal, clean |
| 35-50 | Professional, clear hierarchy |
| 50+ | Larger type, high contrast, subtle animation |

---

## Integration with Landing Page Generation

### WF-06 Integration

```yaml
# Webhook payload includes style_spec
webhook_payload:
  client_name: "Example Corp"
  offer: "Financial planning software"
  style_spec:
    template: "sage_trust"
    colors:
      primary: "#1e3a5f"
      # ... full spec
```

### Auto4 Integration

```python
# Include design_tokens in generation prompt
design_tokens = {
    "colors": style_spec["colors"],
    "typography": style_spec["typography"],
    "layout": style_spec["layout"]
}

prompt = f"""
Generate landing page HTML following these design tokens:
{json.dumps(design_tokens, indent=2)}
"""
```

---

## Example Session

```
User: /recommend-style

Claude: I'll help you determine the optimal visual style. Let me gather some
information about your client and target audience.

**What is the client's brand archetype?** (This defines their core personality)
- Sage (wisdom, expertise) - like Google, Harvard
- Hero (achievement, courage) - like Nike, BMW
- Ruler (control, prestige) - like Mercedes, Rolex
[...]

User: Sage - they're a wealth management firm

Claude: **What industry sector?**
- Financial services
- Fintech
[...]

User: Wealth management, targeting high-net-worth individuals 55+

Claude: Based on:
- **Archetype**: Sage (wisdom, expertise)
- **Industry**: Wealth management (critical trust requirement)
- **Audience**: 55+ affluent (larger type, high contrast, conservative)

**Recommended Style: sage_trust**

[Generates full StyleSpec with rationale for each decision]
```

---

## See Also

- [Brand Style Matching DSLP](../domain_packs/brand_style_matching/)
- [Style Selection Guide](../../docs/guides/brand-style-matching.md)
- `/extract-style` - Extract styles from reference sites (Option B)
- WF-06 workflow - Landing page generation
- Auto4 - Python-based generation
