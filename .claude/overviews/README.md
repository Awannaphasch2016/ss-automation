# Overviews

**Purpose**: High-level system and infrastructure overviews for context loading.

Overviews provide comprehensive context about system architecture, infrastructure, and cross-cutting concerns. They are used to:
- Onboard new team members quickly
- Provide context for complex debugging
- Document system-wide patterns and decisions

---

## When to Create an Overview

Create an overview when:
- A subsystem is complex enough to need explanation
- Multiple components interact in non-obvious ways
- Infrastructure setup has important context
- System patterns are worth documenting

---

## Overview Format

```markdown
# [SYSTEM/COMPONENT] Overview

**Purpose**: [What this system/component does]
**Last Updated**: [YYYY-MM-DD]
**Scope**: [What this overview covers]

## Architecture
[High-level architecture diagram or description]

## Components
[List and describe key components]

## Data Flow
[How data flows through the system]

## Key Decisions
[Important architectural decisions and rationale]

## Operational Considerations
[How to operate, monitor, troubleshoot]

## Related Documentation
[Links to related docs, ADRs, guides]
```

---

## Suggested Overviews

### Infrastructure
- AWS architecture overview
- VPC and networking topology
- CI/CD pipeline structure

### Application
- Service architecture overview
- Data model overview
- API surface overview

### Operations
- Monitoring and alerting overview
- Deployment process overview
- Disaster recovery overview

---

## Relationship to Other Documentation

| Document Type | Relationship |
|---------------|--------------|
| ADRs | Overviews reference ADRs for decisions |
| Guides | Guides reference overviews for context |
| Specs | Specs may link to overviews for background |
| CLAUDE.md | Overviews implement principles |

---

*Status: Active - System context documentation*
