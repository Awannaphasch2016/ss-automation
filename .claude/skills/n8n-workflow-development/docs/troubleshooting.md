# n8n Troubleshooting Guide (L3: Concrete Diagnostics)

**Layer**: L3 (Domain Knowledge - concrete troubleshooting)

**Purpose**: Error diagnosis patterns and fix mappings for n8n workflows.

---

## Error Diagnosis Protocol

### Step 1: Get the Error

```
n8n_executions(action="list", workflowId="...", status="error", limit=1)
n8n_executions(action="get", id="...", mode="error")
```

### Step 2: Key Fields to Check

| Field | What It Tells You |
|-------|-------------------|
| `error.primaryError.message` | What failed |
| `error.primaryError.nodeName` | Where it failed |
| `error.upstreamContext.sampleItems` | What data the failing node received |
| `error.executionPath` | Which nodes ran successfully before failure |

---

## Error → Fix Mapping

### Data Flow Errors

| Error Message | Root Cause | Fix |
|---------------|------------|-----|
| "JSON parameter needs to be valid JSON" | `$json` reads from wrong upstream | Use `$('NodeName').item.json` |
| "Cannot read property of undefined" | Referenced node output is empty | Check upstream node produced data |
| All output fields are null | Final node reads from notification | Fix to read from data node |
| Set node expression produces empty string | Complex `\|\|` chain in expression | Move logic to Code node (N8) |

### Environment Errors

| Error Message | Root Cause | Fix |
|---------------|------------|-----|
| "access to env vars denied" | `$env` used on n8n Cloud | Hardcode values or use Variables |
| "The workflow execution data is empty" | Node typeVersion unsupported | Downgrade typeVersion |
| "404 - webhook not registered" | Workflow inactive or wrong method | Activate workflow; check POST vs GET |

### Sub-Workflow Errors

| Error Message | Root Cause | Fix |
|---------------|------------|-----|
| Sub-workflow returns unexpected schema | Merge/IF short-circuits execution | Handle partial output defensively (N6) |
| Fewer nodes execute than expected | Merge node deadlock | Replace Merge with direct connections (N7) |
| Execute Workflow "workflow not found" | workflowId wrong format | Use `__rl` resource locator for v1.2+ (N3) |

### Deployment Errors

| Symptom | Cause | Fix |
|---------|-------|-----|
| Blank page after deploy | React imports not stripped | Add regex to remove `import` statements |
| `[object Object]` visible | JSON not stringified | Use `JSON.stringify()` for objects |
| `className` visible in HTML | JSX not converted | Replace `className=` → `class=` |
| Broken layout | Tailwind CDN not loading | Verify `<script src="cdn.tailwindcss.com">` |

---

## Diagnostic Workflows

### Webhook 404 Diagnosis

```
1. Check workflow is active
   n8n_get_workflow(id, mode="structure")
   → Look for "active": true

2. Check webhook path matches
   → Node parameters.path should match your URL path

3. Check HTTP method matches
   → Webhook configured for POST but calling with GET?

4. Check correct host
   → Using cloud URL vs localhost?

5. Re-register webhook
   → Deactivate, then activate workflow
```

### Null Data Diagnosis

```
1. Identify which node produces null
   → Check execution logs node-by-node

2. Check data chain
   → Is there a Slack/notification node between producer and consumer?

3. Verify node reference
   → Using $json (dangerous) or $('NodeName').item.json (safe)?

4. Check expression vs Code node
   → Complex fallback chain? Use Code node instead
```

### Sub-Workflow Partial Execution

```
1. Check execution count
   n8n_executions(action="get", id="...", mode="summary")
   → How many nodes executed vs expected?

2. Look for Merge nodes
   → Merge with mode="chooseBranch" blocks if only one input fires

3. Look for IF/Switch
   → Only one branch executes, skipping downstream nodes

4. Check sub-workflow standalone
   → Test sub-workflow directly, not from parent
```

---

## Two-Layer Fault Isolation

### Fault Classification Matrix

| Python Tests | n8n Workflow | E2E Test | Error Type | Debug Focus |
|--------------|--------------|----------|------------|-------------|
| FAIL | - | - | **L1-Logic** | Python code |
| PASS | FAIL | - | **L2-Orchestration** | n8n nodes, expressions |
| PASS | PASS | FAIL | **L1↔L2-Contract** | Request/response schemas |
| PASS | FAIL (env) | - | **L2-Environment** | URLs, credentials |
| PASS | Intermittent | - | **L2-Timing** | Timeouts, retries |

### Diagnostic Workflow

```
1. Run Python tests
   ├─ FAIL → Fix Python logic (don't touch n8n)
   └─ PASS → Continue

2. Test n8n workflow
   ├─ FAIL → Check error type:
   │         ├─ 404/connection → Environment (wrong URL)
   │         ├─ 500 from API → Logic (Python edge case)
   │         ├─ $json null → Orchestration (bad reference)
   │         └─ timeout → Timing (need async)
   └─ PASS → Continue

3. Run E2E test
   ├─ FAIL → Contract mismatch (check schemas)
   └─ PASS → System working
```

---

## Error Type Signatures

| Error Type | Typical Message | First Check |
|------------|-----------------|-------------|
| L1-Logic | `AssertionError`, `KeyError` in pytest | Python test output |
| L2-Orchestration | `$json.field is undefined` | n8n node expressions |
| L2-Environment | `ECONNREFUSED`, `404`, `401` | API URLs, credentials |
| L2-Timing | `ETIMEDOUT`, `504 Gateway Timeout` | Operation duration |
| L1↔L2-Contract | `422 Unprocessable Entity` | Request/response schemas |

---

## Common Gotchas

### Merge Node Behavior

| Mode | Behavior | Gotcha |
|------|----------|--------|
| `combine` / `combineAll` | Waits for both inputs | Blocks if either never fires |
| `chooseBranch` | Waits for both, outputs one | **Deadlocks if only one fires** |
| `append` | Waits for both, concatenates | Blocks if either never fires |
| `multiplex` | Cross-joins all items | Can produce very large output |

**Fix for conditional branches**: Don't use Merge. Connect both IF branches directly to next node.

### Expression Engine vs Code Node

| Feature | Expression (`={{ }}`) | Code Node |
|---------|----------------------|-----------|
| Scope | Single template evaluation | Full JavaScript runtime |
| Error handling | Swallows some errors | Throws on undefined |
| Complex logic | Unreliable | Full JavaScript semantics |
| Debugging | None | console.log, try/catch |

**Rule**: Use Code node for anything more complex than simple field access + fallback.

---

## Related Files

- [patterns.md](./patterns.md) - Code patterns (L3)
- [SKILL.md](../SKILL.md) - Methodologies (L2)
- [n8n-workflow-principles.md](../../../principles/n8n-workflow-principles.md) - Principles (L1)
