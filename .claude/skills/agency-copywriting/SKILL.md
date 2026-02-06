---
name: "Agency Copywriting"
description: "Deterministic AI copywriting for agency fulfillment. Generates landing pages, ads, and creative briefs using framework-first approach. Use when creating marketing content, generating ad copy, building landing pages, or validating copy consistency across outlets."
depends_on:
  - sales-landing-page  # Existing psychological framework for landing pages
complements:
  - frontend-design     # For implementation
  - template-cloning    # For landing page implementation

# Agent Kernel Protocol (Principle #29)
domain: marketing_content
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "All outputs traced to client profile AND no claims without mechanism AND no superlatives without data AND cross-outlet consistency verified"
entities:
  - client_profile
  - landing_page
  - ad_copy
  - creative_brief
  - angle
  - headline
  - claim
  - mechanism
relations:
  - profile_supports_claim
  - ad_promises_subset_of_landing_page
  - headline_type_matches_strategy
  - angle_constrains_claims
  - claim_requires_mechanism
---

# Agency Copywriting

Deterministic AI copywriting that fills frameworks—never invents structure.

## Core Philosophy

**"Each agent fills a framework. No agent invents structure or strategy."**

This skill implements a 4-agent system for agency fulfillment automation:
1. **Website Copy Specialist** - Fills landing page psychological structure
2. **Ad Copy Specialist** - Generates platform-ready ads via HPMOC framework
3. **Image Prompt Specialist** - Creates structured visual briefs
4. **Quality Checker** - Validates cross-outlet consistency

## When to Use This Skill

- Creating marketing content for agency clients
- Generating ad copy for Meta/LinkedIn/Google campaigns
- Building landing pages with conversion psychology
- Validating copy consistency across outlets
- Translating client profiles into marketing assets

## Prerequisites

- Client profile (structured data with pain points, outcomes, proof)
- Clear target audience definition
- Selected marketing angle (PROFIT/TIME/SYSTEM)

---

## Quick Start

### 1. Prepare Client Profile

```json
{
  "company": "ServiceCo Agency",
  "target_audience": "B2B service agency owners, $500K-$5M revenue",
  "pain_points": [
    "Margins shrink as revenue grows",
    "Owner is bottleneck for every decision",
    "Quality varies by who's working"
  ],
  "outcomes": {
    "margin_improvement": "15-25%",
    "hours_saved": "20+ per week",
    "capacity_increase": "3x without hiring"
  },
  "proof": {
    "clients_served": 100,
    "systems_implemented": 150,
    "average_margin_improvement": "22%"
  },
  "mechanism": "Process architecture before automation"
}
```

### 2. Generate Landing Page Copy

Use the `sales-landing-page` skill's 14-section framework with GUARDRAILS applied:

```
Input: client_profile.json
Framework: ATTENTION → EMPATHY → PROBLEM → SOLUTION → PROOF → ACTION
Output: Structured landing page copy
```

### 3. Generate Ad Copy

```
Input: client_profile.json + selected_angle
Framework: HOOK → PAIN → MECHANISM → OUTCOME → CTA
Headline Type: Result-Driven | Mechanism-Driven | Pain-Interrupt
Output: Platform-ready ad copy
```

### 4. Validate Consistency

```
Input: landing_page.md + ads.json
Checks: Cross-outlet consistency rules
Output: PASS/FAIL with issues list
```

---

## Files in This Skill

| File | Purpose |
|------|---------|
| **GUARDRAILS.md** | Global rules ALL agents must follow |
| **frameworks/landing-page-framework.md** | 6-section psychological structure |
| **frameworks/ad-framework.md** | HPMOC ad copy structure |
| **frameworks/headline-types.yaml** | 3 deterministic headline types |
| **frameworks/angle-system.yaml** | 3 angles with claim mapping |
| **agents/website-copy.yaml** | Website Copy Specialist config |
| **agents/ad-copy.yaml** | Ad Copy Specialist config |
| **agents/creative-prompts.yaml** | Image Prompt Specialist config |
| **agents/quality-checker.yaml** | QC Specialist config |
| **validation/consistency-rules.yaml** | Cross-outlet validation rules |
| **validation/CHECKLIST.md** | Manual verification checklist |

---

## The 4-Agent System

### Agent 1: Website Copy Specialist

**Role**: Generate landing page copy by filling predefined psychological structure.

**Framework**: ATTENTION → EMPATHY → PROBLEM → SOLUTION → PROOF → ACTION

**Rules**:
- Follow section order strictly
- Do not merge or skip sections
- Each section must fulfill its psychological intent
- NOT allowed to invent new sections or reorder them

See [frameworks/landing-page-framework.md](frameworks/landing-page-framework.md)

### Agent 2: Ad Copy Specialist

**Role**: Translate profile + positioning into platform-ready ad copy.

**Framework**: HOOK → PAIN → MECHANISM → OUTCOME → CTA

**Rules**:
- One clear idea per ad
- No mixed messages
- Length constraints enforced per platform
- Exactly one headline type per ad
- One angle per ad, never mix

See [frameworks/ad-framework.md](frameworks/ad-framework.md)

### Agent 3: Image Prompt Specialist

**Role**: Generate structured image prompts that reinforce copy and angle.

**Framework**:
```yaml
IMAGE_PROMPT:
  - Selected Angle
  - Target Role
  - Emotional State (control / relief / clarity)
  - Visual Metaphor (dashboard, system, flow)
  - Style (clean, B2B, calm)
```

See [agents/creative-prompts.yaml](agents/creative-prompts.yaml)

### Agent 4: Quality & Consistency Checker

**Role**: Validate logical consistency across all outputs.

**Checks**:
- Ads must not promise more than landing page
- Landing page must support all ad claims
- No contradictions between angles and copy

See [validation/consistency-rules.yaml](validation/consistency-rules.yaml)

---

## Global Guardrails

All agents operate under mandatory constraints:

```yaml
GLOBAL_GUARDRAILS:
  - "No superlatives without data"
  - "No promises without a mechanism"
  - "No claims not supported by profile data"
  - "No vague terms (innovative, cutting-edge, next level)"
```

See [GUARDRAILS.md](GUARDRAILS.md) for complete ruleset.

---

## Headline System (Deterministic)

Three headline types—agent must choose EXACTLY ONE per ad:

| Type | Pattern | Example |
|------|---------|---------|
| **A: Result-Driven** | [Quantified Result] + [Context] | "45% higher margins without more staff" |
| **B: Mechanism-Driven** | [Mechanism] + [Outcome Context] | "AI workflows instead of new hires" |
| **C: Pain-Interrupt** | [Recognizable Pain] + [Reframe] | "More clients, less profit?" |

See [frameworks/headline-types.yaml](frameworks/headline-types.yaml)

---

## Angle System (Deterministic)

Three allowed angles—ONE per ad, never mix:

| Angle | Allowed Claims | Forbidden Claims |
|-------|----------------|------------------|
| **PROFIT** | margin, cost, ROI | culture, purpose |
| **TIME** | hours saved, workload | money promises |
| **SYSTEM** | control, stability | hype language |

See [frameworks/angle-system.yaml](frameworks/angle-system.yaml)

---

## Integration with Existing Skills

This skill **extends** (not replaces) existing skills:

```
agency-copywriting
    │
    ├── inherits: GUARDRAILS.md (always loaded)
    │
    ├── extends: sales-landing-page
    │   └── Uses 14-section psychological framework
    │
    └── complements: frontend-design, template-cloning
        └── For implementation after copy is approved
```

---

## Anti-Patterns

### 1. Inventing Structure
```
WRONG: "Let me create a custom 7-section landing page"
RIGHT: "Filling the 6-section AEPSPA framework"
```

### 2. Mixing Angles
```
WRONG: Ad mentions both "45% margin increase" (PROFIT) and "20 hours saved" (TIME)
RIGHT: One angle per ad—pick strongest pain from profile
```

### 3. Unsupported Claims
```
WRONG: "Industry-leading results" (no data)
RIGHT: "22% average margin improvement across 100+ clients"
```

### 4. Promises Without Mechanism
```
WRONG: "Transform your agency"
RIGHT: "Process architecture before automation—so every addition multiplies capacity"
```

---

## Validation Checklist

Before delivering any copy:

- [ ] All claims traced to client_profile data
- [ ] No superlatives without specific metrics
- [ ] Every promise has mechanism explanation
- [ ] No forbidden terms (innovative, cutting-edge, etc.)
- [ ] Headline type explicitly chosen (A/B/C)
- [ ] Single angle throughout ad
- [ ] Ads don't promise more than landing page
- [ ] Landing page supports all ad claims

---

## Related Skills

- [sales-landing-page](../sales-landing-page/) - 14-section psychological framework
- [frontend-design](../frontend-design/) - Visual implementation
- [template-cloning](../template-cloning/) - Technical implementation
