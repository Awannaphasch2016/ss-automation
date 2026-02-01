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

## Error Diagnosis

### 404 on Webhook

1. Check workflow is ACTIVE
2. Check webhook path is correct (no typos)
3. Check you're using production URL (not test URL)
4. For path parameters, try query parameters instead

### Partial Update Fails

1. Get current workflow structure first
2. Verify node IDs exist (use `nodeId`, not `name`)
3. Check operation schema in docs
4. Fall back to full workflow update if needed

### Timeout on Workflow Execution

1. Cloudflare 524 = hard ~100 second limit
2. Implement async pattern (immediate response + polling)
3. Store results in workflow static data

## References

- Principle #20: Execution Boundary Discipline
- Principle #2: Progressive Evidence Strengthening
- n8n MCP: `tools_documentation()` for schema details
