# Designs

**Purpose**: Design documents for features and changes before implementation.

Design documents capture the thinking process before code is written. They enable:
- Early feedback on approach
- Documentation of alternatives considered
- Reference during implementation
- Post-implementation review

---

## When to Create a Design Document

Create a design document when:
- Feature has multiple implementation approaches
- Change affects multiple components
- Decision has long-term implications
- Stakeholder input is needed before implementation

---

## Design Document Format

```markdown
# Design: [FEATURE_NAME]

**Date**: [YYYY-MM-DD]
**Author**: [NAME]
**Status**: draft | review | approved | implemented | abandoned

## Problem Statement
[What problem are we solving?]

## Goals
[What must this solution achieve?]

## Non-Goals
[What is explicitly out of scope?]

## Proposed Solution
[Detailed description of the approach]

## Alternatives Considered
[Other approaches and why they weren't chosen]

## Technical Details
[Implementation specifics]

## Risks and Mitigations
[What could go wrong and how we'll handle it]

## Dependencies
[What this depends on]

## Timeline
[Key milestones - without time estimates]

## Open Questions
[Unresolved questions that need answers]
```

---

## Design Document Lifecycle

```
draft → review → approved → implemented
                    ↓
                abandoned (if approach changes)
```

### Status Definitions
- **draft**: Initial writing, not ready for review
- **review**: Ready for feedback
- **approved**: Approved for implementation
- **implemented**: Implementation complete
- **abandoned**: Approach changed, document kept for reference

---

## Relationship to Other Documents

| Document Type | Relationship |
|---------------|--------------|
| Specs | Designs become specs after approval |
| ADRs | Significant decisions become ADRs |
| Journals | Quick designs may start as journals |
| Invariants | Designs define expected invariants |

---

## Naming Convention

`[YYYY-MM-DD]-[feature-name].md`

Example: `2024-01-15-user-authentication-redesign.md`

---

*Status: Active - Pre-implementation design documentation*
