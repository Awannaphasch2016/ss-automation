# n8n Architecture Principles (N13-N17)

**Load when**: Designing Two-Layer workflows, deciding where to put logic, managing credentials, handling async operations.

**Keywords**: Two-Layer, orchestration, Python, FastAPI, modularization, sub-workflow, async, timeout, credential, Doppler, secret

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N13 | Orchestration-Logic Separation | n8n orchestrates, Python handles logic |
| N14 | Workflow Modularization | Decompose at 10+ nodes |
| N15 | Long-Running Operations | Async pattern for >30s operations |
| N16 | Two-Layer Fault Isolation | Test results classify fault location |
| N17 | Credential Management Separation | Doppler is ground truth, n8n fetches via Python |

---

## N13: Orchestration-Logic Separation (Two-Layer Architecture)

n8n excels at visual orchestration but struggles with complex logic, debugging, and testing. Code node errors are opaque.

**Rule**: Separate orchestration (n8n) from logic (Python/FastAPI). n8n calls Python via HTTP Request.

**Layer Responsibilities**:

| Layer | Tool | Responsibility |
|-------|------|----------------|
| L1 (Logic) | Python/FastAPI | Business logic, validation, transformation |
| L2 (Orchestration) | n8n | Flow control, triggers, external calls |

**Parent Skill**: [two-layer-n8n-architecture](../skills/two-layer-n8n-architecture/).

---

## N14: Workflow Modularization Threshold

Workflows with 20+ nodes are hard to debug, maintain, and prone to memory issues.

**Rule**: Decompose workflows exceeding 10 nodes into sub-workflows. Each sub-workflow has single responsibility.

**Decomposition Triggers**:
- Node count > 10
- Multiple distinct responsibilities
- Reusable logic across workflows
- Complex branching (3+ paths)

**See**: [SKILL.md](../skills/n8n-workflow-development/SKILL.md) for modularization thresholds.

---

## N15: Long-Running Operation Pattern (Async Webhook)

Webhooks have timeout limits (30-100s). Long operations (LLM chains, batch processing) exceed these.

**Rule**: Operations >30 seconds must use async pattern: return job_id immediately, poll status endpoint.

**Async Pattern**:
```
POST /start-job → returns {job_id}
GET /status/{job_id} → returns {status, result}
```

**When to Use**:
- LLM chain processing
- Batch data operations
- External API with retries
- Any operation with variable duration

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for async webhook pattern.

---

## N16: Two-Layer Fault Isolation Pattern

In Two-Layer Architecture, test results classify fault location. Python tests passing + n8n failing = orchestration fault.

**Rule**: Classify fault type BEFORE debugging. Use fault classification matrix to identify which layer to investigate.

**Fault Classification Matrix**:

| Python Tests | n8n Tests | Fault Location |
|--------------|-----------|----------------|
| Pass | Pass | No fault |
| Pass | Fail | n8n orchestration (expressions, connections) |
| Fail | - | Python logic (algorithm, validation) |

**See**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) for fault classification matrix.

**Parent Skill**: [two-layer-n8n-architecture](../skills/two-layer-n8n-architecture/).

---

## N17: Credential Management Separation (DRY Secrets)

n8n Cloud and Python code use separate credential stores (n8n Credentials vs Doppler). Hardcoding secrets in n8n leads to stale keys and duplicated maintenance.

**Problem**: n8n Cloud blocks `$env` access, so secrets cannot be injected at runtime. n8n Variables (`$vars`) are read-only and managed in n8n UI—a second place to maintain secrets.

**Solution**: Use Two-Layer Architecture for credentials:
1. **Doppler** is the single source of truth for all secrets
2. **Python** exposes a whitelist-based `/secrets/{name}` endpoint
3. **n8n** calls Python to fetch secrets at runtime (WF-10)

**Rule**: Never hardcode secrets in n8n workflows. Use WF-10 sub-workflow to fetch from Doppler via Python.

**Implementation**:
- Python: `GET /secrets/N8N_API_KEY` returns value from Doppler
- n8n: Execute Workflow (WF-10) with `{secret_name: "N8N_API_KEY"}`
- Security: Whitelist of allowed secrets, never return all

**Derived from**: Core Principle #23 (Configuration Variation) + N13 (Two-Layer Architecture).

**See**: `src/api/secrets.py` for Python implementation, WF-10 for n8n workflow.

---

## Derivation Chain

```
Core Principles
├── #20 (Execution Boundary)
│   └── N13 (Two-Layer) — WHERE code runs determines testability
├── #23 (Configuration Variation)
│   └── N17 (Credential Separation) — secrets via single source (Doppler)
└── #35 (Principle Instantiation)
    └── N14, N15, N16 — architecture principles for n8n domain

n8n Architecture Derivations
└── N13 (Two-Layer Architecture)
    ├── N14 (Modularization) — decompose for maintainability
    ├── N15 (Async Pattern) — handle long operations
    ├── N16 (Fault Isolation) — test results classify faults
    └── N17 (Credential Separation) — DRY secrets via Python endpoint
```

---

## Related Clusters

- **Core**: [n8n-core-principles.md](n8n-core-principles.md) (N1-N8) - node mechanics
- **Deployment**: [n8n-deployment-principles.md](n8n-deployment-principles.md) (N9-N12) - cloud deployment
- **Testing**: [n8n-testing-principles.md](n8n-testing-principles.md) (N18-N20, N25) - testing strategies
- **Organization**: [n8n-organization-principles.md](n8n-organization-principles.md) (N21-N24) - workflow organization
