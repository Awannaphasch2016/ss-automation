# n8n Workflow Principles Cluster (Hub)

**Load when**: Building, debugging, or modifying n8n workflows. This is the hub document that routes to domain-specific principle files.

**Keywords**: n8n, workflow, webhook, node, automation, pipeline.

**Principles**: N1-N28 (distributed across 5 domain files)

**Source**: Derived from WF-01 through WF-09 debugging sessions (2026-01-27 through 2026-01-28).

---

## Domain Files (Load by Task)

| If you're doing... | Load this cluster | Principles |
|--------------------|-------------------|------------|
| Node expressions, webhooks, merge behavior | [n8n-core-principles.md](n8n-core-principles.md) | N1-N8 |
| Cloud deployment, URL discovery, Vercel | [n8n-deployment-principles.md](n8n-deployment-principles.md) | N9-N12 |
| Two-Layer architecture, async, credentials | [n8n-architecture-principles.md](n8n-architecture-principles.md) | N13-N17 |
| Testing, fixtures, test-first protocol, scope, contracts | [n8n-testing-principles.md](n8n-testing-principles.md) | N18-N20, N25-N28 |
| Folders, tags, visual organization | [n8n-organization-principles.md](n8n-organization-principles.md) | N21-N24 |

---

## Quick Index (All 28 Principles)

| # | Principle | Domain File |
|---|-----------|-------------|
| N1 | Explicit Node References | [core](n8n-core-principles.md) |
| N2 | Partial Update Destructiveness | [core](n8n-core-principles.md) |
| N3 | Cloud vs Local Environment | [core](n8n-core-principles.md) |
| N4 | Webhook Lifecycle | [core](n8n-core-principles.md) |
| N5 | End-to-End Output Verification | [core](n8n-core-principles.md) |
| N6 | Sub-Workflow Data Contracts | [core](n8n-core-principles.md) |
| N7 | Merge Node Branch Semantics | [core](n8n-core-principles.md) |
| N8 | Expression vs Code Node | [core](n8n-core-principles.md) |
| N9 | Cloud Webhook URL Discovery | [deployment](n8n-deployment-principles.md) |
| N10 | Sub-Workflow Invocation | [deployment](n8n-deployment-principles.md) |
| N11 | Landing Page Deployment Format | [deployment](n8n-deployment-principles.md) |
| N12 | Vercel Deployment Verification | [deployment](n8n-deployment-principles.md) |
| N13 | Orchestration-Logic Separation | [architecture](n8n-architecture-principles.md) |
| N14 | Workflow Modularization | [architecture](n8n-architecture-principles.md) |
| N15 | Long-Running Operations | [architecture](n8n-architecture-principles.md) |
| N16 | Two-Layer Fault Isolation | [architecture](n8n-architecture-principles.md) |
| N17 | Credential Management Separation | [architecture](n8n-architecture-principles.md) |
| N18 | Four-Tier Testing Strategy | [testing](n8n-testing-principles.md) |
| N19 | DRY Test Fixtures | [testing](n8n-testing-principles.md) |
| N20 | MCP Testing Automation | [testing](n8n-testing-principles.md) |
| N21 | Folders + Tags Organization | [organization](n8n-organization-principles.md) |
| N22 | Workflow State Checkpointing | [organization](n8n-organization-principles.md) |
| N23 | Visual Organization | [organization](n8n-organization-principles.md) |
| N24 | Tags/Folders API Limitations | [organization](n8n-organization-principles.md) |
| N25 | Test-First n8n Development | [testing](n8n-testing-principles.md) |
| N26 | Topological Scope Testing | [testing](n8n-testing-principles.md) |
| N27 | Connection Contract Validation | [testing](n8n-testing-principles.md) |
| N28 | Sentinel Value Detection | [testing](n8n-testing-principles.md) |

---

## Keyword Triggers

**Core (N1-N8)**:
`$json`, node reference, expression, webhook, 404, merge, deadlock, Code node, typeVersion, `$env`

**Deployment (N9-N12)**:
webhook URL, subdomain, cloud, Execute Workflow, sub-workflow, trigger, Vercel, landing page

**Architecture (N13-N17)**:
Two-Layer, orchestration, Python, FastAPI, modularization, async, timeout, credential, Doppler, secret

**Testing (N18-N20, N25-N28)**:
pytest, test, fixture, MCP, n8n_test_workflow, pin data, four-tier, unit, composition, contract, scope, topological, $json, sentinel, N/A, data flow

**Organization (N21-N24)**:
folder, tag, sticky note, beautify, visual, checkpoint, version, rollback, API limitation

---

## Derivation Graph Overview

```
Core Principles (CLAUDE.md)
├── #1 (Defensive Programming)
│   ├── N1 (Explicit References) [core]
│   └── N21 (Folders + Tags) [organization]
├── #2 (Progressive Evidence)
│   ├── N5 (Output Verification) [core]
│   ├── N12 (Visual Verification) [deployment]
│   ├── N22 (Checkpointing) [organization]
│   └── N24 (API Limitations) [organization]
├── #20 (Execution Boundary)
│   ├── N3 (Environment Parity) [core]
│   ├── N9 (URL Discovery) [deployment]
│   └── N13 (Two-Layer) [architecture]
├── #23 (Configuration Variation)
│   ├── N17 (Credential Separation) [architecture]
│   └── N19 (DRY Fixtures) [testing]
└── #35 (Principle Instantiation)
    └── All N-principles

n8n Architecture Foundation (N13)
└── N13 (Two-Layer Architecture) [architecture]
    ├── N14 (Modularization) [architecture]
    ├── N15 (Async Pattern) [architecture]
    ├── N16 (Fault Isolation) [architecture]
    │   └── N25 (Test-First Protocol) [testing]
    ├── N17 (Credential Separation) [architecture]
    └── N18 (Four-Tier Testing) [testing]
        ├── N19 (DRY Fixtures) [testing]
        ├── N20 (MCP Automation) [testing]
        ├── N25 (Test-First Protocol) [testing]
        └── N26 (Topological Scope Testing) [testing]
            └── N27 (Connection Contract Validation) [testing]
                └── N28 (Sentinel Value Detection) [testing]
```

---

## Related Resources

**Skills** (L2 methodologies):
- [n8n-workflow-development](../skills/n8n-workflow-development/) - Build, debug, maintain workflows
- [two-layer-n8n-architecture](../skills/two-layer-n8n-architecture/) - Design Two-Layer systems

**Domain Knowledge** (L3 patterns):
- [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) - Code examples
- [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) - Error diagnosis

**Commands** (L4 workflows):
- [/beautify-workflow](../commands/beautify-workflow.md) - Visual organization

---

## File Sizes (5-Layer Model Compliance)

| File | Lines | Target | Status |
|------|-------|--------|--------|
| n8n-workflow-principles.md (hub) | ~140 | <200 | OK |
| n8n-core-principles.md | ~120 | <200 | OK |
| n8n-deployment-principles.md | ~90 | <200 | OK |
| n8n-architecture-principles.md | ~130 | <200 | OK |
| n8n-testing-principles.md | ~200 | <200 | OK |
| n8n-organization-principles.md | ~220 | <200 | Slight over |

**Previous**: 800 lines in single file (exceeded 100-300 target)
**After**: 5 domain files + 1 hub file (~140 lines each average)
