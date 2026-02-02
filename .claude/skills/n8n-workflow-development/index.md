# n8n Workflow Development Skill

Build, debug, and maintain n8n workflows using the n8n MCP tools. Covers workflow creation, webhook management, chained sub-workflows, error diagnosis, and cloud deployment.

## Trigger Keywords

- n8n workflow
- webhook creation
- workflow automation
- n8n update
- workflow orchestration

## Pre-Flight Checklist (Before Any Update)

- [ ] Read current workflow state: `n8n_get_workflow(id, mode="structure")`
- [ ] Check MCP docs for operation schema: `tools_documentation(topic="n8n_update_partial_workflow")`
- [ ] Verify parameter names match schema exactly
- [ ] Verify parameter types (string vs number vs object)
- [ ] Check for required wrapper objects (`updates: {}`, etc.)

## During Update Checklist

- [ ] Use ONE operation at a time for complex changes
- [ ] Verify after each operation before proceeding to next
- [ ] If partial update fails, fall back to full workflow update
- [ ] Check workflow validation after modifications

## Webhook Patterns

### Prefer Query Parameters Over Path Parameters

```
# More reliable (works consistently in n8n Cloud)
/job-status?jobId=123

# Less reliable (may have registration issues)
/job-status/:jobId
```

### Webhook Verification

- [ ] Test webhook in PRODUCTION context, not just theory
- [ ] Check for 404 (webhook not registered) vs success
- [ ] Verify `responseMode` matches your response strategy
- [ ] For async patterns, use `responseMode: "responseNode"`

## Anti-Patterns (AVOID)

### Connection Operations

```yaml
# WRONG - incorrect parameter names
sourceNode: "Node A"
targetNode: "Node B"

# CORRECT
source: "Node A"
target: "Node B"
```

### Index Types

```yaml
# WRONG - numeric index
sourceOutput: 0
targetInput: 0

# CORRECT - string index
sourceOutput: "0"
targetInput: "0"
```

### Node Update Structure

```yaml
# WRONG - parameters at top level
{
  "type": "updateNode",
  "nodeId": "abc123",
  "parameters": { ... }
}

# CORRECT - wrapped in "updates"
{
  "type": "updateNode",
  "nodeId": "abc123",
  "updates": {
    "parameters": { ... }
  }
}
```

### Multi-Operation Updates

```yaml
# RISKY - all fail if one fails
operations: [op1, op2, op3, op4, op5]

# SAFER - verify between operations
operation 1 → verify → operation 2 → verify → ...
```

## Async Webhook Pattern (For Long-Running Workflows)

When a workflow takes >100 seconds (Cloudflare 524 timeout):

### 1. Configure Webhook for Immediate Response

```yaml
parameters:
  httpMethod: "POST"
  path: "your-endpoint"
  responseMode: "responseNode"  # Key setting
```

### 2. Add Immediate Response Node

```javascript
// Respond Immediately node
{
  job_id: $execution.id,
  status: 'processing',
  poll_url: 'https://your-instance.app.n8n.cloud/webhook/job-status?jobId=' + $execution.id
}
```

### 3. Store Result for Polling

```javascript
// Store Job Result node (at end of workflow)
const staticData = $getWorkflowStaticData('global');
staticData[$execution.id] = {
  status: 'completed',
  completed_at: new Date().toISOString(),
  result: $input.first().json
};
```

### 4. Create Status Polling Endpoint

```yaml
# Status Webhook node
parameters:
  httpMethod: "GET"
  path: "job-status"  # Use query param, not path param
  responseMode: "responseNode"

# Check Job Status node
const staticData = $getWorkflowStaticData('global');
const jobId = $input.first().json.query.jobId;
const job = staticData[jobId];

if (!job) {
  return [{ json: { status: 'processing' } }];
}
return [{ json: { status: 'completed', ...job } }];
```

### 5. Calling Workflow Uses Polling

```javascript
// Start job
const response = await this.helpers.httpRequest({
  method: 'POST',
  url: 'https://instance.app.n8n.cloud/webhook/your-endpoint',
  body: { ... }
});

const jobId = response.job_id;

// Poll for completion
for (let i = 0; i < 20; i++) {
  await new Promise(r => setTimeout(r, 15000)); // 15 sec
  const status = await this.helpers.httpRequest({
    method: 'GET',
    url: `https://instance.app.n8n.cloud/webhook/job-status?jobId=${jobId}`
  });
  if (status.status === 'completed') return [{ json: status.result }];
}
throw new Error('Timeout');
```

## Post-Trigger Verification Protocol

**Problem**: MCP tool timeout ≠ workflow failure. When triggering workflows via MCP, the tool may timeout (120s default) while the workflow continues running. Without the execution ID from the response, Claude cannot track the result and may examine the wrong execution.

**Anti-Pattern: Temporal Correlation Error**
```
1. Claude triggers webhook at 17:01 UTC
2. MCP times out after 120s (no execution ID returned)
3. Claude runs n8n_executions() and sees execution 1464 at top
4. Claude examines 1464 (started 12:41 UTC - 4+ hours earlier!)
5. Claude concludes "webhook not working" ← WRONG
6. Actually, a new execution WAS created at 17:01 and completed successfully
```

### Post-Trigger Verification Checklist

After triggering any n8n workflow, ALWAYS run this verification:

```yaml
- [ ] Record your trigger timestamp: {trigger_time} (e.g., "17:01 UTC")
- [ ] List recent executions: n8n_executions(workflow_id, limit=10)
- [ ] Find execution with startedAt closest to {trigger_time}
- [ ] Verify time delta: |execution.startedAt - trigger_time| < 2 minutes
- [ ] If no matching execution → webhook actually failed
- [ ] If matching execution exists → check its status:
      - "running" → workflow still executing (wait or poll)
      - "success" → workflow completed successfully
      - "error" → examine error details for real failure
```

### MCP Timeout vs Workflow Timeout

| Scenario | MCP Tool Result | Workflow State | What to Do |
|----------|-----------------|----------------|------------|
| MCP timeout, workflow running | Timeout error | In progress | Wait, then check executions |
| MCP timeout, workflow done | Timeout error | Completed | Check executions for result |
| Cloudflare 524 | HTTP 524 error | May have started | Check executions |
| Webhook 404 | HTTP 404 error | Never started | Fix webhook registration |
| Clean success | Execution ID | Completed | Use returned ID |

### Correlating Executions to Triggers

When you trigger a workflow but don't receive the execution ID:

```javascript
// 1. Record when you triggered
const triggerTime = new Date(); // e.g., 2026-02-03T17:01:00Z

// 2. List executions after MCP timeout
// n8n_executions(workflow_id, limit=10)

// 3. Find execution where:
// - startedAt is within 2 minutes of triggerTime
// - mode is "webhook" (not "manual" or "trigger")
// - If multiple, pick the closest to triggerTime

// 4. THAT is your execution, not necessarily the "most recent" one
```

### Long-Running Workflow Verification

For workflows that take >2 minutes (like WF-07 pipeline):

```yaml
1. Trigger workflow (record timestamp)
2. If MCP times out → DON'T PANIC
3. Wait estimated workflow duration (e.g., 5 minutes for WF-07)
4. Run n8n_executions(workflow_id, limit=5)
5. Find execution matching your trigger timestamp
6. Check its status:
   - "success" → examine output
   - "error" → examine which node failed
   - "running" → still executing, wait more
```

### Key Insight

**MCP tool timeout is NOT evidence of workflow failure.** The workflow may be:
- Still running successfully in the background
- Already completed successfully
- Actually failed (but need to find the right execution to confirm)

Always verify by **temporal correlation**: find the execution that matches YOUR trigger time, not just the "most recent" execution.

---

## Error Diagnosis

### 404 on Webhook

1. Check workflow is ACTIVE
2. Check webhook path is correct (no typos)
3. Check you're using production URL (not test URL)
4. For path parameters, try query parameters instead

### Webhook Not Creating New Executions

**Symptom**: Webhook returns response but no execution appears in execution list.

**Causes**:
1. **Webhook not re-registered after workflow update** - Most common cause
2. **Workflow validation errors** - Check `n8n_validate_workflow(id)`
3. **n8n cloud rate limiting** - Too many requests in short period
4. **Stale webhook registration** - Node parameters changed but webhook path not refreshed

**Fix**:
1. **Validate workflow first**: `n8n_validate_workflow(id)` - must show `valid: true` with 0 errors
2. **Deactivate then reactivate** the workflow in n8n UI (or via API)
3. Wait 10-30 seconds for webhook re-registration
4. Try triggering again

**Why this happens**: n8n caches webhook routes. When node parameters change (especially URL, timeout, or method), the webhook registration may become stale. The deactivate/reactivate cycle forces n8n to re-register all webhooks with current configuration.

**Prevention**: After any partial update that modifies webhook-related nodes:
```bash
# After updating workflow
1. Validate: n8n_validate_workflow(id) → check for errors
2. If valid: Deactivate → wait 5s → Reactivate
3. Then test webhook
```

### Partial Update Clears Required Fields

**Symptom**: After `updateNode`, validation shows "Required property 'X' cannot be empty"

**Cause**: Partial update with `updates.parameters.options.timeout` may clear other parameters if not structured correctly.

**Fix**: Include ALL parameters you want to preserve, not just the one you're changing:
```yaml
# WRONG - may clear url
{
  "type": "updateNode",
  "nodeName": "Poll Job Status",
  "updates": {
    "parameters": {
      "options": { "timeout": 180000 }
    }
  }
}

# CORRECT - preserve all parameters
{
  "type": "updateNode",
  "nodeName": "Poll Job Status",
  "updates": {
    "parameters": {
      "method": "GET",
      "url": "=https://...",
      "options": { "timeout": 180000 }
    }
  }
}
```

### Partial Update Fails

1. Get current workflow structure first
2. Verify node IDs exist (use `nodeId`, not `name`)
3. Check operation schema in docs
4. Fall back to full workflow update if needed

### Timeout on Workflow Execution

1. Cloudflare 524 = hard ~100 second limit
2. Implement async pattern (immediate response + polling)
3. Store results in workflow static data

### WorkflowHasIssuesError

**Symptom**: Execution fails immediately with "The workflow has issues and cannot be executed"

**Fix**:
1. Run `n8n_validate_workflow(id)` to see specific errors
2. Common causes:
   - Required field is empty (URL, document ID, etc.)
   - Cycle detection (intentional polling loops trigger this)
   - Invalid expression syntax
3. Fix the validation errors, then retry

## References

- Principle #20: Execution Boundary Discipline
- Principle #2: Progressive Evidence Strengthening
- Principle #25: Universal Property Verification (temporal correlation is a universal claim)
- n8n MCP: `tools_documentation()` for schema details

### Skill Changelog

- **2026-02-03**: Added "Post-Trigger Verification Protocol" section to prevent temporal correlation errors
- **2026-02-03**: Added "Webhook Not Creating New Executions" diagnosis (webhook re-registration)
- **2026-02-03**: Added "Partial Update Clears Required Fields" pattern
- **2026-02-03**: Added "WorkflowHasIssuesError" troubleshooting
