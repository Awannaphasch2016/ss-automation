---
title: Eleven-Primitive Ontology for Agent Kernel
category: architecture
date: 2026-01-20
status: decided
related_adrs: [ADR-011]
tags: [ontology, agent-kernel, protocol, metaphysics]
---

# Eleven-Primitive Ontology for Agent Kernel

## Context

**What problem are we solving?**

The Agent Kernel Protocol needed a formal type system for all components. We were implicitly using OWL-like concepts (Entity, Property, Relation) but hadn't defined what the irreducible primitives were.

Key questions emerged:
1. What are the atoms of agent reasoning?
2. How do we formalize gradient evaluation, sameness verification, and hypothetical reasoning?
3. Should we adopt OWL directly or create our own ontology?

## Options Considered

### Option 1: Minimal Ontology (3 primitives)
Keep only Entity, Property, Relation from OWL.

**Pros**:
- Simple
- Familiar to anyone with OWL background

**Cons**:
- Can't represent processes (only static structure)
- Can't formalize computations (gradient, delta)
- Missing identity (critical for sameness)

### Option 2: OWL Direct Adoption
Use full OWL semantics with owl:Class, owl:ObjectProperty, owl:DatatypeProperty, etc.

**Pros**:
- Established standard
- Rich inference capabilities

**Cons**:
- OWL is designed for machine reasoners, not LLMs
- Claude IS the reasoner - doesn't need formal inference rules
- Overhead without benefit

### Option 3: Custom 11-Primitive Ontology
Define our own primitives across three categories: Static, Dynamic, Computational.

**Pros**:
- Tailored to LLM agent needs
- Covers all implicit concepts already in use
- Enables formal gradient, identity, modality

**Cons**:
- Need to maintain our own definitions
- Learning curve for contributors

## Decision

**What did we choose?**

Option 3: Custom 11-Primitive Ontology

**The 11 Primitives**:

| Category | Primitives |
|----------|------------|
| **Static** | Entity, Property, Relation, Constraint |
| **Dynamic** | State, Event, Process, Context |
| **Computational** | Function, Identity, Modality |

**Why this option?**

1. **Identity** was the missing piece - sameness verification REQUIRES knowing what properties define vs incidental
2. **Function** formalizes gradient evaluation that `/run` already uses
3. **Modality** enables proper `/what-if` reasoning
4. **Process** (renamed from "composite") captures ordered execution
5. OWL structure without OWL overhead - Claude is the reasoner

## Consequences

**Positive**:
- All 53 commands now have formal tuple_binding
- Gradient evaluation has formal type (Function)
- Sameness verification has formal foundation (Identity)
- `/what-if` has formal representation (Modality)

**Negative**:
- Documentation overhead for 11 primitives
- Contributors need to learn ontology

**Risks**:
- Over-formalization: Mitigated by making primitives optional for simple tasks

## Next Steps

- [x] Create ADR-011 documenting the decision
- [x] Update kernel/schema.yaml with all 11 types
- [x] Update CLAUDE.md Principle #29
- [x] Update AGENT-KERNEL.md glossary
- [ ] Review in 30 days to assess adoption

---

**Key Insight**: The ontology maps to philosophical metaphysics - Entity/Property/Relation are the classic "what exists" primitives, State/Event/Process are "what happens" primitives, and Function/Identity/Modality are "how to reason" primitives. This grounding in metaphysics gives the ontology stability.
