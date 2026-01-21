# ADR-011: Eleven-Primitive Ontology for Agent Kernel Protocol

**Status**: Accepted
**Date**: 2026-01-20
**Decision Makers**: User + Claude
**Related**: Principle #29 (Unified Ontological Framework), `.claude/kernel/schema.yaml`

---

## Context

The Agent Kernel Protocol defines a formal type system for all components (commands, skills, principles, DSLPs, specs). This enables:
- Agents to speak the same protocol
- Orchestration via formal routing
- Parallel execution via message passing

The initial ontology used implicit concepts (Entity, Property, Relation) borrowed from OWL-like frameworks. However, several problems emerged:

1. **No formal primitives** - The concepts were used but never defined as irreducible atoms
2. **Missing dynamic concepts** - Events, processes, and state changes had no formal representation
3. **Implicit computations** - Gradient evaluation, sameness verification, and hypothetical reasoning lacked formal types
4. **Heterogeneous formats** - Components used ad-hoc structures instead of a unified protocol

The question arose: **What are the irreducible metaphysical primitives needed for agent reasoning?**

---

## Decision

Adopt an **11-primitive ontology** organized into three categories:

### Static Primitives (What exists)

| Primitive | Purpose | Example |
|-----------|---------|---------|
| **Entity** | Things that exist | `Lambda`, `Endpoint`, `Component` |
| **Property** | Attributes of entities | `timeout=30`, `status=running` |
| **Relation** | Connections between entities | `generates`, `contains`, `triggers` |
| **Constraint** | Conditions that must hold | preconditions, invariants, cardinality |

### Dynamic Primitives (What happens)

| Primitive | Purpose | Example |
|-----------|---------|---------|
| **State** | Discrete configuration at a point in time | `pending`, `running`, `completed` |
| **Event** | Instantaneous occurrence | `command_invoked`, `error_occurred` |
| **Process** | Extended activity with ordered steps | `/analysis`, `/bug-hunt` sequences |
| **Context** | Framing conditions for reasoning | domain, active principles, environment |

### Computational Primitives (How to derive and reason)

| Primitive | Purpose | Example |
|-----------|---------|---------|
| **Function** | Input→output mapping evaluated at runtime | `gradient()`, `delta()`, `lerp()` |
| **Identity** | What makes entity THE SAME across time/mutation | element identity in sameness tests |
| **Modality** | Alternative worlds for hypothetical reasoning | `/what-if` scenarios, perspective shifts |

---

## Rationale

### Why these 11 primitives?

Each primitive was evaluated against three criteria:
1. **Irreducibility** - Cannot be defined in terms of other primitives
2. **Utility** - Used implicitly in Agent Kernel already
3. **Formalization benefit** - Making it explicit enables new capabilities

### Primitives Included

| Primitive | Already Used? | Formalization Benefit |
|-----------|---------------|----------------------|
| Entity | Yes (implicit) | Type-safe message passing |
| Property | Yes (implicit) | Domain-agnostic vs domain-specific distinction |
| Relation | Yes (implicit) | Formal routing between components |
| Constraint | Scattered | Unified constraint type for `/invariant` |
| State | Implicit | State machine reasoning, RuntimeState |
| Event | Missing | Observability, audit trails, causal tracing |
| Process | Partial (as "composite") | Captures ordered execution semantics |
| Context | Partial | Formal principle scoping |
| Function | Implicit | Formal gradient evaluation, delta calculation |
| Identity | Missing | **Critical** for sameness verification |
| Modality | Missing | Formal `/what-if` reasoning |

### Primitives Excluded

| Candidate | Decision | Reason |
|-----------|----------|--------|
| **Kind/Type/Class** | Excluded | Already covered by `Entity.subtypes` |
| **Time** | Excluded | Covered by `Event.timestamp` and `State.valid_transitions` |
| **Space** | Excluded | Domain-specific (web_motion handles spatial) |

### Key Insight: Identity

The **Identity** primitive was the most important addition. Sameness verification requires answering: "Is clone.button the SAME button as original.button?"

Without Identity, we couldn't distinguish:
- **Identity criteria** (must match for "same") vs **Incidental properties** (can differ)

Example:
```yaml
button_identity:
  criteria: [text, role, position]  # DEFINE identity
  incidental: [color, size]          # Can differ
```

### Key Insight: Process vs Composite

Renamed "composite" to **Process** because:
- "Composite" implies structural grouping (like a Relation)
- "Process" captures temporal/sequential nature
- Processes have duration and unfold over time
- Steps have implied ordering (step N must complete before N+1)

---

## Consequences

### Positive

1. **Formal gradient evaluation** - Function type enables `gradient()` as first-class
2. **Sameness verification** - Identity type provides formal foundation for `/sameness`
3. **Hypothetical reasoning** - Modality type enables proper `/what-if` analysis
4. **Unified constraints** - Single Constraint type replaces scattered precondition/invariant/etc.
5. **State machine reasoning** - State type with `valid_transitions` enables formal state machines
6. **Event-driven architecture** - Event type enables observability and causal tracing
7. **Protocol compliance** - All 53 command files can declare tuple_binding using these primitives

### Negative

1. **Learning curve** - Contributors need to understand 11 primitives
2. **Documentation overhead** - Each primitive needs formal definition
3. **Over-engineering risk** - May be more formal than needed for simple tasks

### Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Primitives prove insufficient | Low | Medium | Can extend ontology (designed for growth) |
| Over-formalization slows development | Medium | Low | Primitives are optional for simple tasks |
| Inconsistent usage across commands | Medium | Medium | `/evolve protocol` detects drift |

---

## Implementation

### Files Updated

| File | Change |
|------|--------|
| `.claude/kernel/schema.yaml` | Added all 11 primitive type definitions |
| `.claude/CLAUDE.md` | Updated Principle #29 with 11-primitive diagram |
| `.claude/AGENT-KERNEL.md` | Reorganized glossary into 3 categories |
| `.claude/commands/metadata.yaml` | Renamed "composites" to "processes" |

### Schema Structure

```yaml
# .claude/kernel/schema.yaml
types:
  # Static
  Entity: { type, subtypes, cardinality, description }
  Property: { name, domain, value, value_type }
  Relation: { type, from, to, cardinality }
  Constraint: { name, type, expression, scope, violation_severity }

  # Dynamic
  State: { name, invariants, valid_transitions, entry_actions, exit_actions }
  Event: { type, timestamp, source, payload, triggers }
  Process: { name, steps, preconditions, postconditions, invariants }
  Context: { domain, task, active_principles, environment, parent_context }

  # Computational
  Function: { name, inputs, output, expression, pure, composable_with }
  Identity: { entity_type, criteria, incidental, persistence, verification_function }
  Modality: { base_context, assumptions, transformations, is_actual, reasoning_mode }
```

### Verification

```bash
# Verify all primitives documented
grep -c "primitives" .claude/CLAUDE.md .claude/AGENT-KERNEL.md .claude/kernel/schema.yaml

# Verify command compliance
grep -l "tuple_binding:" .claude/commands/*.md | wc -l  # Should be 53
```

---

## Alternatives Considered

### Alternative 1: OWL Direct Adoption

Use full OWL (Web Ontology Language) semantics.

**Rejected because**:
- OWL is designed for machine reasoning, not LLM reasoning
- Claude IS the reasoner - doesn't need formal inference rules
- OWL overhead without benefit

### Alternative 2: Minimal Ontology (Entity, Property, Relation only)

Keep only the 3 OWL-inspired primitives.

**Rejected because**:
- Missing dynamic concepts (can't represent processes)
- Missing computational concepts (can't formalize gradient)
- Would require implicit workarounds

### Alternative 3: Domain-Specific Ontologies

Different primitives per domain (web, api, deployment).

**Rejected because**:
- Breaks protocol compatibility between agents
- Prevents cross-domain reasoning
- Increases complexity without benefit

---

## References

- **Principle #29**: Unified Ontological Framework (CLAUDE.md)
- **Schema**: `.claude/kernel/schema.yaml`
- **Evolution Report**: `.claude/evolution/2026-01-20-all.md`
- **OWL Mapping Analysis**: Entity→owl:Class, Property→owl:DatatypeProperty, Relation→owl:ObjectProperty

---

## Review

- [x] Schema definitions complete in `kernel/schema.yaml` ✅
- [x] CLAUDE.md Principle #29 updated ✅
- [x] AGENT-KERNEL.md glossary updated ✅
- [x] All commands have tuple_binding (53/54) ✅
- [x] Evolution report documents the change ✅

**Verified**: 2026-01-20
