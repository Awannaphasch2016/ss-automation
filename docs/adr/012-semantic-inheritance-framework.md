# ADR-012: Semantic Inheritance Framework for Agent Kernel

**Status:** ✅ Accepted
**Date:** 2026-01-21
**Deciders:** Development Team
**Replaces:** None

## Context

The Agent Kernel has evolved to include 11 metaphysical primitives (ADR-011), commands, skills, specs, and DSLPs. However, a critical question remained unanswered:

**How do Agent Kernel components compose?**

Traditional OOP inheritance uses method dispatch at runtime with a predetermined Method Resolution Order (MRO). But Claude is not a runtime with method dispatch—it's a reasoning engine that processes text/prompts.

### The Problem

When a command or skill wants to "inherit" from another:
1. How does it express which capabilities to reuse?
2. How does it customize inherited behavior?
3. How are conflicts resolved when inheriting from multiple sources?

OOP's answer (MRO, `super()`) doesn't translate to prompt-based systems because:
- There's no runtime method dispatch
- "Inheritance" happens at prompt construction time, not execution time
- The child has no way to express *how* it wants to inherit (only *what* to override)

### Key Insight

The child should have a **voice** to explain its inheritance intent. Instead of rigid MRO, Claude can interpret the child's natural language explanation and resolve inheritance semantically.

## Decision

We adopt **Semantic Inheritance** as the agent-native composability mechanism for the Agent Kernel.

### Core Concepts

| Concept | Definition | OOP Equivalent |
|---------|------------|----------------|
| **Template** | Abstract structure with slots | Abstract class |
| **Slot** | Placeholder children fill with prompts | Abstract method |
| **Voice** | Child's explanation of inheritance intent | (none - new concept) |
| **MergeStrategy** | How to combine multiple parents | Method Resolution Order |

### The Voice Mechanism

The child uses `voice` to explain HOW it wants to inherit:

```yaml
/forensic-investigator:
  extends: investigator
  voice:
    - slot: gather
      intent: |
        I need parent's systematic gathering, but adapted for forensic context.
        Prioritize volatile evidence before stable evidence.
        Preserve chain of custody for all artifacts.
      directive: wrap
      wrapper:
        before: "Initialize chain-of-custody log"
        after: "Seal evidence with timestamps and hashes"
```

Claude interprets the `intent` to generate appropriate behavior, while `directive` provides a structural hint.

### Voice Directives

| Directive | Meaning | Example Use Case |
|-----------|---------|------------------|
| `before` | Child first, then parent | Setup context before parent runs |
| `after` | Parent first, then child | Add to parent's output (like super()) |
| `instead` | Replace parent completely | Override entirely |
| `wrap` | Child provides context, parent runs inside | Establish preconditions/postconditions |
| `filter` | Parent runs, child filters output | Narrow parent's results |
| `transform` | Parent runs, child transforms output | Adapt parent's format |
| `interleave` | Alternate parent and child steps | Complex multi-step composition |
| `extend` | Parent + child additions | Add capabilities without changing parent |

### Multi-Inheritance with Voice

When conflicts arise (e.g., both parents have `conclude` slot):

```yaml
/deep-analyst:
  extends: [investigator, synthesizer]
  voice:
    - slot: conclude
      intent: |
        investigator.conclude produces raw findings.
        synthesizer.conclude formats them nicely.
        I want: investigator first (substance), then synthesizer (polish).
      directive: sequential
  merge:
    conclude:
      mode: sequential
      order: [investigator, synthesizer]
```

### Base Templates

Five foundational templates in `.claude/templates/registry.yaml`:

| Template | Slots | Purpose |
|----------|-------|---------|
| `investigator` | gather → analyze → conclude | Systematic investigation |
| `synthesizer` | collect → organize → format → deliver | Knowledge synthesis |
| `validator` | setup → execute → evaluate → report | Verification patterns |
| `explorer` | scope → search → evaluate → select | Divergent exploration |
| `deployer` | prepare → validate → execute → verify | Deployment workflows |

### Schema Types

Added to `.claude/kernel/schema.yaml` (v2.0):
- `Template` - Abstract structure with slots
- `Slot` - Placeholder with type, default, constraints
- `Voice` - Child's inheritance intent expression
- `MergeStrategy` - Conflict resolution for multi-inheritance
- `TemplateInstance` - Concrete instantiation with fills and voice
- `TemplateRegistry` - Collection of available templates

## Consequences

### Positive

1. **Semantic merge resolution**: Claude interprets intent, not rigid MRO
2. **Self-documenting**: Voice explains WHY inheritance is designed this way
3. **Flexible composition**: Merge strategies beyond simple sequencing
4. **Context adaptation**: Child explains its unique requirements
5. **Prompt-native**: Works with how LLMs actually process text

### Negative

1. **Complexity**: More concepts to understand than simple OOP inheritance
   - **Mitigation**: Good examples and templates
2. **Non-deterministic**: Claude's interpretation may vary
   - **Mitigation**: Directive provides structural hint; intent refines semantics
3. **Learning curve**: New paradigm for developers used to OOP
   - **Mitigation**: Principle #30 documentation with clear examples

### Neutral

- Templates exist at design time, not runtime
- Voice is optional if simple slot filling is sufficient
- Backward compatible: existing commands work without templates

### Migration Required

1. **Schema update**: Added types to `kernel/schema.yaml` ✅
2. **Template registry**: Created `.claude/templates/registry.yaml` ✅
3. **Documentation**: Added Principle #30 to CLAUDE.md ✅
4. **AGENT-KERNEL.md**: Added Section 8 (Templates) ✅
5. **metadata.yaml**: Added template extension documentation ✅

## Alternatives Considered

### Alternative 1: Traditional OOP-Style Inheritance

**Description**: Use standard class inheritance with MRO.

**Rejected because**:
- Claude doesn't have runtime method dispatch
- MRO is rigid; child can't express nuanced inheritance intent
- Doesn't leverage Claude's strength (natural language interpretation)

### Alternative 2: Pure Composition (No Inheritance)

**Description**: Only use explicit composition, no inheritance metaphor.

**Rejected because**:
- Loses reusability benefits of inheritance
- Every command would duplicate common patterns
- No structured way to specialize general templates

### Alternative 3: Trait-Based Mixins

**Description**: Define traits with capabilities, compose via trait lists.

**Considered but simplified**:
- Traits are useful but add complexity for dependency tracking
- Voice + Templates covers 90% of use cases with simpler model
- Can add traits later if needed

### Alternative 4: Directive-Only (No Intent)

**Description**: Only use structural directives without natural language intent.

**Rejected because**:
- Loses semantic flexibility
- Reduces to OOP-like rigidity
- Doesn't leverage Claude's reasoning capability

## References

- **Principle #30**: CLAUDE.md - Semantic Inheritance documentation
- **Schema**: `.claude/kernel/schema.yaml` - Type definitions
- **Templates**: `.claude/templates/registry.yaml` - Base template library
- **AGENT-KERNEL.md**: Section 8 - Templates documentation
- **ADR-011**: Eleven-Primitive Ontology (foundation for this decision)

## Related Decisions

- **ADR-011**: Established the ontological foundation (11 primitives)
- **Future**: May add trait system if more granular composition needed
