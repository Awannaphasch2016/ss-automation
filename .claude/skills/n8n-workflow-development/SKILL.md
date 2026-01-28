---
name: n8n-workflow-development
description: Build, debug, and maintain n8n workflows using the n8n MCP tools. Covers workflow creation, webhook management, chained sub-workflows, error diagnosis, and cloud deployment.
---

# n8n Workflow Development

**Focus**: Building and debugging n8n automation workflows via MCP tools

**Source**: Patterns from WF-01 through WF-09 development (ss-automation project, 2026-01-27 through 2026-01-28)

---

## When to Use This Skill

Use n8n-workflow-development when:
- Creating new n8n workflows
- Debugging workflow execution errors
- Chaining multiple workflows via webhooks
- Deploying workflows to n8n Cloud
- Modifying existing workflow node configurations

**DO NOT use for:**
- Simple one-off API calls (use httpRequest directly)
- Non-n8n automation (use appropriate tool)

---

## Core Tools (n8n MCP)

| Tool | Purpose | When to Use |
|------|---------|-------------|
| `n8n_list_workflows` | List all workflows | Orientation, finding workflow IDs |
| `n8n_get_workflow` | Read workflow details | Before modifying, understanding structure |
| `n8n_create_workflow` | Create new workflow | New automation |
| `n8n_update_partial_workflow` | Modify specific nodes | Bug fixes, parameter changes |
| `n8n_update_full_workflow` | Replace entire workflow | Major restructuring |
| `n8n_executions` | Get execution logs | Debugging errors |
| `n8n_test_workflow` | Trigger workflow | Testing webhooks |
| `n8n_validate_workflow` | Validate structure | Pre-deployment check |
| `search_nodes` | Find node types | Discovering available nodes |
| `get_node` | Node documentation | Understanding node parameters |

---

## Workflow Creation Checklist

### Before Creating
- [ ] Define the trigger type (webhook, schedule, manual)
- [ ] Map the data flow: source → transformations → output
- [ ] Identify sub-workflows that will be called
- [ ] Decide on notification points (Slack, email)

### Node Configuration
- [ ] Every HTTP Request node has explicit `method` (don't rely on defaults)
- [ ] Every node that sends a body has `sendBody: true`, `contentType`, `specifyBody`, and `jsonBody`
- [ ] All webhook URLs use the correct host (cloud vs local)
- [ ] No `$env` references (blocked on n8n Cloud)

### Data Flow
- [ ] Every node that consumes data from a non-adjacent node uses `$('NodeName').item.json`
- [ ] Side-effect nodes (Slack, logging) don't break the data chain
- [ ] Final output node references the data-assembling node, not a notification node

### Testing
- [ ] Workflow is activated before testing webhooks
- [ ] Test with actual payload, verify response contains data (not just HTTP 200)
- [ ] Check execution logs for any node-level errors
- [ ] Verify at Layer 2+ (actual data, not just status codes)

---

## Debugging Workflow: Error Diagnosis Protocol

When a workflow fails, follow this sequence:

### Step 1: Get the Error
```
n8n_executions(action="list", workflowId="...", status="error", limit=1)
n8n_executions(action="get", id="...", mode="error")
```

### Step 2: Read the Error Context
Key fields from error response:
- `errorInfo.primaryError.message` — What went wrong
- `errorInfo.primaryError.nodeName` — Which node failed
- `errorInfo.upstreamContext.sampleItems` — What data the failing node received
- `errorInfo.executionPath` — Which nodes succeeded before failure

### Step 3: Common Error → Fix Mapping

| Error Message | Root Cause | Fix |
|---------------|------------|-----|
| "access to env vars denied" | `$env` used on n8n Cloud | Hardcode values or use Variables |
| "404 - webhook not registered" | Workflow inactive or wrong method | Activate workflow; check POST vs GET |
| "JSON parameter needs to be valid JSON" | `$json` reads from wrong upstream node | Use `$('NodeName').item.json` |
| "Cannot read property of undefined" | Referenced node output is empty | Check upstream node produced data |
| All output fields are null | Final node reads from notification node | Fix to read from data node |
| "The workflow execution data is empty" | Node typeVersion unsupported on target env | Downgrade typeVersion (e.g., googleSheets v4.7→v4.5) |
| Sub-workflow returns unexpected schema | Merge/IF node short-circuits execution | Handle partial output defensively in caller (N6) |
| Fewer nodes execute than expected | Merge node deadlock (one branch unfired) | Replace Merge with direct connections from both branches (N7) |
| Set node expression produces empty string | Complex `\|\|` chain in `={{ }}` template | Move logic to Code node (N8) |
| Execute Workflow "workflow not found" | workflowId wrong format for typeVersion | Use `__rl` resource locator format for v1.2+ (N3) |

### Step 4: Fix and Verify
1. Read current workflow: `n8n_get_workflow(id, mode="full")`
2. Identify the broken node parameters
3. Apply fix with **complete parameters** (Principle N2)
4. Re-test and verify at Layer 2+ (actual response data)

---

## Chained Workflow Pattern

When orchestrating multiple sub-workflows:

```
Main Workflow (WF-07):
  Webhook → Slack → Step1(WF-02) → Slack → Step2(WF-03) → Slack → Step3(WF-04) → Output
```

### Rules for Chained Workflows

1. **Each sub-workflow must be active** with its webhook registered
2. **Use explicit node references** for data between steps (never `$json` after a Slack node)
3. **Pass data via JSON.stringify** for complex objects:
   ```javascript
   // Passing data to sub-workflow
   jsonBody: `={{ JSON.stringify({
     client_name: $('Step 1').item.json.client_name,
     client_brief: $('Step 1').item.json.client_brief
   }) }}`
   ```
4. **Accumulate data from prior steps** — later steps may need data from step 1 + step 2:
   ```javascript
   // Step 3 needs data from both Step 1 and Step 2
   jsonBody: `={{ JSON.stringify({
     client_name: $('Step 1').item.json.client_name,
     client_brief: $('Step 1').item.json.client_brief,
     copy_package: $('Step 2').item.json.copy_package
   }) }}`
   ```

---

## n8n Expression Reference

### Safe Data Access Patterns

```javascript
// Read from specific named node (PREFERRED)
$('Node Name').item.json.field
$('Node Name').first().json.field

// Read from webhook trigger
$('My Webhook').first().json.body

// Read from immediate previous node (ONLY if no intermediaries)
$json.field

// Stringify for HTTP body
={{ JSON.stringify($('Node Name').item.json) }}

// Build JSON object
={{ JSON.stringify({
  key1: $('Node A').item.json.value1,
  key2: $('Node B').item.json.value2
}) }}
```

### Dangerous Patterns (Avoid)

```javascript
// DANGEROUS: $json after a notification/logging node
$json.client_name  // Reads {"data":"ok"} from Slack, not your data

// DANGEROUS: Template literals with $json in chained pipelines
"{{ $json.field }}"  // Same problem — reads from wrong upstream

// DANGEROUS: $env on n8n Cloud
$env.MY_VAR  // Blocked, throws "access to env vars denied"
```

---

## Load Principles

When working on n8n workflows, always load:
- [n8n-workflow-principles.md](../../principles/n8n-workflow-principles.md) — N1-N8
- [integration-principles.md](../../principles/integration-principles.md) — #4, #7, #8 (API integration)
