# Ad Copy Framework (HPMOC)

**Deterministic 5-section structure for ad copy.**

Ads are NOT mini landing pages. They use different logic and stricter constraints.

---

## Framework: HOOK → PAIN → MECHANISM → OUTCOME → CTA

| Section | Purpose | Time |
|---------|---------|------|
| **HOOK** | Pattern interrupt, capture attention | 1-2 seconds |
| **PAIN** | Mirror their current situation | Recognition |
| **MECHANISM** | Explain HOW your solution works | Credibility |
| **OUTCOME** | Concrete result they'll achieve | Desire |
| **CTA** | Single clear action | Conversion |

---

## Section 1: HOOK

**Purpose**: Capture attention in 1-2 seconds

**Approaches**:
1. **Pattern Interrupt**: Challenge their assumption
2. **Recognition**: Name their exact situation
3. **Curiosity Gap**: Open a loop they want closed

**Rules**:
```yaml
HOOK_RULES:
  length: "One sentence or question"
  must_do:
    - "Relate to selected ANGLE"
    - "Match target audience language"
  forbidden:
    - Generic statements ("Want to grow?")
    - Clickbait without payoff
    - Unrelated attention-grabbers
```

**Examples by Angle**:

| Angle | Hook Example |
|-------|--------------|
| PROFIT | "Your margins shrink every time you grow. Here's why." |
| TIME | "20 hours a week on tasks your team should handle themselves." |
| SYSTEM | "Every new hire adds complexity, not capacity." |

---

## Section 2: PAIN

**Purpose**: Mirror their current situation exactly

**Requirements**:
- Use THEIR language, not jargon
- Specific symptoms, not vague problems
- Connect to the HOOK premise

**Rules**:
```yaml
PAIN_RULES:
  specificity: "Day-to-day observable symptoms"
  language: "Their words, pulled from profile.pain_points"
  length: "1-2 sentences maximum"
  forbidden:
    - Industry jargon they don't use
    - Generic complaints
    - Disconnected from hook
```

**Examples**:
```
PROFIT: "Revenue goes up, profit goes sideways. Each new client just means more chaos."

TIME: "You're the answer to every question. Every handoff. Every exception. Still."

SYSTEM: "Quality depends on who's working. Outcomes depend on you remembering to check."
```

---

## Section 3: MECHANISM

**Purpose**: Explain HOW your solution works

**Critical Rule**: No promises without mechanism

This is where you differentiate from vague competitors. You explain the PROCESS, not just the result.

**Rules**:
```yaml
MECHANISM_RULES:
  must_explain: "HOW the outcome is achieved"
  structure: "Architecture vs Execution distinction"
  specificity: "Concrete process, not vague transformation"
  forbidden:
    - "Our proprietary system"
    - "Magic/Secret method"
    - Outcome without how
```

**Examples**:
```
PROFIT: "Process architecture before automation. So every addition multiplies capacity—not complexity."

TIME: "We map the decisions, exceptions, and handoffs. Then build systems that handle them without you."

SYSTEM: "Architecture defines sequence, responsibilities, escalations. Automation executes. That's the order that works."
```

---

## Section 4: OUTCOME

**Purpose**: Concrete result they'll achieve

**Requirements**:
- Quantified when possible
- Timeframe if known
- Connected to the selected ANGLE

**Rules**:
```yaml
OUTCOME_RULES:
  quantification: "Numbers where profile supports them"
  timeframe: "Include if data supports"
  angle_alignment: "Outcome must match selected angle"
  forbidden:
    - Vague transformations ("better results")
    - Claims not in profile data
    - Mixed-angle outcomes
```

**Examples by Angle**:

| Angle | Outcome Example |
|-------|-----------------|
| PROFIT | "22% average margin improvement. 100+ agencies served." |
| TIME | "From 60-hour weeks to 40. Same revenue, different life." |
| SYSTEM | "3x capacity, same team. Quality that doesn't depend on who's working." |

---

## Section 5: CTA

**Purpose**: Single clear action

**Rules**:
```yaml
CTA_RULES:
  format: "Action verb + Low friction"
  risk_reducers:
    - "Free"
    - "No obligation"
    - "30 minutes"
  button_text: "3-5 words"
  forbidden:
    - "Learn More" (vague)
    - "Submit" (transactional)
    - Multiple CTAs
```

**Examples**:
```
"Book your free system analysis"
"Get your capacity audit"
"See how it works"
```

---

## Complete Ad Example

**Angle**: PROFIT
**Headline Type**: A (Result-Driven)

```
HEADLINE: "45% higher margins without more staff"

HOOK: Your margins shrink every time you grow. Here's why.

PAIN: Revenue goes up, profit goes sideways. Each new client just means more chaos.

MECHANISM: Process architecture before automation. So every addition multiplies capacity—not complexity.

OUTCOME: 22% average margin improvement. 100+ agencies served.

CTA: Book your free system analysis →
```

---

## Platform Formatting

### Facebook/Instagram

```
[HEADLINE]: 40 chars max
[PRIMARY TEXT]: HOOK + PAIN + MECHANISM + OUTCOME (125 chars optimal)
[DESCRIPTION]: CTA reinforcement (30 chars)
[BUTTON]: CTA text
```

### LinkedIn

```
[HEADLINE]: 70 chars max
[INTRO TEXT]: Full HPMOC (150 chars optimal)
[BUTTON]: CTA text
```

### Google Ads

```
[HEADLINE 1]: Hook/Outcome (30 chars)
[HEADLINE 2]: Mechanism (30 chars)
[HEADLINE 3]: CTA (30 chars)
[DESCRIPTION]: Pain + Outcome (90 chars)
```

---

## Ad Rules Summary

```yaml
AD_RULES:
  structure:
    - "HOOK → PAIN → MECHANISM → OUTCOME → CTA"
    - "One clear idea per ad"
    - "No mixed messages"

  headline:
    - "Exactly ONE headline type per ad"
    - "Platform character limits enforced"
    - "No emotional exaggeration"
    - "Promise must be supported by landing page"

  angle:
    - "ONE angle per ad"
    - "Never mix angles"
    - "Claims must be from allowed_claims for angle"

  guardrails:
    - "No superlatives without data"
    - "No promises without mechanism"
    - "All claims traced to profile"
```

---

## Cross-Reference

For headline types and rules, see:
- [headline-types.yaml](headline-types.yaml)

For angle definitions and claim mapping, see:
- [angle-system.yaml](angle-system.yaml)

For global guardrails, see:
- [../GUARDRAILS.md](../GUARDRAILS.md)
