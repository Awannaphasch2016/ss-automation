# Landing Page Framework (AEPSPA)

**Deterministic 6-section structure for landing page copy.**

The agent fills this framework—never invents or reorders sections.

---

## Framework: ATTENTION → EMPATHY → PROBLEM → SOLUTION → PROOF → ACTION

| Section | Purpose | Psychology |
|---------|---------|------------|
| **ATTENTION** | Capture attention in 3 seconds | Position + Value Prop |
| **EMPATHY** | Remove self-blame, create safety | Emotional connection |
| **PROBLEM** | Mirror their situation exactly | Recognition |
| **SOLUTION** | Present your approach | Differentiation |
| **PROOF** | Show it works | Credibility |
| **ACTION** | Single clear CTA | Conversion |

---

## Section 1: ATTENTION (Hero)

**Psychology**: Capture attention + Position

**Must accomplish in 3 seconds**:
- WHO this is for
- WHAT problem you solve
- WHY you're different

**Structure**:
```
[Headline]: Value proposition (5-8 words max)
[Subheadline]: Expand on the promise (1-2 sentences)
[CTA Button]: Clear next step
[Optional]: Visual that reinforces message
```

**Rules**:
```yaml
ATTENTION_RULES:
  headline_length: "5-8 words maximum"
  must_answer:
    - "Who is this for?"
    - "What do they get?"
  forbidden:
    - Generic statements ("We help businesses grow")
    - Feature-focused ("AI-powered automation platform")
    - No clear audience ("Solutions for everyone")
```

**Example**:
```
Headline: "More Margin. More Capacity."
Subheadline: "Scale your agency through process architecture—not by hiring more people."
CTA: "Book Strategy Call"
```

---

## Section 2: EMPATHY (Emotional Reframe)

**Psychology**: Remove self-blame → Create emotional safety

**Must accomplish**:
- Acknowledge their struggle is REAL
- Remove personal blame ("It's not your fault")
- Normalize the problem

**Structure**:
```
[Headline]: "It's Not Your Fault"
[Body]: Explain WHY the problem exists despite their efforts.
        The system/market/tools failed them, not their effort.
```

**Rules**:
```yaml
EMPATHY_RULES:
  tone: "Supportive, understanding—not condescending"
  must_include:
    - Acknowledgment of effort
    - External attribution (system, market, advice)
  forbidden:
    - Making them feel stupid
    - Blame language
    - Lecturing tone
```

**Example**:
```
"You've worked harder than anyone. Built something real.
Yet somehow, growth has become your biggest source of stress.

It's not your fault.

The business advice you followed—hire more, add tools,
systematize later—was designed for a different era.
Today's complexity requires architecture-first thinking."
```

**Why this section is critical**:
- People don't buy from people who make them feel stupid
- Must create psychological safety before presenting solution
- Sets up "I understand you" connection

---

## Section 3: PROBLEM (Mirror)

**Psychology**: Recognition ("This is exactly me!")

**Must accomplish**:
- List specific symptoms they experience
- Use THEIR language (not industry jargon)
- Create "I have this!" moments

**Structure**:
```
"Do any of these sound familiar?"

- [Symptom 1]: Specific, relatable pain point
- [Symptom 2]: Another specific pain
- [Symptom 3]: Day-to-day frustration
- [Symptom 4]: Hidden consequence they feel
- [Symptom 5]: The thing they're embarrassed about
```

**Rules**:
```yaml
PROBLEM_RULES:
  format: "Bullet list of symptoms"
  count: "5-7 symptoms maximum"
  language: "Their words, not jargon"
  specificity: "Day-to-day observable symptoms"
  forbidden:
    - Generic problems ("You want to grow")
    - Industry jargon they don't use
    - More than 7 items
```

**Example**:
```
- Every decision and handoff still goes through you
- Margins shrink despite growing revenue
- Quality depends entirely on who's working that day
- Constant firefighting leaves no time for strategy
- Data scattered across 12 different tools
```

---

## Section 4: SOLUTION (Differentiator)

**Psychology**: Why YOUR approach is different

**Must accomplish**:
- Clear distinction from alternatives
- Unique insight or methodology
- "Aha!" moment

**Structure**:
```
[Headline]: The key insight they're missing

[Distinction]:
"[Common approach] does X.
 [Your approach] does Y.
 The difference: [critical insight]"

[Mechanism]: How it actually works
```

**Rules**:
```yaml
SOLUTION_RULES:
  must_include:
    - Contrast with common approach
    - Your unique insight
    - Mechanism explanation
  structure: "Architecture vs Execution distinction"
  forbidden:
    - Feature lists without context
    - Vague transformation promises
    - "We're just better" claims
```

**Example**:
```
"Automation executes tasks.
Architecture defines sequence, responsibilities, exceptions, escalations, and quality control.

Without architecture, automation just speeds up chaos.

We build the architecture first, then automate.
That's why our implementations create capacity—not just speed."
```

---

## Section 5: PROOF (Social Evidence)

**Psychology**: Proof it works for people like them

**Must accomplish**:
- Testimonials from similar businesses
- Specific results mentioned
- Credibility through logos + faces

**Structure**:
```
[Metrics Strip]:
"[Number 1] systems implemented"
"[Number 2] hours saved"
"[Number 3] margin improvement"

[Testimonial]:
[Company Logo]
"[Quote highlighting specific result]"
— [Name], [Title] at [Company]

[Case Study Snippet]:
"[Company] went from [before state] to [after state] in [timeframe]"
```

**Rules**:
```yaml
PROOF_RULES:
  metrics:
    must_be: "Specific numbers, not vague claims"
    forbidden: ["many clients", "years of experience"]
  testimonials:
    must_include:
      - Before state
      - After state
      - Specific metric
    format: "Logo + Quote + Attribution"
  forbidden:
    - Vague claims ("Trusted by many")
    - Unknown logos only
    - No numbers
```

**Example**:
```
Metrics: "100+ systems | 50,000 hours saved | 22% avg margin improvement"

Testimonial:
"Before working with them, I was working 70-hour weeks and still dropping balls.
After implementing their process architecture, my team handles 3x the volume
and I'm back to 40-hour weeks. Margin improved 22% in the first quarter."
— Sarah Chen, CEO at AgencyX
```

---

## Section 6: ACTION (Final CTA)

**Psychology**: Clear, single action to take

**Must accomplish**:
- ONE clear next step
- Low-friction entry point
- Reinforce the promise

**Structure**:
```
[Headline]: Reinforce main benefit

[Subtext]: What happens when they click

[CTA Button]: Action-oriented verb
```

**Rules**:
```yaml
ACTION_RULES:
  cta_count: "ONE primary CTA"
  button_text:
    style: "Action verb (Book, Get, Start)"
    forbidden: ["Submit", "Learn More", "Click Here"]
  risk_reducers:
    - "Free"
    - "No obligation"
    - "30 minutes"
    - "Cancel anytime"
  placement: "CTA appears 3+ times throughout page"
```

**Example**:
```
"Ready to Build Your Process Architecture?"

Book a free 30-minute system analysis.
We'll identify your biggest bottlenecks and
outline a path forward—no obligation.

[Book Your Strategy Call]
```

---

## Section Order Summary

```
1. ATTENTION  → Capture attention (3 seconds)
2. EMPATHY    → Create safety ("It's not your fault")
3. PROBLEM    → Mirror their situation
4. SOLUTION   → Present your approach
5. PROOF      → Show it works
6. ACTION     → Close with clear CTA
```

**Do not skip sections.** Each one sets up the next.

---

## Cross-Reference

This framework is a simplified version of the 14-section framework in `sales-landing-page` skill.

For more detailed psychological structure, see:
- [sales-landing-page/SECTION-FRAMEWORK.md](../../sales-landing-page/SECTION-FRAMEWORK.md)
- [sales-landing-page/COPYWRITING-PRINCIPLES.md](../../sales-landing-page/COPYWRITING-PRINCIPLES.md)

The 6-section AEPSPA framework maps to the 14-section framework:

| AEPSPA | 14-Section Equivalent |
|--------|----------------------|
| ATTENTION | 1. Hero + 2. Trust Strip |
| EMPATHY | 3. Emotional Reframe |
| PROBLEM | 4. Problem Mirror + 5. Consequences + 6. False Solutions |
| SOLUTION | 7. Core Differentiator + 8. Outcomes + 9. Implementation + 10. Process |
| PROOF | 11. Social Proof + 12. ROI/Urgency |
| ACTION | 13. FAQ + 14. Final CTA |
