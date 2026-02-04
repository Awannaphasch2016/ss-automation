---
name: n8n-workflow-development
description: Build, debug, and maintain n8n workflows using the n8n MCP tools. Covers workflow creation, webhook management, chained sub-workflows, error diagnosis, and cloud deployment.
domain: n8n
tuple_binding:
  slot: Strategy
  effect: plan
---

# n8n Workflow Development (L2: Methodologies)

**Layer**: L2 (Methodologies - abstract approaches)

**Focus**: Building and debugging n8n automation workflows via MCP tools

**Source**: Patterns from WF-01 through WF-09 development (ss-automation project)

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

## Conversation Conventions

### Implicit "Result" Reference

When users ask about "result", "output", or "data" without specifying a workflow:
- **Assume**: They mean the **latest workflow execution output**
- **Default**: WF-07 (End-to-End Demo) is the master pipeline
- **Focus**: The generated content/data, not workflow mechanics
- **Include failures**: If execution failed, report error details

**Examples**:
- "What was the headline?" → Show headline from latest WF-07 output
- "Show me the result" → Show generated data from most recent execution
- "Did it work?" → Report success/failure of latest execution with key outputs

**Why this matters**: Users care about what was produced, not which nodes ran. They expect you to track context across the conversation.

### Execution Context Tracking

Maintain awareness of:
- Latest execution ID (e.g., #1382)
- Which workflow was run (usually WF-07 for full pipeline)
- Key outputs (landing page URL, Drive folder, Sheet URL)
- Success/failure status

**Related Skills**:
- [two-layer-n8n-architecture](../two-layer-n8n-architecture/) - Code-first development pattern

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
| `n8n_health_check` | Discover environment | Find cloud subdomain, env info |
| `search_nodes` | Find node types | Discovering available nodes |
| `get_node` | Node documentation | Understanding node parameters |

---

## Methodology: Test-First n8n Development Protocol (N25)

**Core Principle**: Tests must pass BEFORE pushing changes to n8n. This ensures Python code state and n8n workflow state stay synchronized.

**Why this matters**: Without this protocol, n8n changes happen immediately while tests never get written, causing code/test/n8n drift.

### The Protocol

```
Request to change n8n workflow
        ↓
┌─────────────────────────────────────────┐
│ STEP 0: Classify Change Layer           │
│                                          │
│ Does this change Python logic?           │
│ ├─ YES → Full Test-First Protocol        │
│ └─ NO → n8n Contract Check Only          │
└─────────────────────────────────────────┘
```

### For Python Logic Changes (60% of cases)

When the change involves Python code (`src/fulfillment/`, `src/drive/`, `src/api/`):

```
1. Write/update pytest (Tier 1-3)
   └─ tests/unit/ or tests/api/
        ↓
2. Run pytest - MUST PASS before continuing
   └─ pytest tests/ -v
        ↓
3. Implement Python code changes
        ↓
4. Run pytest again - MUST PASS
        ↓
5. Update n8n workflow to call new/changed endpoint
   └─ n8n_update_partial_workflow(...)
        ↓
6. Run n8n execution - verify integration
   └─ n8n_test_workflow(...) or n8n_executions(...)
        ↓
7. Update contracts.yaml if workflow structure changed
```

**Enforcement**: DO NOT call `n8n_update_*` until pytest passes.

### For n8n-Only Changes (40% of cases)

When the change is purely n8n (node references, expressions, credentials):

```
1. Update contracts.yaml with expected structure
   └─ tests/n8n/contracts.yaml
        ↓
2. Make n8n change
   └─ n8n_update_partial_workflow(...)
        ↓
3. Run n8n execution
        ↓
4. Verify output matches contract
```

**Why**: n8n-specific bugs (wrong `$json` reference, merge semantics, credential issues) can't be caught by Python tests. The contract serves as the "test".

### Change Layer Classification

| Bug/Change Type | Layer | Protocol |
|-----------------|-------|----------|
| Business logic error | Python | Full Test-First |
| API contract mismatch | Python | Full Test-First |
| New endpoint needed | Python | Full Test-First |
| Wrong `$('NodeName')` reference | n8n | Contract Check |
| Merge node deadlock (N7) | n8n | Contract Check |
| Webhook not registered (N4) | n8n | Contract Check |
| Credential configuration | n8n | Contract Check |
| Expression syntax error | n8n | Contract Check |

### Test-First Checklist

Before ANY n8n change, verify:

- [ ] **Classified**: Is this Python or n8n-only change?
- [ ] **If Python**: Test file exists or created
- [ ] **If Python**: `pytest tests/ -v` passes
- [ ] **If n8n-only**: `contracts.yaml` updated
- [ ] **After change**: n8n execution validates output
- [ ] **After change**: Contract still matches workflow

### Why Not Just Test in n8n?

| n8n Execution | pytest |
|---------------|--------|
| Not repeatable (different data) | Repeatable |
| Not in version control | Version controlled |
| Not automated | CI/CD integrated |
| Slow feedback (cloud latency) | Fast feedback |
| Can't isolate logic bugs | Isolates logic layer |

**Key insight**: n8n execution is Layer 4 (ground truth) verification, but it's not sufficient for regression detection or fault isolation.

---

## Checklists

### Workflow Creation Checklist

**Before Creating**:
- [ ] Define trigger type (webhook, schedule, manual)
- [ ] Map data flow: source → transformations → output
- [ ] Identify sub-workflows needed
- [ ] Decide notification points (Slack, email)

**Node Configuration**:
- [ ] HTTP Request nodes have explicit `method`
- [ ] Body nodes have `sendBody: true`, `contentType`, `specifyBody`, `jsonBody`
- [ ] Webhook URLs use correct host (cloud vs local)
- [ ] No `$env` references (blocked on n8n Cloud)

**Data Flow**:
- [ ] Non-adjacent data access uses `$('NodeName').item.json`
- [ ] Side-effect nodes don't break data chain
- [ ] Final output references data node, not notification node

**Testing**:
- [ ] Workflow activated before testing webhooks
- [ ] Verify response contains data (not just HTTP 200)
- [ ] Check execution logs for node-level errors
- [ ] Verify at Layer 2+ (actual data, not just status)

### Node Update Checklist

- [ ] Read current workflow before modifying
- [ ] Use read-modify-write pattern (not partial update)
- [ ] Include ALL existing parameters in update
- [ ] Verify node still has expected parameters after update

### Environment Checklist

- [ ] Run `n8n_health_check(mode="diagnostic")` for cloud subdomain
- [ ] Verify node typeVersions supported on target environment
- [ ] Check Execute Workflow parameter format for typeVersion
- [ ] Test on target environment (cloud vs local)

---

## Decision Trees

### Error Diagnosis Decision Tree

```
Workflow failed?
├─ Get error: n8n_executions(action="list", status="error")
│
├─ Check error message:
│  ├─ "access to env vars" → Remove $env, use Variables
│  ├─ "webhook not registered" → Activate workflow
│  ├─ "JSON needs to be valid" → Fix $json reference
│  ├─ "Cannot read property" → Check upstream produced data
│  └─ All fields null → Fix final node reference
│
├─ Check node count:
│  ├─ Fewer than expected → Merge node deadlock (N7)
│  └─ Expected → Continue
│
└─ Fix and verify at Layer 2+
```

### Sub-Workflow Invocation Decision Tree

```
Need to call sub-workflow?
│
├─ Check sub-workflow trigger type:
│  ├─ Execute Workflow Trigger → Use Execute Workflow node
│  ├─ Webhook Trigger → Use HTTP Request node
│  └─ Both triggers → Either works (prefer Execute Workflow)
│
├─ Check typeVersion compatibility:
│  ├─ Execute Workflow v1.2+ → Use __rl format for workflowId
│  └─ Execute Workflow v1.0 → Plain string OK
│
└─ Handle output defensively (may be partial)
```

### Expression vs Code Node Decision Tree

```
Need logic in n8n node?
│
├─ Simple field read? → Expression: $json.field
├─ Simple fallback? → Expression: $json.field || 'default'
├─ Multi-level fallback? → Code node
├─ Conditional logic? → Code node
├─ String building from multiple sources? → Code node
└─ Data transformation (map/filter)? → Code node
```

---

## Methodology: Error Diagnosis Protocol

### Step 1: Get the Error

```
n8n_executions(action="list", workflowId="...", status="error", limit=1)
n8n_executions(action="get", id="...", mode="error")
```

### Step 2: Read Error Context

| Field | What It Tells You |
|-------|-------------------|
| `primaryError.message` | What failed |
| `primaryError.nodeName` | Where it failed |
| `upstreamContext.sampleItems` | Data the failing node received |
| `executionPath` | Nodes that succeeded before failure |

### Step 3: Classify and Fix

See [troubleshooting.md](./docs/troubleshooting.md) for error→fix mapping.

### Step 4: Verify at Layer 2+

Don't just check HTTP 200 - verify actual response data exists.

---

## Methodology: Two-Layer Fault Isolation

**Core Insight**: Code tests guarantee logic correctness. When Python tests pass but n8n fails, fault is in orchestration layer.

| Python Tests | n8n Workflow | Error Type | Debug Focus |
|--------------|--------------|------------|-------------|
| FAIL | - | **L1-Logic** | Python code |
| PASS | FAIL | **L2-Orchestration** | n8n nodes |
| PASS | PASS (E2E FAIL) | **L1↔L2-Contract** | Schemas |

See [two-layer-n8n-architecture skill](../two-layer-n8n-architecture/) for full pattern.

---

## Workflow Modularization Threshold

| Node Count | Action |
|------------|--------|
| 1-10 | OK - keep as single workflow |
| 11-15 | Consider decomposition |
| 16-20 | Should decompose |
| 20+ | Must decompose |

**Decomposition criteria**:
- Single Responsibility: Each sub-workflow does ONE thing
- Clear Contract: Defined input/output JSON schema
- Independent Testing: Can test sub-workflow in isolation

---

## Long-Running Operation Threshold

| Expected Duration | Pattern |
|-------------------|---------|
| < 10 seconds | Synchronous OK |
| 10-30 seconds | Consider async |
| > 30 seconds | Must use async |
| > 2 minutes | Async + progress updates |

**Async pattern**: Return job_id immediately, poll status endpoint.

---

## Load Principles & Docs

**Principles** (L1 - WHY):
- [n8n-workflow-principles.md](../../principles/n8n-workflow-principles.md) — N1-N24

**Patterns** (L3 - HOW concrete):
- [patterns.md](./docs/patterns.md) — Code examples
- [troubleshooting.md](./docs/troubleshooting.md) — Error diagnosis

---

## Workflow Organization (Folders + Tags)

Use n8n's dual-axis organization to help Claude understand project scope.

### Folder Structure (Project Boundaries)

```
📁 SS-Automation          ← "Look at fulfillment pipeline"
   ├── WF-01 through WF-10
📁 LinkedIn               ← "Don't touch this"
   ├── Research Bot
   └── Auto-Responder
📁 Sandbox                ← "Test workflows"
   └── TEST: *
```

**MCP filter**: Folders are scoped via prompt context, not MCP parameter.

### Tag Strategy (Workflow Metadata)

| Tag | Meaning | MCP Usage |
|-----|---------|-----------|
| `production` | Active/deployed | `n8n_list_workflows(tags=["production"])` |
| `needs-fix` | Known issues | `n8n_list_workflows(tags=["needs-fix"])` |
| `utility` | Helper workflow | Filter out from main list |
| `core` | Critical path | Focus attention |
| `test` | Test workflow | Exclude from production queries |
| `disabled` | Intentionally off | Exclude from queries |

### Scoping Claude's Attention

| User Says | Claude Action |
|-----------|---------------|
| "Fix fulfillment" | Scope to SS-Automation folder |
| "What's broken?" | Query `needs-fix` tag |
| "List production workflows" | Query `production` tag |
| "Ignore LinkedIn" | Exclude LinkedIn folder from context |

**See**: N21 (Folders + Tags Organization) in principles.

### API/MCP Limitations for Tags and Folders

**CRITICAL**: The n8n MCP `addTag` operation is **incomplete** and will silently fail.

#### Tags API Limitation

The n8n public API (v1.29.0+) requires a **two-step process** for tags:

```bash
# Step 1: Create tag first (if doesn't exist)
POST /api/v1/tags
Body: {"name": "production"}
Response: {"id": "abc123", "name": "production"}

# Step 2: Assign tag to workflow using tag ID
PUT /api/v1/workflows/{workflowId}/tags
Body: [{"id": "abc123"}]
```

**MCP `addTag` only does step 2** with a tag name (not ID), causing silent failure.

**Workaround**: Use direct API calls via curl or HTTP Request node:

```bash
# Create tags via direct API
N8N_API_KEY=$(doppler secrets get N8N_API_KEY --plain)
curl -X POST "https://{instance}/api/v1/tags" \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "production"}'

# Then assign to workflow
curl -X PUT "https://{instance}/api/v1/workflows/{id}/tags" \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  -H "Content-Type: application/json" \
  -d '[{"id": "tag-id-from-step-1"}]'
```

#### Folders API Limitation

| Feature | UI | Public API | MCP |
|---------|-----|------------|-----|
| Create folders | ✅ | ❌ Not exposed | ❌ |
| Move to folder | ✅ | ❌ Not exposed | ❌ |
| List by folder | ✅ | ❌ Not exposed | ❌ |

**Folders are UI-only** - no public API support yet. The internal API exists but is undocumented and will break with updates.

**Recommendation**: Use n8n UI for folder management until public API is available.

**See**: N24 (Tags/Folders API Limitations) in principles.

---

## Workflow Recovery (State Checkpointing)

Use hybrid approach: n8n native for quick recovery, git snapshots for milestones.

### Quick Recovery (n8n Native)

```python
# List versions
n8n_workflow_versions(mode="list", workflowId="abc123")

# Get specific version
n8n_workflow_versions(mode="get", versionId=561)

# Rollback to previous version
n8n_workflow_versions(mode="rollback", workflowId="abc123")
```

### Milestone Snapshots (Git)

Before major refactoring, export workflow JSON:

```python
# Export workflow
workflow = n8n_get_workflow(id="abc123", mode="full")
# Save to git-tracked location
# .claude/state/n8n-snapshots/wf06-landing-page.json
```

### When to Use Each

| Scenario | n8n Native | Git Snapshot |
|----------|------------|--------------|
| Just broke something | ✅ | |
| Pre-refactor backup | | ✅ |
| Long-term audit | | ✅ |
| Quick undo | ✅ | |

**See**: N22 (Workflow State Checkpointing) in principles.

---

---

## Understanding n8n Scope (Critical for Testing)

**Key Insight**: n8n uses **topological scope** (defined by connections), not **lexical scope** (defined by code structure like Python). This fundamental difference requires specialized testing approaches.

### Python Scope vs n8n Scope

| Aspect | Python | n8n |
|--------|--------|-----|
| **Scope Model** | Lexical (code structure) | Topological (connection graph) |
| **Variable Access** | Any variable in scope | Only from connected upstream nodes |
| **Reference Syntax** | `variable_name` | `$json`, `$('Node Name').item.json` |
| **Validation** | Type checker, linter | Requires graph traversal |

### Data Flow Through Connections

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Node A    │────>│   Node B    │────>│   Node C    │
│ output: {x} │     │ input: $json│     │ input: $json│
└─────────────┘     └─────────────┘     └─────────────┘

Node B can ONLY access:
- $json (from direct upstream = Node A)
- $('Node A').item.json (explicit reference)

Node B CANNOT access:
- Node C's output (downstream)
- Variables from Node D (not connected)
```

### Why This Matters for Testing

Python tests validate code correctness but **cannot** validate:
1. What data flows INTO a node via connections
2. Whether `$json.field` references resolve to actual data
3. Whether transformations preserve required fields

**Example Bug** (Slack N/A issue):
```
[Step 7] outputs: {ids: {campaign_id, ad_id}}
    ↓ (Format transforms to flat structure)
[Format Step 7] outputs: {Step, Status, Details}  ← ids LOST
    ↓
[Update Sheet] outputs: {Step, Status, Details}
    ↓
[Slack] expects: $json.ids.campaign_id  ← N/A!
```

Python tests pass because the code is syntactically valid. The bug is in the **graph topology** (what connects to what).

### Testing the Scope Gap

To catch scope-related bugs, add these test types:

| Test Type | What It Validates | Example |
|-----------|-------------------|---------|
| **Connection Contract** | Upstream output ⊇ downstream input expectations | Slack expects `ids` from upstream |
| **Data Flow Tracing** | Field exists via upstream path | `ids.campaign_id` flows to Slack |
| **Sentinel Detection** | N/A, -, null in required fields | No `N/A` in campaign_id |

**See**: N26-N28 in [n8n-testing-principles](../../principles/n8n-testing-principles.md) for implementation details.

---

## Visual Organization (Client Presentations)

Make workflows presentable for clients using sticky notes and organized layouts.

### Quick Beautify

Use the `/beautify-workflow` command:

```bash
/beautify-workflow WF-09           # Beautify by name
/beautify-workflow 61qxAjTDrUCeELc2 # Beautify by ID
```

### Manual Sticky Note Addition

```python
# Add section sticky note via MCP
n8n_update_partial_workflow({
    id: "workflow-id",
    operations: [{
        type: "addNode",
        node: {
            name: "📥 Input Section",
            type: "n8n-nodes-base.stickyNote",
            position: [150, 150],
            parameters: {
                content: "## 📥 Input\n\nReceives and validates incoming data.",
                width: 500,
                height: 300,
                color: 2  # Green
            }
        }
    }]
})
```

### Section Color Reference

| Color | Code | Recommended Use |
|-------|------|-----------------|
| Yellow | 1 | Overview, highlights |
| Green | 2 | Input, notifications |
| Blue | 3 | Processing, output |
| Purple | 4 | External API |
| Gray | 5 | Branching, routing |

### Section Layout Pattern

```
┌─────────────────────────────────────────────────────────────┐
│ ## Workflow Overview (Yellow - spans full width)            │
└─────────────────────────────────────────────────────────────┘

┌───────────┐ ┌───────────┐ ┌───────────┐ ┌───────────┐
│ 📥 Input  │ │ ⚙️ Process│ │ 🌐 API    │ │ 📤 Output │
│ (Green)   │ │ (Blue)    │ │ (Purple)  │ │ (Blue)    │
│           │ │           │ │           │ │           │
│ [Nodes]   │ │ [Nodes]   │ │ [Nodes]   │ │ [Nodes]   │
└───────────┘ └───────────┘ └───────────┘ └───────────┘
```

**See**: [/beautify-workflow command](../../commands/beautify-workflow.md) for full implementation.

---

## n8n Instance Switching (Local vs Cloud)

Switch between multiple n8n instances (local development, cloud production) without manually editing config files.

### Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│ n8n-switch CLI  │────>│ ~/.config/      │────>│ n8n-mcp-launcher│
│ (set target)    │     │ n8n-target      │     │ (read target)   │
└─────────────────┘     └─────────────────┘     └────────┬────────┘
                                                         │
                                                         ▼
                                              ┌─────────────────────┐
                                              │   Doppler Config    │
                                              ├─────────────────────┤
                                              │ dev_anak → local    │
                                              │ dev      → cloud    │
                                              └────────┬────────────┘
                                                       │
                                                       ▼
                                              ┌─────────────────────┐
                                              │     n8n MCP         │
                                              │ (loaded with creds) │
                                              └─────────────────────┘
```

### Available Instances

| Target | Doppler Config | n8n URL |
|--------|----------------|---------|
| `local` | `dev_anak` | `http://localhost:5678/api/v1` |
| `cloud` | `dev` | `https://anakwannaphaschaiyong.app.n8n.cloud/api/v1` |

### Switching Commands

```bash
# Switch to local n8n (for development, Two-Layer testing)
n8n-switch local

# Switch to cloud n8n (for production workflows)
n8n-switch cloud

# Check current target
n8n-switch status

# List all available targets
n8n-switch list
```

### After Switching

**Restart Claude Code** to pick up the new n8n target. The MCP server reads credentials from Doppler on startup.

### Components

| File | Purpose |
|------|---------|
| `~/.local/bin/n8n-switch` | CLI to switch between targets |
| `~/.local/bin/n8n-mcp-launcher` | Wrapper that reads target and launches n8n-mcp with Doppler creds |
| `~/.config/n8n-target` | Persists selected target (contains `dev_anak` or `dev`) |
| `.mcp.json` (project) | MCP config uses launcher instead of hardcoded creds |

### Why Switch?

| Use Case | Target |
|----------|--------|
| Developing/testing Two-Layer Architecture | `local` |
| Testing Python FastAPI integration | `local` |
| Modifying production workflows | `cloud` |
| Debugging production executions | `cloud` |
| Offline development | `local` |

### Local n8n Setup

If local n8n isn't running:

```bash
cd ~/n8n-local
docker compose up -d

# Verify running
curl http://localhost:5678/
```

**See**: `.claude/research/2026-02-04-self-hosted-n8n-setup.md` for full setup guide.

### Adding New Instances

To add a new n8n instance (e.g., staging):

1. **Create Doppler config**:
   ```bash
   doppler configs create stg_n8n -p ss-automation
   doppler secrets set N8N_API_URL="https://staging.n8n.example.com/api/v1" \
     N8N_API_KEY="..." --config stg_n8n -p ss-automation
   ```

2. **Update n8n-switch script** (`~/.local/bin/n8n-switch`):
   ```bash
   staging|stg_n8n)
       echo "stg_n8n" > "$TARGET_FILE"
       echo "✓ Switched to STAGING n8n"
       ;;
   ```

3. **Update n8n-mcp-launcher** (`~/.local/bin/n8n-mcp-launcher`):
   ```bash
   staging|stg_n8n)
       DOPPLER_CONFIG="stg_n8n"
       ;;
   ```

4. **Restart Claude Code** to apply changes.
