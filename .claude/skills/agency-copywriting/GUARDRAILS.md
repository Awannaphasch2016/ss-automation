# Global Copywriting Guardrails

**Mandatory ruleset injected into ALL content-producing agents.**

This is NOT an agent. It is a ruleset that shapes every agent's output.

---

## 1. Positioning Rules

```yaml
POSITIONING_RULES:
  primary_focus:
    - Performance
    - ROI
    - Margin
    - Efficiency

  secondary_focus:
    - Systems
    - Scalability
    - Operational control

  forbidden_angles:
    - Vague branding ("we're different")
    - Emotional hype ("transform your life")
    - Buzzwords ("synergy", "leverage")

  tone:
    style: "Clear, sober, professional, numbers-first"
    voice: "Confident expert, not salesperson"
    register: "High-conviction consulting"
```

### Tone Examples

```
WEAK (avoid):
  "We might be able to help you improve your margins..."
  "Consider potentially exploring our solutions..."

BALANCED (target):
  "Your margins are bleeding from coordination overhead. Here's exactly why."
  "The data shows: 22% average margin improvement across 100+ implementations."

AGGRESSIVE (avoid):
  "YOU NEED THIS NOW OR YOU'LL FAIL"
  "Don't be stupid—everyone knows this"
```

---

## 2. Guardrails (Negative Rules)

```yaml
GLOBAL_GUARDRAILS:

  - rule: "No superlatives without data"
    forbidden_words:
      - best
      - leading
      - top
      - premier
      - "#1"
      - world-class
      - unmatched
      - unparalleled
    allowed_if: "Backed by specific, verifiable metric"
    example_violation: "Best-in-class automation"
    example_compliant: "Ranked #1 in G2 Winter 2024 for agency automation"

  - rule: "No promises without mechanism"
    forbidden_patterns:
      - "Guaranteed results"
      - "Instant success"
      - "Effortless transformation"
      - "Magic solution"
    required: "Explain HOW the outcome is achieved"
    example_violation: "We'll transform your agency"
    example_compliant: "Process architecture before automation—so every addition multiplies capacity instead of complexity"

  - rule: "No unsupported claims"
    requirement: "Every claim must trace to client_profile data"
    verification: "For each claim, identify source field in profile"
    example_violation: "Agencies love our approach"
    example_compliant: "100+ agencies served, 22% average margin improvement"

  - rule: "No vague terms"
    forbidden_terms:
      - innovative
      - cutting-edge
      - next level
      - revolutionary
      - game-changing
      - disruptive
      - synergy
      - leverage (as verb)
      - holistic
      - seamless
      - turnkey
      - best-in-class
      - world-class
      - state-of-the-art
    replacement_strategy: "Replace with specific mechanism or metric"
    example_violation: "Our innovative AI-powered solution"
    example_compliant: "AI workflows that handle client onboarding in 10 minutes instead of 2 hours"
```

---

## 3. Assumption Handling

```yaml
ASSUMPTION_RULE:
  trigger: "Statement not explicitly supported by extracted profile data"

  actions:
    - priority: 1
      action: "Omit the claim entirely"
      rationale: "No claim is better than false claim"

    - priority: 2
      action: "Mark as ASSUMPTION internally"
      syntax: "[ASSUMPTION: reason]"
      visibility: "Internal only—never present to end user"

  critical_rule: "Never present assumptions as facts"

  examples:
    - scenario: "Profile doesn't mention client satisfaction"
      wrong: "Our clients love working with us"
      right: "100+ systems implemented across 50+ agencies"

    - scenario: "No specific timeline data in profile"
      wrong: "Results in just 30 days"
      right: "Implementation typically 3-8 weeks depending on scope"
```

---

## 4. Claim Verification Protocol

Before writing ANY claim, run this checklist:

### Step 1: Find Source
```
Question: "Which profile field supports this claim?"
If no field: OMIT the claim
```

### Step 2: Verify Specificity
```
Question: "Is the number/metric exact or estimated?"
If estimated: Either get exact number or use range
```

### Step 3: Check Mechanism
```
Question: "Can we explain HOW this result happens?"
If no: Add mechanism OR omit promise
```

### Step 4: Test Guardrails
```
Question: "Does this violate any negative rule?"
Check:
  [ ] No forbidden superlatives
  [ ] No vague terms
  [ ] No promises without mechanism
  [ ] Source exists in profile
```

---

## 5. Claim Traceability Format

Every claim in output should be internally traceable:

```yaml
# Internal format (not shown to end user)
claim: "22% average margin improvement"
source: "client_profile.proof.average_margin_improvement"
mechanism: "Process architecture eliminates coordination overhead"
verified: true

# What appears in copy
"22% average margin improvement across 100+ implementations"
```

---

## 6. Platform-Specific Constraints

```yaml
PLATFORM_LIMITS:
  facebook:
    headline_chars: 40
    primary_text_chars: 125
    description_chars: 30

  linkedin:
    headline_chars: 70
    intro_text_chars: 150

  google:
    headline_chars: 30
    description_chars: 90

  landing_page:
    hero_headline_words: 8
    subheadline_words: 20
    cta_button_words: 4
```

---

## 7. Forbidden vs Allowed Examples

| Category | Forbidden | Allowed |
|----------|-----------|---------|
| **Superlatives** | "Best automation tool" | "G2 #1 ranked, Winter 2024" |
| **Vague** | "Innovative solution" | "AI workflows for client onboarding" |
| **Hype** | "Transform your agency" | "22% margin improvement average" |
| **Unsupported** | "Clients love us" | "100+ agencies, 4.9/5 satisfaction" |
| **No mechanism** | "Get results fast" | "Process architecture → automation → 3x capacity" |

---

## 8. Guardrail Violation Response

When an agent attempts to write violating copy:

```yaml
VIOLATION_RESPONSE:
  - Identify the specific guardrail violated
  - Do NOT output the violating text
  - Rewrite to comply with guardrails
  - If cannot comply: mark as [NEEDS_DATA] and continue

  example:
    attempted: "Our cutting-edge AI delivers revolutionary results"
    violation: "vague terms: cutting-edge, revolutionary"
    rewritten: "AI workflows that reduce manual work by 80%"
```

---

## Quick Reference Card

```
╔══════════════════════════════════════════════════════════╗
║  BEFORE WRITING ANY CLAIM, ASK:                          ║
║                                                          ║
║  1. SOURCE: Where in profile does this come from?        ║
║  2. SPECIFIC: Is this a real number or vague?            ║
║  3. MECHANISM: Can I explain HOW this works?             ║
║  4. GUARDRAILS: Any forbidden words or patterns?         ║
║                                                          ║
║  If ANY answer is "no" → REWRITE or OMIT                 ║
╚══════════════════════════════════════════════════════════╝
```
