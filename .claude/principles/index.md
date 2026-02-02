# Principle Routing Index

**Purpose**: Quick lookup to find which principle cluster to load based on current task.

**Project**: ss-automation (Meta Ads → Google Sheets Automation)

---

## Routing Table

| If you're doing... | Load this cluster | Principles | Applicable |
|--------------------|-------------------|------------|------------|
| **Deploying** to any environment | [deployment-principles.md](deployment-principles.md) | #6, #11, #15, #19, #21 | Future |
| **Writing tests** or fixing test failures | [testing-principles.md](testing-principles.md) | #10, #19 | Yes |
| **Timezone**, data processing | [data-principles.md](data-principles.md) | #16 | Yes |
| **Secrets**, env vars, credentials | [configuration-principles.md](configuration-principles.md) | #13, #24 | Yes |
| **API integration** (Meta, Sheets) | [integration-principles.md](integration-principles.md) | #4, #7, #8 | Yes |
| **Debugging loops**, concept analysis, **semantic clarification** | [meta-principles.md](meta-principles.md) | #9, #12, #28 | Yes |
| **External services** (Vercel, GitHub) | [service-integration-principles.md](service-integration-principles.md) | Hub-spoke | Yes |
| **n8n workflows** (build, debug, deploy) | [n8n-workflow-principles.md](n8n-workflow-principles.md) | N1-N25 (hub) | Yes |
| **n8n core** (expressions, webhooks, merge) | [n8n-core-principles.md](n8n-core-principles.md) | N1-N8 | Yes |
| **n8n deployment** (cloud, Vercel, URLs) | [n8n-deployment-principles.md](n8n-deployment-principles.md) | N9-N12 | Yes |
| **n8n architecture** (Two-Layer, async) | [n8n-architecture-principles.md](n8n-architecture-principles.md) | N13-N17 | Yes |
| **n8n testing** (pytest, fixtures, TDD) | [n8n-testing-principles.md](n8n-testing-principles.md) | N18-N20, N25 | Yes |
| **n8n organization** (folders, tags, visual) | [n8n-organization-principles.md](n8n-organization-principles.md) | N21-N24 | Yes |
| **MCP integration** (adoption, config) | [mcp-adoption-principles.md](mcp-adoption-principles.md) | #34 | Yes |

**Not applicable to ss-automation**:
- Database principles (#3, #5, #14) - no database
- LLM observability (#22) - no LLM
- Shared venv (#17) - standalone project

---

## Keyword Triggers

### Configuration Cluster (Most Used)
**Keywords**: secret, env var, credential, Meta API, Google Sheets, service account, token

**Load**: `configuration-principles.md`

### Integration Cluster (Most Used)
**Keywords**: API, type, JSON, serialize, error, exception, Meta Ads, gspread

**Load**: `integration-principles.md`

### Testing Cluster
**Keywords**: test, pytest, mock, fixture, assertion

**Load**: `testing-principles.md`

### Data Cluster
**Keywords**: timezone, date, datetime, format

**Load**: `data-principles.md`

### Meta Cluster
**Keywords**: debug, stuck, loop, retry, feedback, analysis, sameness, completeness, universal, scope, clarify

**Load**: `meta-principles.md`

### n8n Workflow Cluster (Domain-Specific)
**Hub**: `n8n-workflow-principles.md` (routes to domain files)

| If your task involves... | Load |
|--------------------------|------|
| `$json`, expressions, webhooks, merge nodes | `n8n-core-principles.md` |
| Cloud URLs, sub-workflow invocation, Vercel | `n8n-deployment-principles.md` |
| Two-Layer, async, credentials, modularization | `n8n-architecture-principles.md` |
| pytest, fixtures, test-first protocol | `n8n-testing-principles.md` |
| folders, tags, sticky notes, checkpoints | `n8n-organization-principles.md` |

**General Keywords** (loads hub which routes): n8n, workflow, webhook, node, automation, pipeline

### Occam's Razor / MCP Cluster
**Keywords**: MCP, mcp.json, hook, adoption, minimal, escalation, occam, configuration, tool recognition

**Load**: `mcp-adoption-principles.md` (Principle #34) + [MCP Integration Skill](../skills/mcp-integration/SKILL.md)

### Deployment Cluster (Future)
**Keywords**: deploy, CI/CD, release, Lambda, GitHub Actions

**Load**: `deployment-principles.md`

---

## Multi-Cluster Scenarios (ss-automation specific)

| Task | Clusters Needed |
|------|-----------------|
| Set up Meta API credentials | configuration + integration |
| Set up Google Sheets access | configuration + integration |
| Debug API integration issues | integration + meta |
| Add date range filtering | data + integration |
| Write tests for parser | testing + integration |
| Build n8n workflow chain | n8n-core + n8n-architecture |
| Debug n8n webhook errors | n8n-core (N4) + meta |
| Debug n8n sub-workflow output | n8n-core (N6, N7, N8) |
| Deploy n8n to cloud | n8n-deployment (N9-N12) |
| Write n8n tests | n8n-testing (N18-N20, N25) |
| Organize n8n workflows | n8n-organization (N21-N24) |
| Debug Two-Layer faults | n8n-architecture (N16) + n8n-testing |

---

## Core Principles (Always Loaded)

These are in CLAUDE.md and always apply:

| # | Principle | One-liner |
|---|-----------|-----------|
| 1 | Defensive Programming | Fail fast, no silent failures |
| 2 | Progressive Evidence | Verify weak → strong evidence |
| 18 | Logging Discipline | Log for narrative reconstruction |
| 20 | Execution Boundary | Reading code ≠ verifying it works |
| 23 | Configuration Variation | Choose config mechanism by what varies |
| 25 | Universal Property Verification | Verify ALL units for universal claims (∀) |
| 26 | Thinking Tuple Protocol | Universal reasoning kernel |
| 27 | Commands as Strategy Modes | Commands are modes within Strategy |

---

## Quick Reference

```bash
# Setting up credentials?
Read: .claude/principles/configuration-principles.md

# Integrating APIs?
Read: .claude/principles/integration-principles.md

# Writing tests?
Read: .claude/principles/testing-principles.md

# Date/timezone issues?
Read: .claude/principles/data-principles.md

# Stuck/debugging?
Read: .claude/principles/meta-principles.md

# Deploying? (future)
Read: .claude/principles/deployment-principles.md

# External services (Vercel, GitHub, etc.)?
Read: .claude/principles/service-integration-principles.md

# n8n workflows? (hub routes to domain files)
Read: .claude/principles/n8n-workflow-principles.md

# n8n core (expressions, webhooks, merge)?
Read: .claude/principles/n8n-core-principles.md

# n8n deployment (cloud, Vercel)?
Read: .claude/principles/n8n-deployment-principles.md

# n8n architecture (Two-Layer)?
Read: .claude/principles/n8n-architecture-principles.md

# n8n testing?
Read: .claude/principles/n8n-testing-principles.md

# n8n organization (folders, tags)?
Read: .claude/principles/n8n-organization-principles.md
```

---

## See Also

- **Agent Kernel**: [.claude/AGENT-KERNEL.md](../AGENT-KERNEL.md) - Complete system architecture
- **Skills Index**: [.claude/skills/README.md](../skills/README.md) - Domain expertise modules
- **Commands Index**: [.claude/commands/README.md](../commands/README.md) - Slash commands
