# n8n Workflow Patterns (L3: Concrete Examples)

**Layer**: L3 (Domain Knowledge - concrete implementation)

**Purpose**: Copy-paste code patterns and concrete examples for n8n workflow development.

**Source**: Extracted from n8n-workflow-principles.md (N1-N16) to comply with abstraction-levels.yaml.

---

## Data Flow Patterns

### Pattern: Explicit Node References

**Problem**: `$json` reads from immediately preceding node, not intended node.

```javascript
// BAD: Reads from whatever node is directly upstream (may be Slack notification)
$json.client_name
$json.client_brief

// GOOD: Always reads from the intended data source
$('Step 1: Extract Client Brief').item.json.client_name
$('Step 1: Extract Client Brief').item.json.client_brief
```

### Pattern: Data Pipeline with Notifications

**Problem**: Slack notifications between steps break `$json` data flow.

```
Webhook → Slack:Start → Step1 → Slack:Step1Done → Step2 → Slack:Step2Done → Output

Step2.jsonBody = $('Step1').item.json    ← explicit reference, ignores Slack
Output.value   = $('Step2').item.json    ← explicit reference, ignores Slack
```

---

## Node Update Patterns

### Pattern: Read-Modify-Write

**Problem**: API updates to n8n nodes destroy existing parameters.

```javascript
// BAD: Wipes all parameters except url
updateNode({ parameters: { url: "https://new-url.com" } })
// Result: method defaults to GET, sendBody defaults to false, jsonBody gone

// GOOD: Read current state, modify, write back complete object
const node = getWorkflow().nodes.find(n => n.name === "My Node");
node.parameters.url = "https://new-url.com";  // Only change what's needed
updateNode({ parameters: node.parameters });   // Write back everything
```

### Python Implementation:

```python
# 1. Read current workflow
workflow = n8n_get_workflow(id)

# 2. Find and modify specific node
node = find_node(workflow, "Step 1")
node.parameters.url = "https://new-url.com"  # Only change what's needed

# 3. Write back complete node
n8n_update_partial_workflow(id, [{
    type: "updateNode",
    nodeName: "Step 1",
    updates: { parameters: node.parameters }  # All parameters preserved
}])
```

---

## Environment Patterns

### Pattern: Cloud vs Local Configuration

**Problem**: n8n Cloud has restrictions local doesn't.

```javascript
// BAD: Fails on n8n Cloud with "access to env vars denied"
`https://{{ $env.N8N_HOST }}/webhook/my-path`

// GOOD: Hardcode or use n8n Variables feature
`https://myinstance.app.n8n.cloud/webhook/my-path`

// BAD: typeVersion not supported on Cloud
{ type: "n8n-nodes-base.googleSheets", typeVersion: 4.7 }

// GOOD: Use version known to work on target environment
{ type: "n8n-nodes-base.googleSheets", typeVersion: 4.5 }

// BAD: Execute Workflow v1.2 with plain string workflowId
{ workflowId: "abc123" }

// GOOD: Execute Workflow v1.2 with resource locator format
{ workflowId: { __rl: true, mode: "id", value: "abc123" } }
```

### Pattern: Webhook URL Discovery

```javascript
// STEP 1: Discover correct subdomain
n8n_health_check(mode="diagnostic")
// Look for: environment.N8N_API_URL = "https://anakwannaphaschaiyong.app.n8n.cloud/api/v1"
// Extract subdomain: anakwannaphaschaiyong

// BAD: Guessed subdomain
"https://anak-w.app.n8n.cloud/webhook/deploy-landing-page"

// GOOD: Subdomain from diagnostic
"https://anakwannaphaschaiyong.app.n8n.cloud/webhook/deploy-landing-page"
```

---

## Sub-Workflow Patterns

### Pattern: Defensive Output Handling

**Problem**: Sub-workflows may return partial/raw data when branches short-circuit.

```javascript
// BAD: Assumes sub-workflow always returns designed schema
const folderUrl = $('Archive').item.json.folder_url;
const spreadsheetUrl = $('Archive').item.json.spreadsheet_url;

// GOOD: Defensive fallback chain for multiple possible output shapes
const archive = $('Archive').item.json;
const folderId = archive.folder_url ? null :
  (archive.root_id || archive.id ||
   (archive.files && archive.files[0] && archive.files[0].id) || null);
const folderUrl = archive.folder_url ||
  (folderId ? `https://drive.google.com/drive/folders/${folderId}` : '-');
```

### Pattern: Invocation Method Matching

```javascript
// STEP 1: Check sub-workflow structure
n8n_get_workflow(id, mode="structure")
// Look for trigger node type:
// - "n8n-nodes-base.executeWorkflowTrigger" → Use Execute Workflow node
// - "n8n-nodes-base.webhook" → Use HTTP Request node

// Webhook trigger → HTTP Request with correct URL
// Execute Workflow Trigger → Execute Workflow node with workflowId
```

---

## Expression vs Code Node Patterns

### When to Use Which

| Complexity | Use | Example |
|------------|-----|---------|
| Read one field | Expression | `={{ $json.name }}` |
| Read + simple fallback | Expression | `={{ $json.name \|\| 'Unknown' }}` |
| Multi-level fallback | **Code node** | Nested object access with fallbacks |
| Conditional logic | **Code node** | if/else, ternary with side effects |
| String building from multiple sources | **Code node** | URL construction from partial data |
| Data transformation | **Code node** | Map, filter, reduce operations |

### Code Node Example

```javascript
// Move complex logic to Code node
const data = $('Node').item.json;
const value = data.a || data.b || (data.c && data.c.d) || 'fallback';
return [{ json: { result: value } }];
```

---

## Error Handling Patterns

### Pattern: HTTP Request Error Routing

```javascript
{
  "name": "Step 2: Extract Brief",
  "type": "n8n-nodes-base.httpRequest",
  "onError": "continueErrorOutput",  // Route errors to separate path
  "retryOnFail": true,
  "maxTries": 3,
  "waitBetweenTries": 5000
}
```

### Pattern: Async Webhook (Long-Running Operations)

```javascript
// Immediate response node (Respond to Webhook)
{
  "responseCode": 202,
  "responseBody": {
    "job_id": "={{ $json.job_id }}",
    "status_url": "/webhook/status/={{ $json.job_id }}",
    "message": "Processing started"
  }
}

// Background processing continues after response
// Store result to database/file with job_id key

// Status webhook returns result when ready
{
  "status": "completed",
  "result": { ... }
}
```

---

## Two-Layer Architecture Patterns

### Python Layer Error Handling

```python
from fastapi import HTTPException

@app.post("/wf02/extract-brief")
def extract_brief(request: ExtractBriefRequest):
    try:
        result = extract_structured_brief(request.transcript)
        return result
    except LLMTimeoutError:
        raise HTTPException(status_code=504, detail="LLM timeout - retry later")
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception("Unexpected error in extract_brief")
        raise HTTPException(status_code=500, detail="Internal processing error")
```

### n8n Layer Calling Python

```javascript
{
  "name": "Step 2: Extract Brief",
  "type": "n8n-nodes-base.httpRequest",
  "parameters": {
    "method": "POST",
    "url": "{{ $env.API_BASE_URL }}/wf02/extract-brief",
    "sendBody": true,
    "specifyBody": "json",
    "jsonBody": "={{ JSON.stringify({ transcript: $('Step 1: Transcribe').item.json.transcript, client_name: $json.client_name }) }}"
  }
}
```

---

## Deployment Patterns

### Pattern: Landing Page Package Format

WF-06b's expected input schema:

```javascript
{
  "client_name": "...",
  "job_id": "...",
  "landing_page_package": {
    // Option 1: content.raw (React/Tailwind code)
    "content": {
      "raw": "const Component = () => { return (...) }"
    },
    // Option 2: html (pre-rendered HTML)
    "html": "<html>...</html>",
    // Option 3: html_css.html (legacy format)
    "html_css": {
      "html": "<html>...</html>"
    }
  }
}
```

### HTTP Request Configuration:

```javascript
// In "Deploy to Vercel" HTTP Request node:
jsonBody: `={{ JSON.stringify({
  client_name: $json.client_name,
  job_id: $json.job_id,
  landing_page_package: {
    content: $json.content  // Wrap content in landing_page_package
  }
}) }}`
```

---

## Verification Patterns

### Layer 2+ Verification (Actual Data)

```bash
# BAD: Only checks for error
curl -s url | jq '.status'  # "success" but all fields null

# GOOD: Verify actual data exists
curl -s url | jq '.deliverables | keys'  # Should list expected keys
curl -s url | jq '.client_name'          # Should not be null
```

### Visual Verification (Layer 4)

```bash
# Method 1: WebFetch with rendering check
WebFetch(url, prompt="Check if this page renders correctly. List section headers visible.")

# Method 2: Playwright screenshot (if webapp-testing skill available)
browser_snapshot(url)
```

---

## Related Files

- [SKILL.md](../SKILL.md) - Methodologies and checklists (L2)
- [n8n-workflow-principles.md](../../../principles/n8n-workflow-principles.md) - Principle statements (L1)
- [two-layer-n8n-architecture](../../two-layer-n8n-architecture/) - Code-first architecture skill
