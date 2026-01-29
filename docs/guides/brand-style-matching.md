# Brand Style Matching Guide

**DSLP**: `brand_style_matching` | **Command**: `/recommend-style`

Principled visual style selection using established branding, design, and marketing frameworks. This guide explains how to deduce optimal styles from client brief inputs rather than selecting templates arbitrarily.

---

## Overview

### The Problem

Style selection for landing pages often involves:
- Arbitrary template choices based on "what looks good"
- Mismatched brand personality and visual language
- Ignoring audience demographics and psychology
- Inconsistent trust signal placement

### The Solution

Apply established branding, design, and marketing principles to **deduce** the optimal style:

```
Client Brief → Archetype Analysis → Industry Calibration → Audience Optimization → Trust Adjustment → StyleSpec
```

This transforms style selection from subjective opinion to principled deduction.

---

## Core Concepts

### 1. Jungian Brand Archetypes (12 Types)

Each brand has a personality archetype that determines its visual language:

| Archetype | Personality | Visual Language | Examples |
|-----------|-------------|-----------------|----------|
| **Sage** | Wisdom, expertise | Navy, serif, spacious | Harvard, Google |
| **Hero** | Courage, achievement | Red/black, bold sans | Nike, FedEx |
| **Outlaw** | Revolution, liberation | Black/red, edgy, sharp | Harley-Davidson |
| **Magician** | Transformation, vision | Purple, gradients, sleek | Apple, Tesla |
| **Innocent** | Optimism, simplicity | White/light, rounded | Coca-Cola, Dove |
| **Everyman** | Belonging, authenticity | Blue/green, accessible | IKEA, Target |
| **Caregiver** | Nurturing, protection | Soft colors, warm | Johnson & Johnson |
| **Ruler** | Control, leadership | Navy/gold, classic | Mercedes, Rolex |
| **Creator** | Innovation, expression | Varied, creative | Adobe, LEGO |
| **Lover** | Passion, beauty | Rose/burgundy, elegant | Chanel, Godiva |
| **Jester** | Fun, humor | Bright, playful | M&M's, Old Spice |
| **Explorer** | Freedom, adventure | Earth tones, bold | Patagonia, Jeep |

### 2. Color Psychology

Colors evoke specific emotions and work best in certain industries:

| Color | Emotions | Best Industries |
|-------|----------|-----------------|
| **Blue** | Trust, stability, calm | Finance, tech, healthcare |
| **Red** | Energy, urgency, passion | Food, sports, retail |
| **Green** | Growth, health, wealth | Environment, health, finance |
| **Purple** | Luxury, creativity, wisdom | Beauty, luxury, education |
| **Navy** | Authority, tradition | Finance, legal, corporate |
| **Gold** | Premium, success (accent only) | Luxury, awards |

### 3. Typography Psychology

Font classifications create different perceptions:

| Classification | Perception | Best For |
|---------------|------------|----------|
| **Serif** | Traditional, trustworthy | Finance, legal, luxury |
| **Sans-serif** | Modern, accessible | Tech, startups, consumer |
| **Display** | Unique, memorable | Creative, entertainment |

### 4. Demographic Preferences

Style should be optimized for target audience:

| Age Group | Preferences |
|-----------|-------------|
| **18-24** | Bold colors, dynamic layouts, mobile-first |
| **25-35** | Modern minimal, clean sans-serif |
| **35-50** | Professional polish, clear hierarchy |
| **50+** | Larger type, high contrast, subtle animation |

| Income Level | Style Characteristics |
|--------------|----------------------|
| **Budget** | Value emphasis, accessible |
| **Middle** | Quality indicators, balanced |
| **Affluent** | Subtle luxury cues, generous whitespace |
| **Luxury** | Dramatic whitespace, exclusive feeling |

---

## The Deduction Pipeline

### Step 1: Archetype Resolution

Map brand archetype to base visual language:

```yaml
input: client_brief.brand.archetype = "Sage"
output:
  base_palette: [navy, blue, gold_accent]
  typography_heading: serif_or_classic_sans
  layout_density: balanced_to_spacious
  imagery_style: professional
  trust_emphasis: high
```

### Step 2: Industry Calibration

Adjust for industry norms and expectations:

```yaml
input:
  - primary_visual_language (from Step 1)
  - client_brief.industry.sector = "fintech"
adjustments:
  trust_emphasis: +2
  color_preference: [blue, navy, green]
  typography: prefer_clean_sans
  imagery: include_security_cues
constraints:
  avoid: [playful_fonts, bright_unexpected_colors]
```

### Step 3: Audience Optimization

Optimize for target demographics:

```yaml
input:
  - industry_adjusted_style (from Step 2)
  - client_brief.audience.demographics.age_range = "50+"
adjustments:
  typography_size: +2
  contrast: +1
  animations: reduce
  layout_density: decrease
constraints:
  min_body_font_size: "18px"
  avoid: [tiny_text, low_contrast, complex_animations]
```

### Step 4: Trust Level Adjustment

Add trust signals based on requirement level:

```yaml
input:
  - audience_optimized_style (from Step 3)
  - client_brief.industry.trust_requirement = "critical"
ensure:
  logo_strip: true
  testimonials: true
  certifications: true
  stats: true
placement:
  logo_strip: after_hero
  certifications: visible_without_scroll
```

### Step 5: Template Matching

Select best-fit template from pattern library:

```yaml
matching_priority:
  archetype_alignment: 40%
  industry_fit: 30%
  audience_fit: 30%

input:
  archetype: [Sage]
  industry.trust_requirement: [high, critical]
output:
  template: "sage_trust"
  confidence: "high"
```

### Step 6: Brand Color Integration

Integrate existing brand colors with template:

```yaml
input:
  - recommended_template (from Step 5)
  - client_brief.brand.existing_colors.primary = "#1e40af"
rules:
  - Use client primary as main color
  - Generate harmonious secondary from template
  - Ensure WCAG AA contrast compliance
  - Select complementary or analogous accent
```

---

## Style Templates

### Trust-First Templates

**sage_trust** - Sophisticated expertise
- Best for: Sage, Ruler, Caregiver + Finance, Consulting, Healthcare
- Colors: Deep navy (#1e3a5f), Muted gold accent
- Typography: Playfair Display (heading), Inter (body)
- Layout: Spacious, generous padding
- Trust: Full suite (logos, testimonials, stats, certifications)

**modern_professional** - Clean contemporary
- Best for: Sage, Creator, Hero + SaaS, Technology
- Colors: Vibrant blue (#2563eb), Amber accent
- Typography: Inter for both heading and body
- Layout: Balanced, normal padding
- Trust: Logos, testimonial cards, stats cards

### Premium Templates

**premium_minimal** - Luxurious simplicity
- Best for: Ruler, Lover, Magician + Luxury, Fashion
- Colors: Near black (#18181b), Gold accent
- Typography: Cormorant Garamond (heading), Inter (body)
- Layout: Luxurious, dramatic whitespace
- Effects: Sharp corners, no shadows, subtle animations

**elevated_modern** - Contemporary luxury
- Best for: Magician, Creator, Ruler + Tech Premium, Enterprise SaaS
- Colors: Indigo (#4f46e5), Pink accent
- Typography: DM Sans (heading), Inter (body)
- Layout: Spacious, generous padding
- Effects: Rounded corners, layered shadows, bold gradients

### Energetic Templates

**bold_challenger** - Disruptive energy
- Best for: Hero, Outlaw, Explorer + Startups, Sports
- Colors: Red (#dc2626), Black, Yellow
- Typography: Space Grotesk (heading), Inter (body)
- Layout: Dynamic, normal padding
- Effects: Dramatic shadows, expressive animations

**friendly_accessible** - Warm and approachable
- Best for: Everyman, Caregiver, Innocent + Consumer, Healthcare
- Colors: Green (#059669), Amber accent
- Typography: Nunito (heading), Open Sans (body)
- Layout: Balanced, normal padding
- Effects: Rounded corners, soft shadows

**playful_creative** - Fun and energetic
- Best for: Jester, Creator, Innocent + Entertainment, Gaming
- Colors: Purple (#8b5cf6), Cyan, Orange
- Typography: Poppins (heading), Inter (body)
- Layout: Dynamic, normal padding
- Effects: Pill corners, bold gradients, expressive animations

---

## Usage

### Interactive Mode

```bash
/recommend-style
```

Prompts for inputs step-by-step.

### With Inline Brief

```bash
/recommend-style {industry: "fintech", archetype: "Sage", audience: "45-65"}
```

### From File

```bash
/recommend-style client-brief.yaml
```

### Client Brief Schema

```yaml
client_brief:
  brand:
    archetype: Sage  # 12 Jungian types
    values: ["trust", "innovation", "expertise"]
    personality_traits: [professional, friendly]
    existing_colors:
      primary: "#1e40af"
      secondary: "#f59e0b"

  audience:
    demographics:
      age_range: "45-65"
      income_level: affluent  # budget | middle | affluent | luxury
      education: professional
    psychographics:
      pain_points: ["complexity", "uncertainty"]
      desires: ["security", "status"]
      decision_style: analytical  # analytical | emotional | impulsive | deliberate

  industry:
    sector: "fintech"
    competitive_position: leader  # challenger | leader | niche | disruptor
    trust_requirement: critical  # low | medium | high | critical

  conversion:
    primary_action: "book demo"
    urgency_level: subtle  # none | subtle | moderate | high
```

### Output: StyleSpec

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
      size_base: "18px"
    scale: "major_third"

  layout:
    density: "spacious"
    section_padding: "generous"
    element_spacing: "normal"
    max_width: "1200px"
    rationale: "Generous whitespace for premium feel + older demographic"

  effects:
    corners: "subtle"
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

## Integration with Landing Page Generation

### WF-06 Integration

Include `style_spec` in webhook payload:

```yaml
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

Include design tokens in generation prompt:

```python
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

## Style Modifiers

Templates can be modified for specific needs:

| Modifier | Effect |
|----------|--------|
| **dark_mode** | Inverts to dark background |
| **high_contrast** | Increases contrast for accessibility |
| **compact** | Reduces spacing for content-heavy pages |
| **enterprise** | More conservative for enterprise sales |

---

## Anti-Patterns

### 1. Arbitrary Template Selection
**Wrong**: "I like this template, let's use it"
**Right**: "Sage archetype + fintech + 50+ audience → sage_trust template"

### 2. Ignoring Audience Demographics
**Wrong**: Tiny text for 60+ audience
**Right**: 18px+ body font, high contrast, subtle animations

### 3. Trust Signal Misalignment
**Wrong**: No certifications for critical-trust finance product
**Right**: Full trust suite (logos, testimonials, certifications, stats)

### 4. Archetype-Color Mismatch
**Wrong**: Playful bright colors for Sage/Ruler archetype
**Right**: Navy, gold accents, professional palette

---

## Related Resources

- **Domain Pack**: `.claude/domain_packs/brand_style_matching/`
  - `schema.yaml` - Input/output schemas
  - `principles.yaml` - Design principle library
  - `patterns.yaml` - Style template definitions
  - `deduction_rules.yaml` - Inference engine
- **DSLP Registry**: `.claude/domain_packs/registry.yaml`
- **Command**: `.claude/commands/recommend-style.md`
- **Related Skills**:
  - `sales-landing-page` - 14-section framework
  - `frontend-design` - Visual design execution
  - `template-cloning` - Clone and customize templates

---

## Version History

- **2026-01-29**: Initial creation of brand_style_matching DSLP and /recommend-style command
  - Created domain pack with schema, principles, patterns, and deduction rules
  - Added to DSLP registry
  - Created this implementation guide

---

*Guide version: 2026-01-29*
*DSLP: brand_style_matching v1.0*
*Status: Active - referenced by /recommend-style command*
