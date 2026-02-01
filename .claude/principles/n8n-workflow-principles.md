# n8n Workflow Principles Cluster

**Load when**: Building, debugging, or modifying n8n workflows. Keywords: n8n, workflow, webhook, node, automation, pipeline.

**Principles**: #N1-N8 (n8n-specific)

**Related skills**: [n8n-workflow-development](../skills/n8n-workflow-development/)

**Source**: Derived from WF-05/06/07/09 debugging sessions (2026-01-27 through 2026-01-28). Ten bugs across two sessions.

---

## Principle N1: Explicit Node References (Never Trust $json)

**The problem**: In n8n, `$json` reads from the **immediately preceding node in the connection chain**, not from the node you logically intend. When side-effect nodes (Slack notifications, logging HTTP requests, Set nodes) are interleaved between data-producing nodes, `$json` silently reads the wrong data.

**The rule**: Always use explicit node references when there are ANY intermediate nodes between data producer and consumer.

```javascript
// BAD: Reads from whatever node is directly upstream (may be a Slack notification)
$json.client_name
$json.client_brief

// GOOD: Always reads from the intended data source
$('Step 1: Extract Client Brief').item.json.client_name
$('Step 1: Extract Client Brief').item.json.client_brief
```

**When `$json` is safe**:
- Node A connects directly to Node B with no intermediate nodes
- You are certain no notification/logging nodes will ever be added between them

**When `$json` is dangerous**:
- Any pipeline with interleaved side-effect nodes (notifications, logging, metrics)
- Multi-step orchestration workflows
- Any workflow where nodes may be added between producer and consumer later

**Anti-pattern: The Interleaving Trap**
```
What you think:  Step1 → Step2 → Step3
What n8n runs:   Step1 → Slack → Step2 → Slack → Step3
                                  ↑ $json reads {"data":"ok"} from Slack, not Step1
```

**Checklist**:
- [ ] Every expression in a data-consuming node uses `$('NodeName').item.json` or `$('NodeName').first().json`
- [ ] No `$json.field` references exist when upstream has side-effect nodes
- [ ] Final output node references `$('DataNode')` not `$json` (which reads from last Slack notification)

---

## Principle N2: Partial Update Destructiveness (Read-Modify-Write)

**The problem**: n8n's API `updateNode.parameters` performs a **full replacement** of the parameters object, not a merge. If you update only one field (e.g., `url`), all other fields (`method`, `sendBody`, `jsonBody`, `contentType`, etc.) are deleted and revert to defaults.

**The rule**: When updating node parameters via API, always use the read-modify-write pattern.

```javascript
// BAD: Wipes all parameters except url
updateNode({ parameters: { url: "https://new-url.com" } })
// Result: method defaults to GET, sendBody defaults to false, jsonBody gone

// GOOD: Read current state, modify, write back complete object
const node = getWorkflow().nodes.find(n => n.name === "My Node");
node.parameters.url = "https://new-url.com";  // Only change what's needed
updateNode({ parameters: node.parameters });   // Write back everything
```

**Applies to**:
- `n8n_update_partial_workflow` with `updateNode` operations
- Any programmatic workflow modification via API
- Migration scripts that update node configurations

**Checklist**:
- [ ] Before updating node parameters, read the full current parameters first
- [ ] Include ALL existing fields in the update, not just changed ones
- [ ] After update, verify the node still has all expected parameters (method, headers, body, auth)

---

## Principle N3: Cloud vs Local Environment Parity

**The problem**: n8n Cloud has restrictions that local/self-hosted n8n does not. Workflows built locally may fail silently on cloud deployment. This includes both runtime restrictions AND node version incompatibilities.

**Known restrictions**:
- `$env` variable access blocked (`N8N_BLOCK_ENV_ACCESS_IN_NODE` = true)
- Filesystem access restricted
- Custom node installation limited
- Execution timeout limits differ
- **Node typeVersion availability differs** — Cloud may not support the latest typeVersion (e.g., Google Sheets v4.7 is not available on Cloud, only v4.5)
- **Node parameter formats change between typeVersions** — e.g., Execute Workflow v1.2 requires `__rl` resource locator format for `workflowId`, while v1.0 accepts plain strings

**The rule**: Never use `$env` in workflows destined for n8n Cloud. Always verify node typeVersions are available in the target environment. When using `n8n_create_workflow` or deploying templates, check that typeVersions match what the target instance supports.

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

**Checklist**:
- [ ] No `$env` references in any workflow expression
- [ ] Node typeVersions verified against target environment
- [ ] Execute Workflow nodes use correct parameter format for their typeVersion
- [ ] Test workflows in the target environment (cloud vs local), not just locally
- [ ] Document which environment each workflow is designed for

---

## Principle N4: Webhook Lifecycle Management

**The problem**: n8n webhooks are stateful — they must be registered (workflow activated) before they can receive requests. Modifying a webhook workflow may require re-registration.

**The rule**: After any webhook workflow change, verify the webhook is registered.

**Webhook lifecycle**:
1. **Create**: Webhook path defined in trigger node
2. **Register**: Workflow activated → webhook endpoint becomes live
3. **Deregister**: Workflow deactivated → webhook returns 404
4. **Re-register**: After modification, deactivate then activate

**Common failures**:
- 404 "webhook not registered" → workflow is inactive
- 404 after modification → deactivate/reactivate to re-register
- Wrong HTTP method → webhook configured for POST but called with GET

**Checklist**:
- [ ] Workflow is active before testing webhooks
- [ ] After modifying webhook path, deactivate/reactivate the workflow
- [ ] Verify HTTP method matches (webhook node config vs curl command)
- [ ] Use the correct host (cloud URL vs localhost)

---

## Principle N5: End-to-End Output Verification

**The problem**: n8n workflows can return HTTP 200 with completely null/empty data. The workflow "succeeds" (no error) but produces no useful output. This happens when the final response node reads from the wrong upstream node.

**The rule**: Always verify the **actual response payload**, not just the HTTP status code. This is Progressive Evidence (Principle #2) applied to n8n.

**Evidence layers for n8n workflows**:
- **Layer 1 (Weakest)**: HTTP 200 returned, no error status
- **Layer 2**: Response body contains expected fields (non-null)
- **Layer 3**: Response data is correct (matches input transformation)
- **Layer 4 (Strongest)**: Side effects occurred (Slack messages sent, data written)

```bash
# BAD: Only checks for error
curl -s url | jq '.status'  # "success" but all fields null

# GOOD: Verify actual data exists
curl -s url | jq '.deliverables | keys'  # Should list expected keys
curl -s url | jq '.client_name'          # Should not be null
```

**Checklist**:
- [ ] Final output node references the correct data-producing node (not a Slack/logging node)
- [ ] Test response includes actual data, not just status fields
- [ ] Verify at Layer 2+ (payload contents), not just Layer 1 (HTTP status)

---

## Design Patterns for n8n

### Pattern: Data Pipeline with Notifications

**Problem**: You want Slack notifications between steps, but this breaks `$json` data flow.

**Solution**: Always use explicit node references in all data-consuming nodes.

```
Webhook → Slack:Start → Step1 → Slack:Step1Done → Step2 → Slack:Step2Done → Output

Step2.jsonBody = $('Step1').item.json    ← explicit reference, ignores Slack
Output.value   = $('Step2').item.json    ← explicit reference, ignores Slack
```

### Pattern: Read-Before-Update

**Problem**: API updates to n8n nodes destroy existing parameters.

**Solution**: Always read current node state before modifying.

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

### Pattern: Execution Error Diagnosis

**Problem**: Workflow returns `{"message":"Error in workflow"}` with no detail.

**Solution**: Use execution API to get detailed error context.

```python
# 1. List recent error executions
executions = n8n_executions(action="list", workflowId=id, status="error", limit=1)

# 2. Get error details with upstream context
error = n8n_executions(action="get", id=exec_id, mode="error")

# 3. Key fields to check:
#    - error.primaryError.message → What failed
#    - error.primaryError.nodeName → Where it failed
#    - error.upstreamContext.sampleItems → What data the failing node received
#    - error.executionPath → Which nodes ran successfully before failure
```

---

## Principle N6: Sub-Workflow Data Contracts (Defensive Output Handling)

**The problem**: When workflow A calls sub-workflow B via Execute Workflow node, A receives whatever the **last-executed node** in B outputs — not necessarily the final node in B's design. If B has branching logic (Merge, IF, Switch) that short-circuits, B may return raw intermediate data instead of the expected output schema.

**Source**: WF-09 has 20 nodes but only 6 execute because a Merge node with `mode: "chooseBranch"` deadlocks when only one branch fires. WF-07 receives `{files: [...], root_id: "..."}` instead of `{folder_url: "...", spreadsheet_url: "..."}`.

**The rule**: Never assume a sub-workflow returns its designed output schema. Always handle partial/raw responses defensively in the calling workflow.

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

**Root causes of partial sub-workflow execution**:
- **Merge node deadlock**: `chooseBranch` mode blocks when only one input fires
- **IF/Switch short-circuit**: Only one branch executes, skipping downstream nodes
- **Error in early node**: Sub-workflow error handler returns early
- **executeWorkflowTrigger toggle**: Sub-workflow shows toggle error when opened outside parent context (expected behavior, not a bug)

**Checklist**:
- [ ] Calling workflow handles both full AND partial sub-workflow output
- [ ] Fallback values or URL construction from raw IDs when designed URLs missing
- [ ] Execution count check: verify expected number of nodes ran (`n8n_executions mode=summary`)
- [ ] Merge nodes in sub-workflows use appropriate mode (`combine` vs `chooseBranch` vs `append`)
- [ ] Sub-workflow tested both standalone AND from parent Execute Workflow node

---

## Principle N7: Merge Node Branch Semantics

**The problem**: n8n Merge nodes have multiple modes with very different behavior. Choosing the wrong mode causes silent data loss or execution deadlock.

**Source**: WF-09's "Merge Root" node with `mode: "chooseBranch"` caused only 6/20 nodes to execute because `chooseBranch` waits for ALL inputs before selecting one — if only one branch fires, the merge blocks indefinitely (within the sub-workflow execution context).

**Merge modes and their gotchas**:

| Mode | Behavior | Gotcha |
|------|----------|--------|
| `combine` / `combineAll` | Waits for both inputs, merges all items | Blocks if either input never fires |
| `chooseBranch` | Waits for both inputs, outputs only one | **Deadlocks if only one branch fires** |
| `append` | Waits for both inputs, concatenates items | Blocks if either input never fires |
| `multiplex` | Cross-joins all items | Can produce very large output |

**The rule**: For conditional branches where only ONE path fires (e.g., "folder exists OR create new folder"), do NOT use Merge. Use the IF node's built-in branching, or connect both branches directly to the next node.

```
// BAD: Merge waits for both branches, but only one fires
IF (exists?) →  YES → Use existing → Merge → Continue
              → NO  → Create new   → ↗

// GOOD: Both branches connect directly to next step
IF (exists?) →  YES → Use existing → Continue
              → NO  → Create new   → Continue
```

**Checklist**:
- [ ] Merge nodes only used when BOTH inputs are guaranteed to fire
- [ ] For conditional paths (IF/Switch), connect branches directly to next node instead of merging
- [ ] Test sub-workflows with all branch combinations (both paths, each path alone)
- [ ] Check execution count: if fewer nodes run than expected, suspect a blocking Merge

---

## Principle N8: Expression Engine vs Code Node Semantics

**The problem**: n8n has two execution contexts for JavaScript: **expression engine** (`={{ }}` in Set/other nodes) and **Code node** (full JavaScript). They behave differently for complex logic.

**Source**: A `||` fallback chain in a Set node expression produced empty strings, while the equivalent logic in a Code node worked correctly. The expression engine evaluates templates differently than full JavaScript, particularly around short-circuit evaluation with string concatenation and object property access.

**Key differences**:

| Feature | Expression (`={{ }}`) | Code Node |
|---------|----------------------|-----------|
| Scope | Single template evaluation | Full JavaScript runtime |
| Error handling | Swallows some errors silently | Throws on undefined access |
| Complex logic | Unreliable with nested `||`, `&&`, ternary | Full JavaScript semantics |
| Debugging | No console.log, no breakpoints | Can use `console.log`, try/catch |
| Return value | Template string result | Explicit `return` items array |

**The rule**: Use Code nodes for ANY logic more complex than simple field access. Reserve `={{ }}` expressions for simple property reads and string interpolation.

```javascript
// SAFE in expression: Simple field read
={{ $('Node').item.json.field }}
={{ $('Node').item.json.field || 'default' }}

// UNSAFE in expression: Complex fallback chains
={{ $('Node').item.json.a || $('Node').item.json.b || $('Node').item.json.c.d || '' }}
// ↑ May produce unexpected results with undefined intermediate values

// GOOD: Move complex logic to Code node
const data = $('Node').item.json;
const value = data.a || data.b || (data.c && data.c.d) || 'fallback';
return [{ json: { result: value } }];
```

**When to use which**:

| Complexity | Use | Example |
|------------|-----|---------|
| Read one field | Expression | `={{ $json.name }}` |
| Read + simple fallback | Expression | `={{ $json.name \|\| 'Unknown' }}` |
| Multi-level fallback | **Code node** | Nested object access with fallbacks |
| Conditional logic | **Code node** | if/else, ternary with side effects |
| String building from multiple sources | **Code node** | URL construction from partial data |
| Data transformation | **Code node** | Map, filter, reduce operations |

**Checklist**:
- [ ] No complex `||` chains or ternary expressions in `={{ }}` templates
- [ ] URL construction with fallback IDs done in Code nodes, not Set node expressions
- [ ] Code nodes used for any logic that requires debugging or error handling
- [ ] When a Set node expression produces unexpected results, rewrite as Code node before debugging further

---

## Principle N9: n8n Cloud Webhook URL Discovery

**The problem**: n8n Cloud instances have subdomains that may not be obvious from workspace names or user accounts. Using the wrong subdomain in HTTP Request nodes causes 404 errors, even when the webhook path is correct.

**Source**: WF-06 deployment failing repeatedly with 404 because webhook URL used `anak-w.app.n8n.cloud` instead of `anakwannaphaschaiyong.app.n8n.cloud`.

**The rule**: ALWAYS discover the correct n8n Cloud subdomain via `n8n_health_check(mode="diagnostic")` before hardcoding webhook URLs. Never guess subdomain from user email or workspace name.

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

**Checklist**:
- [ ] Run `n8n_health_check(mode="diagnostic")` before creating/updating webhook URLs
- [ ] Extract subdomain from `N8N_API_URL` field (before `.app.n8n.cloud`)
- [ ] Verify URL works with simple curl test before integrating into workflow
- [ ] When workflow fails with 404 on webhook, FIRST check subdomain before debugging webhook path

---

## Principle N10: Sub-Workflow Invocation Methods

**The problem**: n8n has TWO ways to call sub-workflows, and they have different requirements:

1. **Execute Workflow node** — Calls workflows that have `Execute Workflow Trigger` node
2. **HTTP Request node** — Calls workflows via their webhook endpoint

Using the wrong method causes "workflow not found" or 404 errors.

**Source**: WF-06 attempted to use Execute Workflow node to call WF-06b, but WF-06b only had a Webhook trigger, not an Execute Workflow Trigger. The Execute Workflow node failed with "No information about the workflow to execute found."

**The rule**: Match invocation method to trigger type. Check sub-workflow's trigger BEFORE choosing how to call it.

| Sub-Workflow Trigger | Invocation Method | When to Use |
|---------------------|-------------------|-------------|
| Execute Workflow Trigger | `Execute Workflow` node | Internal sub-workflows, tight coupling, data passed directly |
| Webhook Trigger | `HTTP Request` node | External webhooks, loose coupling, HTTP-based integration |
| Both (hybrid) | Either | Most flexible, supports both patterns |

```javascript
// STEP 1: Check sub-workflow structure
n8n_get_workflow(id, mode="structure")
// Look for trigger node type:
// - "n8n-nodes-base.executeWorkflowTrigger" → Use Execute Workflow node
// - "n8n-nodes-base.webhook" → Use HTTP Request node

// BAD: Execute Workflow node calling webhook-triggered workflow
// Error: "No information about the workflow to execute found"

// GOOD: Match invocation to trigger
// Webhook trigger → HTTP Request with correct URL
// Execute Workflow Trigger → Execute Workflow node with workflowId
```

**If you need to change invocation method**:
1. Add the missing trigger to sub-workflow (Execute Workflow Trigger connects to same first processing node as Webhook)
2. OR switch invocation method in parent workflow

**Checklist**:
- [ ] Before calling sub-workflow, check its trigger type via `n8n_get_workflow`
- [ ] Execute Workflow node ONLY for sub-workflows with Execute Workflow Trigger
- [ ] HTTP Request node for sub-workflows with Webhook trigger
- [ ] Sub-workflows needing both: add both trigger types, both connect to first processing node

---

## Principle N11: React/Tailwind Landing Page Deployment Format

**The problem**: WF-06b's deployment expects a specific input format with `landing_page_package` containing the generated content. When WF-06's "Assemble Landing Page Package" node outputs a different structure, WF-06b's "Prepare Data" node can't find the HTML/React code.

**Source**: WF-06b expects `data.landing_page_package.content.raw` or `data.landing_page_package.html`, but WF-06's output node put content at `$json.content.raw` (missing the `landing_page_package` wrapper).

**The rule**: When chaining landing page generation (WF-06) to deployment (WF-06b), ensure the HTTP Request body matches WF-06b's expected schema.

**WF-06b's Expected Input Schema**:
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

**Correct HTTP Request Configuration in WF-06**:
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

**What WF-06b's "Prepare Data" does**:
1. Extracts React/Tailwind from `content.raw`
2. Extracts JSX from React component (`return (...)`)
3. Wraps in HTML template with Tailwind CDN
4. Converts `className=` to `class=` for browser compatibility
5. Base64 encodes for Vercel API

**Checklist**:
- [ ] WF-06 HTTP Request body wraps content in `landing_page_package` key
- [ ] `client_name` included at top level (used for Vercel project slug)
- [ ] Content is either `.content.raw` (React code) or `.html` (pre-rendered)
- [ ] Test deployment by checking Vercel URL actually renders (not blank page)
- [ ] If blank page: check if React imports were stripped, className→class conversion happened

---

## Principle N12: Vercel Deployment Visual Verification

**The problem**: Vercel deployment can "succeed" (HTTP 200, deployment ID returned) but produce a blank page. This happens when:
1. React component has browser-incompatible imports (`import React from 'react'`)
2. JSX attributes aren't converted (`className` → `class`)
3. JavaScript expressions remain in HTML (`{variable}` instead of rendered value)

**Source**: WF-06 deployed successfully but page was blank because React imports weren't stripped.

**The rule**: Deployment success (Layer 1) ≠ Visual correctness (Layer 4). Always verify at Layer 4 after deployment.

**Evidence Layers for Landing Page Deployment**:
- **Layer 1**: Vercel API returns `deployment_id` and `url`
- **Layer 2**: HTML file exists at URL (not 404)
- **Layer 3**: HTML contains expected sections/content
- **Layer 4**: Page renders correctly in browser (visual verification)

**Layer 4 Verification Methods**:
```bash
# Method 1: WebFetch with rendering check
WebFetch(url, prompt="Check if this page renders correctly. List section headers visible.")

# Method 2: Playwright screenshot (if webapp-testing skill available)
browser_snapshot(url)

# Method 3: Manual check
# Open URL in browser, verify content displays
```

**Common Layer 4 Failures and Fixes**:

| Symptom | Cause | Fix in WF-06b |
|---------|-------|---------------|
| Blank page | React imports not stripped | Add regex to remove `import` statements |
| `[object Object]` visible | JSON not stringified | Use `JSON.stringify()` for objects |
| `className` visible in HTML | JSX not converted | Replace `className=` → `class=` |
| Broken layout | Tailwind CDN not loading | Verify `<script src="cdn.tailwindcss.com">` present |
| No sections visible | JSX extraction failed | Debug regex pattern in Prepare Data node |

**Checklist**:
- [ ] After deployment, fetch URL and verify content renders (not blank)
- [ ] Check all 14 sections are visible (for landing pages)
- [ ] Verify client-specific content appears (not generic placeholders)
- [ ] If blank: check browser console for JavaScript errors
- [ ] Document deployment URL in response for user verification

---

## Principle N13: Orchestration-Logic Separation (Two-Layer Architecture)

**The problem**: n8n excels at visual orchestration but struggles with:
- Complex business logic (multiple conditionals, state management)
- Heavy computation (ML inference, large data processing)
- Debugging (Code node errors are opaque)
- Testing (no standard unit test framework for n8n Code nodes)

**Source**: Research across n8n community patterns and experience with WF-01 through WF-07 debugging.

**The rule**: Separate orchestration (n8n) from logic (external code).

```
┌─────────────────────────────────────────┐
│     n8n (Orchestration Layer)           │
│  ✓ Triggers (webhooks, schedules)       │
│  ✓ Routing (IF, Switch, Merge)          │
│  ✓ Simple transforms (Edit Fields)      │
│  ✓ Notifications (Slack, email)         │
│  ✓ Integration calls (HTTP Request)     │
│  ✗ Complex logic (use external)         │
│  ✗ Heavy computation (use external)     │
└─────────────────────────────────────────┘
                    ↓↑ HTTP/API
┌─────────────────────────────────────────┐
│     Python/FastAPI (Logic Layer)        │
│  ✓ Complex business logic               │
│  ✓ LLM calls with error handling        │
│  ✓ Data validation and transformation   │
│  ✓ Database operations                  │
│  ✓ Unit testable with pytest            │
└─────────────────────────────────────────┘
```

**Implementation Pattern**:
```python
# Python: Each step is an HTTP endpoint
@app.post("/wf02/extract-brief")
def extract_brief(request: BriefRequest) -> BriefResponse:
    """Maps to n8n WF-02 HTTP Request node"""
    transcript = request.transcript
    brief = extract_structured_brief(transcript)
    return BriefResponse(brief=brief, completeness=0.85)
```

```javascript
// n8n: HTTP Request node calls Python endpoint
{
  "method": "POST",
  "url": "https://api.example.com/wf02/extract-brief",
  "sendBody": true,
  "jsonBody": "={{ JSON.stringify($json) }}"
}
```

**Benefits**:
- Debug Python with standard tools (pytest, debugger, logs)
- n8n workflow stays small and visual
- Each layer does what it's best at
- Clients see meaningful workflow graphs

**Checklist**:
- [ ] Complex logic (>10 lines) lives in Python, not n8n Code nodes
- [ ] n8n calls Python via HTTP Request, not inline Code
- [ ] Python endpoints have clear input/output contracts
- [ ] Unit tests cover Python logic independently of n8n

---

## Principle N14: Workflow Modularization Threshold

**The problem**: Workflows with 20+ nodes become:
- Hard to debug (execution traces are long)
- Difficult to maintain (changes ripple unexpectedly)
- Slow to load in n8n editor
- Prone to memory issues on n8n Cloud

**Source**: n8n community consensus (5-10 nodes optimal), WF-07 with 45 nodes was problematic.

**The rule**: When a workflow exceeds **10 nodes**, decompose into sub-workflows.

**Decomposition criteria**:
1. **Single Responsibility**: Each sub-workflow does ONE thing
2. **Clear Contract**: Defined input/output JSON schema
3. **Independent Testing**: Can test sub-workflow in isolation
4. **Reusability**: Sub-workflow can be called from multiple parents

**Example**:
```
BEFORE: WF-07 (45 nodes, monolithic)
  Webhook → [45 nodes doing everything] → Response

AFTER: WF-07 (8 nodes, orchestrator)
  Webhook → Execute WF-02 → Execute WF-03 → Execute WF-04
         → Execute WF-05 → Execute WF-06 → Assemble → Response

Each sub-workflow: 8-12 nodes, single responsibility
```

**Threshold Guidelines**:
| Node Count | Action |
|------------|--------|
| 1-10 | OK - keep as single workflow |
| 11-15 | Consider decomposition |
| 16-20 | Should decompose |
| 20+ | Must decompose (maintenance nightmare) |

**Checklist**:
- [ ] Count nodes before adding more
- [ ] At 10+ nodes, identify decomposition points
- [ ] Each sub-workflow has clear name: `WF-0N: {Input} → {Output}`
- [ ] Parent workflow is orchestrator only (routing, not logic)

---

## Principle N15: Long-Running Operation Pattern (Async Webhook)

**The problem**: Webhooks have timeout limits:
- Cloudflare: ~100 seconds
- n8n Cloud: varies by plan
- HTTP clients: typically 30-60 seconds

Long-running operations (LLM chains, batch processing) exceed these limits.

**Source**: WF-06 page generation occasionally times out on complex pages.

**The rule**: Operations potentially exceeding **30 seconds** must use async pattern.

**Async Webhook Pattern**:
```
Request:
  Client → Webhook → Validate → Return {job_id, status_url}
                   ↓
           [Background Processing]
                   ↓
                Store Result

Status Check:
  Client → Status Webhook → Lookup job_id → Return {status, result?}
```

**Implementation in n8n**:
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

**Timeout Guidelines**:
| Expected Duration | Pattern |
|-------------------|---------|
| < 10 seconds | Synchronous OK |
| 10-30 seconds | Consider async |
| > 30 seconds | Must use async |
| > 2 minutes | Async + progress updates |

**Checklist**:
- [ ] Estimate operation duration before designing workflow
- [ ] Add "Respond to Webhook" node for immediate response
- [ ] Generate unique job_id for tracking
- [ ] Store results with job_id key
- [ ] Create status endpoint for polling
- [ ] Consider callback webhook for push notification
