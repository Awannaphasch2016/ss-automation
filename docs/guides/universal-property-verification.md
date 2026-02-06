# Universal Property Verification Guide

**Principle #25 Detailed Implementation**

This guide contains the full methodology for Universal Property Verification. For the core insight, see CLAUDE.md Principle #25.

**Derivation**: This principle derives from axioms A2 (verify don't assume), A5 (evidence hierarchy), and A8 (completeness requires enumeration). See [principles.yaml](../../.claude/kernel/principles.yaml) for full derivation chain.

---

## Universal Verification Protocol

```
1. IDENTIFY claim type (correctness, sameness, completeness)
2. DECOMPOSE entity into appropriate units (not just prominent ones)
3. ENUMERATE all units explicitly (N = count)
4. VERIFY each unit systematically
5. REPORT coverage: "X of Y verified (Z%)"
6. REQUIRE 100% for universal claims (or explicit threshold)
```

---

## Claim Types

### Correctness Claims ("system works")

Verify all 5 levels:

| Level | What to Verify | Example |
|-------|----------------|---------|
| **L0 (User)** | User can X | User can login |
| **L1 (Service)** | Lambda returns Y | Auth endpoint returns 200 |
| **L2 (Data)** | Database has Z | Session record exists |
| **L3 (Infra)** | A can reach B | Lambda can reach DynamoDB |
| **L4 (Config)** | X is set to Y | JWT_SECRET is configured |

### Sameness Claims ("A matches B")

Decompose into **FOUR layers**:

```
Layer 1 (Elements): What components exist
Layer 2 (Appearance): How each element looks (styling, colors, typography)
Layer 3 (Spatial): How elements relate spatially (above, below, inside, adjacent, overlapping)
Layer 4 (Behavior): How elements respond (scroll animations, hover effects, click interactions)

Elements match ≠ Appearance match ≠ Spatial match ≠ Behavior match
All four layers required for full "same" claim
```

### Completeness Claims ("all X have Y")

- Enumerate all instances of X
- Verify: ∀ x: HasProperty(x, Y)
- Report coverage: "X of Y verified"

---

## Anti-Patterns

### Prominent Sample Bias

Testing only the most visible part and assuming results generalize.

**Symptoms**:
- Testing only homepage, not other pages
- Checking only happy path, not edge cases
- Stopping at first success

**Fix**: Explicit enumeration + coverage reporting. "X of Y verified (Z%)"

### Structural Proxy Bias

Substituting structural verification for perceptual/behavioral verification.

**Symptoms**:
- Verifying "elements present" instead of "elements look right"
- Checking if CSS exists instead of observing visual result
- Decomposing into structural units only, ignoring visual/content units

**Fix**: Verify at the correct layer. Structure (L1) ≠ Appearance (L2).

### Spatial Relationship Blindness

Verifying elements exist without verifying their spatial relationships.

**Symptoms**:
- "Video exists ✓, Stats exist ✓" but missing "Video ABOVE stats"
- Decomposing into elements (what exists) but not arrangement (how they relate)
- Missing above/below/inside/overlapping relationships

**Fix**: Add spatial verification (L3) to your checklist.

---

## Extraction Primitives

Domain-polymorphic commands for each verification layer:

| Layer | Command | Extracts | Domain Examples |
|-------|---------|----------|-----------------|
| L1 | `/extract-structure` | What exists | DOM, endpoints, modules, tables |
| L2 | `/extract-style` | How it looks | CSS tokens, response formats, naming |
| L3 | `/extract-layout` | How things relate | Spatial positions, dependencies, ERD |
| L4 | `/extract-behavior` | How it responds | Animations, rate limits, side effects |

These primitives are **domain-polymorphic**—same command, different implementation per domain (website, api, codebase, database). See [domain_packs/registry.yaml](../../.claude/domain_packs/registry.yaml) for domain bindings.

---

## Layer 4 (Behavior) Verification

**CRITICAL**: Behavior verification REQUIRES runtime testing, not just code inspection.

### The Structural Proxy Bias (L4 Edition)

Most common Layer 4 violation:
- ❌ Checking if animation CSS exists → "animations work"
- ❌ Checking if event handler defined → "interactions work"
- ❌ Assuming code existence = working behavior

### Correct Approach: Runtime + Structural

1. ✅ Execute runtime test (Playwright, manual interaction, or automated test)
2. ✅ Verify behavior works as expected (observe actual outcome)
3. ✅ THEN verify implementation code (as secondary confirmation)

### Example (from Session 2026-01-19)

- ❌ WRONG: "Found `animate-marquee` CSS in tailwind.config.js" → Concluded "animations work" → **FALSE NEGATIVE**
- ✅ RIGHT: "Scrolled page, observed timeline steps animate (opacity 0→1, translateY 30px→0)" → Verified actual behavior → **TRUE POSITIVE**

### Verification Tools by Domain

| Domain | Tool | What It Verifies |
|--------|------|------------------|
| Frontend | Playwright | Automated browser interaction |
| API | curl/Postman | Actual HTTP requests |
| Lambda | AWS test event | Runtime execution |
| Database | SQL client | Actual data state |

**Integration with Principle #20**: "Reading code ≠ Verifying code works" applies especially to Layer 4.

---

## Behavior Verification Commands

- `/sameness "original" "clone"` - Run full sameness test with instrumentation
- `/extract-behavior "url"` - Extract behaviors from a target (alias: `/squeeze`)
- `/compare-behavior "element"` - Compare specific behavior between sites

See [sameness-testing skill](../../.claude/skills/sameness-testing/) for Playwright-based instrumentation.

---

## The Invariant Feedback Loop

```
/invariant → /reconcile → /invariant
  (detect)    (converge)   (verify)
```

Use `/invariant "goal"` to identify what must hold, `/reconcile domain` to fix violations, then `/invariant` again to verify delta = 0.

---

## Spec-Driven Development

For long-running tasks, use specification files to maintain ground truth.

### Layer 1: Feature Specs (`.claude/specs/`)

- **Create**: `/feature "name"` creates PRDs with full context
- **Reference**: Specs declare `refs.invariants` for shared concerns
- **Composition**: Specs can reference other specs via `refs.specs`

### Layer 2: Shared Invariants (`.claude/invariants/`)

- **Cross-feature concerns**: deployment, observability, security
- **Domain-organized**: Not tied to any single feature
- **Referenced**: Multiple feature specs can share these invariants

### PRD Auto-Discovery

When starting work on a feature, **always check for existing PRD first**:

```
1. Check: Does .claude/specs/{feature}/ exist?
2. If YES: Load spec.yaml, invariants.md, constraints.md
3. If NO:  Ask user if PRD should be created (/feature "name")
4. Load: Also load referenced invariants from refs.invariants
```

This ensures feature work starts from defined contracts, not assumptions.

---

## Environment Constraints

| Environment | Characteristics |
|-------------|-----------------|
| local | Mocks, fast feedback |
| dev/stg | Real APIs, integration testing |
| prd | Real APIs + SLAs |

---

## Convergence Tracking

Track verification status in [.claude/state/convergence/](../../.claude/state/convergence/).

---

## Related Commands

- [/invariant](../../.claude/commands/invariant.md) - Generate invariant checklist
- [/reconcile](../../.claude/commands/reconcile.md) - Fix invariant violations
- [/validate](../../.claude/commands/validate.md) - Verify claims

## Related Locations

- [Invariants Directory](../../.claude/invariants/) - System invariant checklists
- [Specifications](../../.claude/specs/) - Feature specifications
