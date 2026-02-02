# n8n Workflow Principles Cluster

**Load when**: Building, debugging, or modifying n8n workflows. Keywords: n8n, workflow, webhook, node, automation, pipeline.

**Principles**: N1-N17 (n8n-specific)

**Related skill**: [n8n-workflow-development](../skills/n8n-workflow-development/) — L2 methodologies, checklists, decision trees

**Patterns & Code**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) — L3 code examples

**Troubleshooting**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) — L3 error diagnosis

**Source**: Derived from WF-01 through WF-09 debugging sessions (2026-01-27 through 2026-01-28).

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N1 | Explicit Node References | `$json` reads from preceding node, not intended node |
| N2 | Partial Update Destructiveness | API updates replace parameters, not merge |
| N3 | Cloud vs Local Environment | n8n Cloud has $env restrictions and version limits |
| N4 | Webhook Lifecycle | Webhooks must be registered (workflow active) |
| N5 | End-to-End Output Verification | HTTP 200 ≠ correct data returned |
| N6 | Sub-Workflow Data Contracts | Sub-workflows may return partial/raw data |
| N7 | Merge Node Branch Semantics | Wrong merge mode causes deadlock |
| N8 | Expression vs Code Node | Complex logic fails in expressions |
| N9 | Cloud Webhook URL Discovery | Discover subdomain via health_check |
| N10 | Sub-Workflow Invocation | Match invocation method to trigger type |
| N11 | Landing Page Deployment Format | WF-06b expects landing_page_package wrapper |
| N12 | Vercel Deployment Verification | Layer 4 visual verification required |
| N13 | Orchestration-Logic Separation | n8n orchestrates, Python handles logic |
| N14 | Workflow Modularization | Decompose at 10+ nodes |
| N15 | Long-Running Operations | Async pattern for >30s operations |
| N16 | Two-Layer Fault Isolation | Test results classify fault location |
| N17 | Credential Management Separation | Doppler is ground truth, n8n fetches via Python |

---

## N1: Explicit Node References (Never Trust $json)

`$json` reads from the **immediately preceding node**, not from your intended data source. When side-effect nodes (Slack, logging) interleave data-producing nodes, `$json` silently reads wrong data.

**Rule**: Use `$('NodeName').item.json` for explicit references when ANY intermediate nodes exist.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for code examples.

---

## N2: Partial Update Destructiveness (Read-Modify-Write)

n8n's API `updateNode.parameters` performs **full replacement**, not merge. Updating one field deletes all others.

**Rule**: Always read current node state, modify, then write back complete parameters object.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for read-modify-write pattern.

---

## N3: Cloud vs Local Environment Parity

n8n Cloud restricts `$env` access, limits node typeVersions, and requires specific parameter formats (e.g., `__rl` resource locator).

**Rule**: Never use `$env` on Cloud. Verify typeVersions are available. Use `n8n_health_check(mode="diagnostic")` to discover environment.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for environment configuration examples.

---

## N4: Webhook Lifecycle Management

Webhooks are stateful: they must be registered (workflow activated) before receiving requests. Modifications may require re-registration.

**Rule**: Activate workflow before testing webhooks. After path changes, deactivate/reactivate.

**See**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) for webhook 404 diagnosis.

---

## N5: End-to-End Output Verification

n8n workflows can return HTTP 200 with null data. "Success" (no error) ≠ correct output.

**Rule**: Verify at Layer 2+ (payload contents), not just Layer 1 (HTTP status). Check final node references correct data source.

**Derived from**: Core Principle #2 (Progressive Evidence Strengthening).

---

## N6: Sub-Workflow Data Contracts (Defensive Output Handling)

When calling sub-workflows, the caller receives output from the **last-executed node**, not necessarily the designed output. Branching logic (Merge, IF) may short-circuit, returning raw intermediate data.

**Rule**: Handle both full AND partial sub-workflow output. Use defensive fallback chains.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for defensive output handling.

---

## N7: Merge Node Branch Semantics

Merge nodes have modes with different behavior: `chooseBranch` deadlocks if only one branch fires; `combine` blocks if either input never fires.

**Rule**: For conditional branches where only ONE path fires, don't use Merge. Connect both IF branches directly to next node.

**See**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) for merge node behavior table.

---

## N8: Expression Engine vs Code Node Semantics

n8n expressions (`={{ }}`) and Code nodes have different JavaScript semantics. Complex logic (nested fallbacks, conditionals) fails silently in expressions.

**Rule**: Use Code nodes for anything beyond simple field access + single fallback.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for expression vs code decision matrix.

---

## N9: n8n Cloud Webhook URL Discovery

n8n Cloud subdomains may not be obvious. Wrong subdomain causes 404 even with correct path.

**Rule**: ALWAYS discover subdomain via `n8n_health_check(mode="diagnostic")` before hardcoding webhook URLs.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for URL discovery pattern.

---

## N10: Sub-Workflow Invocation Methods

n8n has two invocation methods: Execute Workflow node (for Execute Workflow Trigger) and HTTP Request (for Webhook trigger). Wrong method causes "workflow not found" or 404.

**Rule**: Check sub-workflow's trigger type BEFORE choosing invocation method. Match method to trigger.

**See**: [SKILL.md](../skills/n8n-workflow-development/SKILL.md) for invocation decision tree.

---

## N11: React/Tailwind Landing Page Deployment Format

WF-06b expects specific input format with `landing_page_package` containing content. Missing wrapper causes extraction failure.

**Rule**: Wrap content in `landing_page_package` key when calling WF-06b. Include `client_name` at top level.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for landing page package schema.

---

## N12: Vercel Deployment Visual Verification

Deployment "success" (HTTP 200, deployment ID) ≠ visual correctness. Blank pages result from unstripped React imports, unconverted JSX attributes.

**Rule**: Always verify at Layer 4 (visual rendering) after deployment.

**Derived from**: Core Principle #2 (Progressive Evidence Strengthening).

**See**: [troubleshooting.md](../skills/n8n-workflow-development/docs/troubleshooting.md) for deployment error mapping.

---

## N13: Orchestration-Logic Separation (Two-Layer Architecture)

n8n excels at visual orchestration but struggles with complex logic, debugging, and testing. Code node errors are opaque.

**Rule**: Separate orchestration (n8n) from logic (Python/FastAPI). n8n calls Python via HTTP Request.

**Parent Skill**: [two-layer-n8n-architecture](../skills/two-layer-n8n-architecture/).

---

## N14: Workflow Modularization Threshold

Workflows with 20+ nodes are hard to debug, maintain, and prone to memory issues.

**Rule**: Decompose workflows exceeding 10 nodes into sub-workflows. Each sub-workflow has single responsibility.

**See**: [SKILL.md](../skills/n8n-workflow-development/SKILL.md) for modularization thresholds.

---

## N15: Long-Running Operation Pattern (Async Webhook)

Webhooks have timeout limits (30-100s). Long operations (LLM chains, batch processing) exceed these.

**Rule**: Operations >30 seconds must use async pattern: return job_id immediately, poll status endpoint.

**See**: [patterns.md](../skills/n8n-workflow-development/docs/patterns.md) for async webhook pattern.

---

## N16: Two-Layer Fault Isolation Pattern

In Two-Layer Architecture, test results classify fault location. Python tests passing + n8n failing = orchestration fault.

**Rule**: Classify fault type BEFORE debugging. Use fault classification matrix to identify which layer to investigate.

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
- Python: `GET /secrets/N8N_API_KEY` → returns value from Doppler
- n8n: Execute Workflow (WF-10) with `{secret_name: "N8N_API_KEY"}`
- Security: Whitelist of allowed secrets, never return all

**Derived from**: Core Principle #23 (Configuration Variation) + N13 (Two-Layer Architecture).

**See**: `src/api/secrets.py` for Python implementation, WF-10 for n8n workflow.

---

## Derivation Graph

```
Core Principles
├── #1 (Defensive Programming)
│   └── N1 (Explicit References) — never trust implicit data sources
├── #2 (Progressive Evidence)
│   ├── N5 (Output Verification) — verify payload, not just status
│   └── N12 (Visual Verification) — verify rendering, not just deployment
├── #20 (Execution Boundary)
│   ├── N3 (Environment Parity) — know WHERE code runs
│   └── N9 (URL Discovery) — verify actual endpoint
└── #35 (Principle Instantiation)
    └── All N-principles — abstract principles instantiated for n8n domain

n8n-Specific Derivations
├── N1 (Explicit References)
│   └── N6 (Defensive Output) — explicit + defensive for sub-workflow calls
├── N3 (Environment Parity)
│   └── N4 (Webhook Lifecycle) — environment affects webhook registration
├── N13 (Two-Layer Architecture)
│   ├── N14 (Modularization) — decompose for maintainability
│   ├── N15 (Async Pattern) — handle long operations
│   ├── N16 (Fault Isolation) — test results classify faults
│   └── N17 (Credential Separation) — DRY secrets via Python endpoint
└── N8 (Expression Limits)
    └── N7 (Merge Semantics) — branch behavior is non-obvious
```
