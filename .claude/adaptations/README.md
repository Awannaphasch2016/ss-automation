# Adaptations

**Purpose**: Document how general principles are adapted for specific contexts.

Adaptations bridge the gap between abstract principles and concrete implementation. When a principle needs context-specific adjustment, document the adaptation here.

---

## When to Create an Adaptation

Create an adaptation when:
- A principle applies differently in a specific context
- External constraints require principle modification
- A pattern emerges that extends a principle
- Trade-offs require documented reasoning

---

## Adaptation Format

```markdown
# Adaptation: [PRINCIPLE] for [CONTEXT]

**Principle**: #[NUMBER] - [PRINCIPLE_NAME]
**Context**: [SPECIFIC_CONTEXT]
**Date**: [YYYY-MM-DD]

## Standard Principle
[What the principle normally says]

## Context Constraints
[What makes this context different]

## Adaptation
[How the principle is adapted]

## Rationale
[Why this adaptation is necessary]

## Examples
[Concrete examples of the adaptation in use]
```

---

## Examples

### Principle Adaptation
- Principle #16 (Timezone) adapted for multi-region deployments
- Principle #3 (Database-First) adapted for real-time data requirements
- Principle #11 (Artifact Promotion) adapted for canary deployments

### Context Adaptation
- Testing patterns for Lambda vs. container environments
- Error handling for synchronous vs. asynchronous workflows
- Logging discipline for high-throughput vs. low-volume services

---

## Relationship to Other Directories

| Directory | Relationship |
|-----------|--------------|
| `principles/` | Adaptations extend principles |
| `specs/constraints.md` | Constraints may require adaptations |
| `journals/` | Adaptations may graduate from journals |
| `CLAUDE.md` | Mature adaptations may become principles |

---

## Graduation Path

```
Journal entry (initial observation)
    ↓
Adaptation (documented modification)
    ↓
Principle update (if broadly applicable)
```

---

*Status: Active - Principle customization documentation*
