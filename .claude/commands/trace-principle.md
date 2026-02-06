# Trace Principle Command

**Purpose**: Navigate the principle derivation graph to understand WHY a principle exists and HOW to apply it in a specific domain.

**Core insight**: This command makes principle reasoning transparent. Like a stack trace for code execution, it shows the "reasoning trace" for why a principle applies and how it derives from axioms.

---

## Quick Reference

```bash
/trace-principle P1           # Trace derivation of Principle #1
/trace-principle P1 python    # Instantiate P1 for Python domain
/trace-principle --axiom A2   # Find all principles deriving from A2
/trace-principle --chain verification  # Show verification derivation chain
/trace-principle --anti-pattern P25    # List anti-patterns for P25
```

---

## Modes

### 1. Derivation Trace (Default)

Trace a principle back to its axioms with full reasoning chain.

```bash
/trace-principle P1
```

**Output**:
```
═══════════════════════════════════════════════════════════════
PRINCIPLE DERIVATION TRACE: P1 (Defensive Programming)
═══════════════════════════════════════════════════════════════

Statement: "Fail fast and visibly when something is wrong"

DERIVES FROM:
  ├── A1_fail_visibly
  │   "Failures must be visible to be fixed"
  │   Contribution: Core insight that failures must be visible
  │
  └── A3_explicit_over_implicit
      "Explicit is better than implicit"
      Contribution: Failures should be explicit, not hidden

REASONING CHAIN:
  GIVEN: Failures must be visible (A1)
  AND: Explicit is better than implicit (A3)
  THEREFORE: When something is wrong, fail explicitly and immediately.

  The "fast" comes from: the longer a failure hides, the more it compounds.
  The "visibly" comes from: hidden failures can't be fixed.

ANTI-PATTERNS:
  1. Silent fallback
     Description: Catching an error and substituting a default value
     Why bad: Hides the failure, violates A1

  2. Delayed validation
     Description: Validating config on first use, not at startup
     Why bad: Failure happens far from cause, harder to debug
```

### 2. Domain Instantiation

Show how to apply a principle in a specific domain.

```bash
/trace-principle P1 python
```

**Output**:
```
═══════════════════════════════════════════════════════════════
PRINCIPLE INSTANTIATION: P1 → Python
═══════════════════════════════════════════════════════════════

Principle: "Fail fast and visibly when something is wrong"

Domain: python

INSTANTIATION:
  • raise ValueError() not return None
  • assert preconditions at function entry
  • validate all inputs at function boundaries
  • use type hints with runtime checking (pydantic)

ANTI-PATTERNS IN PYTHON:
  • Silent fallback: except Exception: pass
  • Return None on error: return None instead of raise
  • Catch-all exception: except: without re-raise
  • Default values hiding errors: dict.get(key, default_that_hides_bug)

VERIFICATION:
  • No except blocks that swallow errors silently
  • All functions that can fail either return typed error or raise
  • Preconditions validated at function entry
```

### 3. Axiom Query

Find all principles that derive from a specific axiom.

```bash
/trace-principle --axiom A2
```

**Output**:
```
═══════════════════════════════════════════════════════════════
AXIOM: A2 (verify_dont_assume)
═══════════════════════════════════════════════════════════════

Statement: "Verification is stronger than assumption"

Justification:
  Assumptions can be wrong. Verification provides evidence.
  The cost of verification is usually less than the cost of wrong assumptions.

PRINCIPLES DERIVED FROM A2:
  ├── P2_progressive_evidence
  │   "Execution completion ≠ Operational success. Verify through increasingly strong evidence."
  │
  ├── P20_execution_boundary
  │   "Reading code ≠ Verifying code works"
  │
  └── P25_universal_property
      "Before claiming ANY universal property, verify the FULL envelope"

REASONING PATTERN:
  A2 contributes the insight that verification > assumption.
  Derived principles apply this to specific verification contexts:
    • P2: Verifying operations through evidence layers
    • P20: Verifying code works by running it (not reading it)
    • P25: Verifying universal claims by full enumeration
```

### 4. Chain Query

Show a named derivation chain for common reasoning patterns.

```bash
/trace-principle --chain verification
```

**Output**:
```
═══════════════════════════════════════════════════════════════
DERIVATION CHAIN: verification_chain
═══════════════════════════════════════════════════════════════

Description: How to verify something is correct

SEQUENCE:
  1. P1_defensive_programming
     "First, ensure failures are visible"
     Role: Foundation - can't verify if failures hidden

  2. P2_progressive_evidence
     "Then, progress through evidence layers"
     Role: Method - how to gather verification evidence

  3. P20_execution_boundary
     "Remember: verify in actual execution context"
     Role: Context - where verification must happen

  4. P25_universal_property
     "For universal claims, enumerate and verify all"
     Role: Completeness - ensure full coverage

USAGE:
  Apply this chain when asked to verify:
    • API correctness
    • Deployment success
    • Migration completeness
    • Feature implementation
```

### 5. Anti-Pattern Query

List all anti-patterns for a principle with detection hints.

```bash
/trace-principle --anti-pattern P25
```

**Output**:
```
═══════════════════════════════════════════════════════════════
ANTI-PATTERNS: P25 (Universal Property Verification)
═══════════════════════════════════════════════════════════════

ANTI-PATTERN 1: Prominent Sample Bias
  Description: Testing only the most visible part
  Example: Testing homepage but not other pages
  Detection: Claims "all X" after testing only 1-2 X
  Fix: Enumerate all X, verify each, report coverage

ANTI-PATTERN 2: Structural Proxy Bias
  Description: Substituting structural for perceptual verification
  Example: "Elements present" instead of "elements look right"
  Detection: Verification only checks existence, not properties
  Fix: Verify appearance, not just presence

ANTI-PATTERN 3: Spatial Relationship Blindness
  Description: Verifying elements without their relationships
  Example: "Video exists ✓, Stats exist ✓" but missing overlapping
  Detection: Verification checks parts but not arrangement
  Fix: Add spatial relationship verification (above/below/inside)
```

---

## Integration with Thinking Tuple

When a principle is activated via aspects.yaml:

```
/step "implement user validation"
  → Frame detected: implementation
  → Aspect activated: defensive_coding
  → Principle: defensive_programming (links_to "Principle #1")

  # Claude can trace to understand WHY:
  → /trace-principle P1
  → Derivation chain shows: A1 + A3 → fail fast and visibly

  # Claude can instantiate for domain:
  → /trace-principle P1 python
  → Concrete patterns: raise ValueError, assert preconditions
```

---

## Usage Patterns

### During Implementation

When implementing and uncertain about a principle:

```
"I'm not sure how to apply defensive programming here"
→ /trace-principle P1 {domain}
→ Get domain-specific instantiation and anti-patterns
```

### During Review

When reviewing code for principle violations:

```
"Does this code follow P1?"
→ /trace-principle --anti-pattern P1
→ Check code against known anti-patterns
```

### During Debugging

When understanding why reasoning led to a conclusion:

```
"Why did Claude apply this verification?"
→ /trace-principle P2
→ See axiom derivation: A2 (verify > assume) + A5 (evidence hierarchy)
```

### During Learning

When understanding the principle system:

```
"What's the foundation of all verification principles?"
→ /trace-principle --axiom A2
→ See all principles derived from A2 (verify > assume)
```

---

## Source Files

- **Axiom definitions**: `.claude/kernel/axioms.yaml` (grounding layer)
- **Principle derivation graph**: `.claude/kernel/principles.yaml` (derived principles)
- **Aspect integration**: `.claude/kernel/aspects.yaml`
- **Frame detection**: `.claude/kernel/frames.yaml`

---

## See Also

- `/step` - Tuple execution (activates principles via aspects)
- `/invariant` - Generate verification checklist (uses P25)
- `/validate` - Verify claims (uses P2, P20)
- `CLAUDE.md` - Tier-0 principle documentation
