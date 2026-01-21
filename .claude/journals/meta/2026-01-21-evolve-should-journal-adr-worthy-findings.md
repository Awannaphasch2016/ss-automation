---
title: Evolve Should Journal ADR-Worthy Findings
category: meta
date: 2026-01-21
status: accepted
tags: [evolve, process, adr, journal, meta]
---

# Evolve Should Journal ADR-Worthy Findings

## Context

**What problem are we solving?**

The `/evolve` command detects drift and proposes Agent Kernel updates, but when updates are significant enough to warrant an ADR, there's no automatic documentation of the decision-making process that led to the ADR.

**Observation**: Recent ADRs (011 - Eleven-Primitive Ontology, 012 - Semantic Inheritance) were created AFTER architecture decisions, but the journal entries that capture the "why" behind those decisions were created retroactively.

## The Process Improvement

**Before (implicit)**:
```
/evolve → Find drift → Update Agent Kernel → (maybe) remember to create ADR
```

**After (explicit)**:
```
/evolve → Find drift → Evaluate significance →
  IF ADR-worthy:
    1. Use /journal to document decision context
    2. Update Agent Kernel
    3. Create ADR referencing journal
```

## Rationale

1. **Journals capture the "why" while context is fresh** - The reasoning behind an architecture decision is most accurate immediately after making it.

2. **ADRs can reference journals** - The formal ADR can link to the informal journal for additional context.

3. **Audit trail** - Creates clear lineage from drift detection → decision → implementation.

4. **Self-documenting evolution** - The Agent Kernel's own evolution becomes documented systematically.

## Implementation

Add to `/evolve` command:

```yaml
# After detecting ADR-worthy changes
adr_journaling:
  trigger: "Agent Kernel update affects schema, principles (#26-#30), or adds new primitive types"
  action: "Use /journal to document decision before implementing"
  template: |
    /journal architecture "{decision_title}"

    Context: {what_drift_detected}
    Options: {alternatives_considered}
    Decision: {what_chosen}
    Consequences: {impacts}
```

## Success Criteria

- Every ADR created from `/evolve` has a corresponding journal entry
- Journal entry captures the decision context (not just the outcome)
- ADR references the journal entry in its References section

## Trade-offs

**Pro**: Better documentation, clearer audit trail
**Con**: Adds overhead to `/evolve` execution

**Decision**: The overhead is minimal (few minutes for journal entry) and the documentation value is high for significant changes.

---

**Related**: ADR-011, ADR-012, `/evolve` command, `/journal` command
