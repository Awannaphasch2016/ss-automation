---
title: Semantic Inheritance Framework for Agent Kernel
category: architecture
date: 2026-01-21
status: accepted
related_adrs: [ADR-012]
tags: [agent-kernel, inheritance, composability, templates, voice]
---

# Semantic Inheritance Framework for Agent Kernel

## Context

**What problem are we solving?**

The Agent Kernel needed a composability mechanism for commands, skills, and templates. Traditional OOP inheritance doesn't translate to prompt-based systems because:

1. Claude is a reasoning engine, not a runtime with method dispatch
2. Inheritance happens at prompt construction time, not execution time
3. OOP's MRO is rigid - the child can only accept, override, or call super()

**Key insight from analysis**: The child should have a **voice** to explain HOW it wants to inherit, enabling Claude to resolve merges semantically.

## Options Considered

### Option 1: Traditional OOP-Style Inheritance
**Pros**:
- Familiar to developers
- Well-understood patterns

**Cons**:
- Doesn't fit prompt-based execution model
- MRO is rigid, child can't express nuanced intent
- Wastes Claude's natural language interpretation capability

**Trade-offs**:
- Simplicity vs expressiveness

### Option 2: Semantic Inheritance with Voice (CHOSEN)
**Pros**:
- Child expresses intent in natural language
- Claude interprets and resolves semantically
- Self-documenting (voice explains design decisions)
- Flexible merge strategies beyond simple sequencing

**Cons**:
- New paradigm to learn
- Non-deterministic (Claude's interpretation may vary)

**Trade-offs**:
- Complexity vs flexibility

### Option 3: Pure Composition (No Inheritance)
**Pros**:
- Simple, no inheritance concepts

**Cons**:
- Loses reusability benefits
- Every command duplicates common patterns

## Decision

**What did we choose?**

Semantic Inheritance with Voice - a template-based inheritance system where children have a "voice" to explain how they want to inherit from parents.

**Why this option?**

1. Leverages Claude's strength (natural language interpretation)
2. Enables nuanced inheritance that OOP can't express
3. Self-documenting through intent declarations
4. Prompt-native - works with how LLMs process text

## Implementation Summary

**Schema Types** (in `kernel/schema.yaml` v2.0):
- Template, Slot, Voice, MergeStrategy, TemplateInstance, TemplateRegistry

**Base Templates** (in `templates/registry.yaml`):
- investigator: gather → analyze → conclude
- synthesizer: collect → organize → format → deliver
- validator: setup → execute → evaluate → report
- explorer: scope → search → evaluate → select
- deployer: prepare → validate → execute → verify

**Voice Directives**:
- before, after, instead, wrap, filter, transform, interleave, extend

**Documentation**:
- Principle #30 in CLAUDE.md
- Section 8 in AGENT-KERNEL.md
- ADR-012

## Consequences

**Positive**:
- Semantic merge resolution based on intent
- Self-documenting inheritance design
- Flexible composition patterns

**Negative**:
- Learning curve for new paradigm
- Non-deterministic interpretation (mitigated by directive hints)

## Next Steps

- [x] Add schema types to kernel/schema.yaml
- [x] Create templates registry with base templates
- [x] Document Principle #30 in CLAUDE.md
- [x] Update AGENT-KERNEL.md with Templates section
- [x] Create ADR-012
- [ ] Create example commands that use template extension
- [ ] Add skill that demonstrates multi-inheritance with voice

---

**Related**: ADR-012: Semantic Inheritance Framework for Agent Kernel
