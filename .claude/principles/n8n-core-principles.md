# n8n Core Principles (N1-N8)

**Load when**: Building node expressions, handling webhooks, understanding merge behavior, expression vs code decisions.

**Keywords**: `$json`, node reference, expression, webhook, 404, merge, deadlock, Code node, typeVersion, `$env`

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N1 | Explicit Node References | `$json` reads from preceding node, not intended node |
| N2 | Partial Update Destructiveness | API updates replace parameters, not merge |
| N3 | Cloud vs Local Environment | n8n Cloud has $env restrictions and version limits |
| N4 | Webhook Lifecycle | Webhooks must be registered (workflow active) |
| N5 | End-to-End Output Verification | HTTP 200 does not mean correct data returned |
| N6 | Sub-Workflow Data Contracts | Sub-workflows may return partial/raw data |
| N7 | Merge Node Branch Semantics | Wrong merge mode causes deadlock |
| N8 | Expression vs Code Node | Complex logic fails in expressions |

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

n8n workflows can return HTTP 200 with null data. "Success" (no error) does not mean correct output.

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

## Derivation Chain

```
Core Principles
├── #1 (Defensive Programming)
│   └── N1 (Explicit References) — never trust implicit data sources
├── #2 (Progressive Evidence)
│   └── N5 (Output Verification) — verify payload, not just status
├── #20 (Execution Boundary)
│   └── N3 (Environment Parity) — know WHERE code runs
└── #35 (Principle Instantiation)
    └── All N-principles — abstract principles instantiated for n8n domain

n8n-Specific Derivations
├── N1 (Explicit References)
│   └── N6 (Defensive Output) — explicit + defensive for sub-workflow calls
├── N3 (Environment Parity)
│   └── N4 (Webhook Lifecycle) — environment affects webhook registration
└── N8 (Expression Limits)
    └── N7 (Merge Semantics) — branch behavior is non-obvious
```

---

## Related Clusters

- **Deployment**: [n8n-deployment-principles.md](n8n-deployment-principles.md) (N9-N12)
- **Architecture**: [n8n-architecture-principles.md](n8n-architecture-principles.md) (N13-N17)
- **Testing**: [n8n-testing-principles.md](n8n-testing-principles.md) (N18-N20, N25)
- **Organization**: [n8n-organization-principles.md](n8n-organization-principles.md) (N21-N24)
