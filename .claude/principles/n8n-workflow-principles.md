# n8n Workflow Principles Cluster

**Load when**: Building, debugging, or modifying n8n workflows. Keywords: n8n, workflow, webhook, node, automation, pipeline.

**Principles**: N1-N24 (n8n-specific)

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
| N18 | Four-Tier Testing Strategy | Test function → composition → endpoint → n8n node |
| N19 | DRY Test Fixtures | Single source of truth in tests/fixtures/ |
| N20 | MCP Testing Automation | Automate Tier 4 with n8n_test_workflow + n8n_executions |
| N21 | Folders + Tags Organization | Folders for scope, Tags for metadata |
| N22 | Workflow State Checkpointing | Hybrid native + git snapshots for recovery |
| N23 | Visual Organization | Sticky notes + node positioning for client presentations |
| N24 | Tags/Folders API Limitations | MCP addTag silently fails, Folders API not exposed |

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

## N18: Four-Tier Testing Strategy

n8n lacks robust testing infrastructure. The Two-Layer Architecture enables comprehensive testing through a four-tier pyramid.

**Problem**: n8n provides only data pinning and manual testing. No unit tests, no mocking, no CI integration.

**Solution**: Four-tier testing pyramid where Python handles testable logic:

| Tier | Scope | Tool | What It Tests |
|------|-------|------|---------------|
| **1. Unit** | Single function | pytest | Pure logic correctness |
| **2. Composition** | Functions together | pytest | Integration between functions |
| **3. E2E Endpoint** | Full API route | TestClient | HTTP contract, status codes, response schema |
| **4. n8n Node** | Workflow execution | MCP + pin data | Orchestration correctness |

**Fault Diagnosis Matrix**:

| Tier 1 | Tier 2 | Tier 3 | Tier 4 | Fault Location |
|--------|--------|--------|--------|----------------|
| ✅ | ✅ | ✅ | ❌ | n8n orchestration (node config, expressions, connections) |
| ✅ | ✅ | ❌ | - | API contract (routes, middleware, serialization) |
| ✅ | ❌ | - | - | Composition (function interaction, data flow) |
| ❌ | - | - | - | Unit logic (algorithm, edge case) |

**Rule**: When debugging, run all four tiers. The FIRST failing tier identifies fault location.

**Derived from**: N13 (Two-Layer Architecture) + N16 (Fault Isolation) + Core Principle #2 (Progressive Evidence).

**See**: [two-layer-n8n-architecture](../skills/two-layer-n8n-architecture/) for TDD workflow.

---

## N19: DRY Test Fixtures (Single Source of Truth)

Test data scattered across unit tests, API tests, and n8n pin data causes maintenance burden and inconsistency.

**Problem**: Same test case exists in:
- `tests/unit/test_func.py` (hardcoded dict)
- `tests/api/test_endpoint.py` (different hardcoded dict)
- n8n UI pin data (manual entry)

When schema changes, all three must update. They drift.

**Solution**: Single source of truth for test fixtures:

```
tests/
├── fixtures/                    # SINGLE SOURCE OF TRUTH
│   ├── wf02/
│   │   ├── input.json           # Standard input for WF-02
│   │   └── expected.json        # Expected output
│   └── common/
│       └── valid_client.json    # Shared fixtures
├── conftest.py                  # Fixture loader
├── unit/                        # Tier 1
├── composition/                 # Tier 2
├── api/                         # Tier 3
└── n8n/                         # Tier 4
```

**Fixture Loader Pattern**:
```python
# tests/conftest.py
FIXTURES_DIR = Path(__file__).parent / "fixtures"

def load_fixture(path: str) -> Any:
    return json.loads((FIXTURES_DIR / path).read_text())

@pytest.fixture
def wf02_input():
    return load_fixture("wf02/input.json")
```

**Rule**: All test tiers load from `tests/fixtures/`. n8n UI pin data is for debugging only, not systematic testing.

**Derived from**: Core Principle #23 (Configuration Variation) + N18 (Four-Tier Testing).

---

## N20: MCP Testing Automation

Tier 4 (n8n node testing) can be automated via n8n MCP, not just manual pin data.

**Problem**: Manual pin data testing is:
- Not reproducible (UI state not in git)
- Not CI-compatible
- Tedious for regression testing

**Solution**: Use n8n MCP tools for automated Tier 4 testing:

```python
# tests/n8n/test_wf02.py
def test_wf02_processes_valid_input():
    # Trigger workflow
    result = n8n_test_workflow(
        workflowId="wf02-id",
        data=load_fixture("wf02/input.json")
    )

    # Inspect execution
    execution = n8n_executions(
        action="get",
        id=result["executionId"],
        mode="full"
    )

    # Verify output
    assert execution["data"]["resultData"]["lastNodeExecutionData"] == expected
```

**MCP Capabilities for Testing**:

| Capability | MCP Tool | Use Case |
|------------|----------|----------|
| Trigger workflow | `n8n_test_workflow` | Execute with test data |
| Inspect execution | `n8n_executions(mode="full")` | Verify node outputs |
| Validate config | `validate_workflow` | Check before deploy |
| Check node state | `n8n_get_workflow` | Verify connections |

**MCP Limitations** (use pin data instead):
- Cannot execute isolated node
- Cannot evaluate expression without execution
- Cannot inject data mid-workflow

**Rule**: Automate Tier 4 with MCP for happy paths. Use pin data for edge cases requiring mid-workflow inspection.

**Derived from**: N18 (Four-Tier Testing) + Core Principle #20 (Execution Boundary).

**See**: `tests/n8n/` for MCP test examples.

---

## N21: Folders + Tags Organization (Dual-Axis Workflow Management)

n8n provides Folders and Tags as complementary organization tools. Using them together enables clear project boundaries AND cross-cutting workflow metadata.

**Problem**: With 10+ workflows across multiple projects, Claude (via MCP) can accidentally mix up unrelated workflows or miss context about what needs attention.

**Solution**: Use Folders for **project scope** and Tags for **workflow state/type**.

### Folders (Project Boundaries)

Folders answer: **"Which project am I working on?"**

```
📁 SS-Automation          ← Main fulfillment pipeline
   ├── WF-01 through WF-10
📁 LinkedIn               ← Separate project
   ├── Research Bot
   └── Auto-Responder
📁 Sandbox                ← Test/experimental
   └── TEST: *
```

**When to create a new folder**: New project, new client, or fundamentally different purpose.

### Tags (Workflow Metadata)

Tags answer: **"What is this workflow's status/type?"**

| Tag | Purpose | Example |
|-----|---------|---------|
| `production` | Active in prod | WF-02, WF-03 |
| `disabled` | Intentionally off | LinkedIn Auto-Responder |
| `needs-fix` | Has known issues | WF-06b |
| `utility` | Helper/sub-workflow | WF-10 |
| `core` | Critical path | WF-02, WF-06 |
| `test` | Test workflows | TEST: Slack Webhook |

### Communication Protocol (How to Scope Claude)

| You Say | Claude Understands |
|---------|-------------------|
| "Fix the fulfillment pipeline" | Look in `📁 SS-Automation` folder |
| "What's broken?" | Filter by tag `needs-fix` |
| "Don't touch LinkedIn stuff" | Ignore `📁 LinkedIn` folder |
| "Which are deployed?" | Filter by tag `production` |
| "Fix WF-06" | Check folder context + tags for dependencies |

### MCP Usage

```python
# Filter by tag
n8n_list_workflows(tags=["production"])     # Only active workflows
n8n_list_workflows(tags=["needs-fix"])      # What needs attention

# Combined with folder context (in prompt)
"Look at SS-Automation folder, show workflows tagged needs-fix"
```

**Rule**: Folders define scope (WHERE to look). Tags describe state (WHAT to know about it).

**Requirements**: Folders require n8n v1.85.0+ and Registered Community Edition or paid plan.

**Derived from**: Core Principle #1 (Defensive Programming) - prevent accidental cross-project interference.

---

## N22: Workflow State Checkpointing (Hybrid Recovery Strategy)

Workflows can be corrupted by manual editing, failed MCP updates, or accidental node deletions. n8n has native versioning, but long-term recovery needs git-based snapshots.

**Problem**: Multiple recovery needs:
- **Quick recovery**: "I just broke something, undo!"
- **Long-term versioning**: "What did this workflow look like 3 months ago?"
- **Milestone documentation**: "Snapshot the working state before major refactor"

**Solution**: Hybrid approach using n8n native versioning + git JSON snapshots.

### n8n Native Versioning (Quick Recovery)

n8n automatically tracks workflow changes. Use MCP `n8n_workflow_versions` tool for recovery.

| Mode | Purpose | Example |
|------|---------|---------|
| `list` | See version history | `n8n_workflow_versions(mode="list", workflowId="...")` |
| `get` | Get specific version | `n8n_workflow_versions(mode="get", versionId=561)` |
| `rollback` | Restore previous version | `n8n_workflow_versions(mode="rollback", workflowId="...")` |
| `prune` | Keep N most recent | `n8n_workflow_versions(mode="prune", maxVersions=10)` |

**Capabilities**:
- Automatic tracking (every save creates version)
- Complete workflow snapshot (nodes, connections, parameters)
- One-command rollback with automatic backup
- Version list with timestamps for audit

**Limitations**:
- Retention policy controlled by n8n (may prune old versions)
- No commit messages or milestone markers
- No cross-workflow correlation (what changed together?)

### Git JSON Snapshots (Long-Term Versioning)

For milestone documentation and long-term versioning, export workflow JSON to git.

**Directory Structure**:
```
.claude/state/n8n-snapshots/
├── wf01-client-onboarding.json
├── wf02-page-spec-generation.json
├── wf06-landing-page-generation.json
└── ...
```

**When to Snapshot**:
- Before major refactoring
- After completing a fix (milestone)
- Before experimenting with changes
- When deploying to production

**MCP Export Command**:
```python
# Get complete workflow JSON
workflow = n8n_get_workflow(id="workflow-id", mode="full")
# Save to git-tracked location
write_file(f".claude/state/n8n-snapshots/{workflow_name}.json", workflow)
```

### Decision Matrix

| Scenario | Use n8n Native | Use Git Snapshot |
|----------|---------------|------------------|
| Just broke something | ✅ `rollback` | |
| Debugging yesterday's state | ✅ `get` | |
| Pre-refactor backup | ✅ implicit | ✅ commit message |
| Audit 3 months ago | | ✅ git history |
| Team documentation | | ✅ PR description |
| Cross-workflow change set | | ✅ single commit |

### Checkpoint Triggers

**Auto-checkpoint** (n8n native handles):
- Every workflow save

**Manual checkpoint** (git snapshot):
- `/checkpoint "completed WF-06 14-section fix"` → exports all modified workflows with commit message
- Before starting work: `git status` + snapshot if stale

**Rule**: Use n8n native for quick recovery (within session). Use git snapshots for milestones and long-term versioning.

**Implementation**:
- Add `/checkpoint` command that exports modified workflows to git
- Track last-checkpoint timestamp per workflow
- Warn if workflow modified but not checkpointed in 24h

**Derived from**: Core Principle #2 (Progressive Evidence) - snapshots are Layer 4 evidence of known-good state.

---

## N23: Visual Organization (Client Presentation Quality)

Workflows can become visually cluttered, making them hard to present to clients or maintain. n8n provides sticky notes and node positioning for visual organization.

**Problem**: Complex workflows with 15+ nodes lack visual structure:
- No section boundaries visible
- Node purpose unclear at glance
- Hard to explain to non-technical stakeholders
- Maintenance burden increases with visual chaos

**Solution**: Use sticky notes as section dividers and organized node positioning for clear visual flow.

### Sticky Notes for Section Labels

n8n's `n8n-nodes-base.stickyNote` node provides visual documentation:

| Property | Purpose | Example |
|----------|---------|---------|
| `content` | Markdown description | `## 📥 Input\n\nReceives incoming data.` |
| `width` | Section width (px) | 500 |
| `height` | Section height (px) | 300 |
| `color` | Section color (1-5) | 2 (green) |

**Color Semantics**:

| Code | Color | Recommended Use |
|------|-------|-----------------|
| 1 | Yellow | Overview, highlights |
| 2 | Green | Input, notifications |
| 3 | Blue | Processing, output |
| 4 | Purple | External API calls |
| 5 | Gray | Branching, routing |

### Section Detection Algorithm

Classify nodes into logical sections for visual organization:

```
Trigger/Webhook → INPUT section
IF/Switch/Merge → BRANCHING section
HTTP Request    → API section
Code/Set        → PROCESSING section
Slack/Email     → NOTIFICATION section
Final Code/Set  → OUTPUT section
```

### Layout Pattern

Organize sections left-to-right with sticky notes behind node groups:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ## Workflow Name (Yellow - full width overview)                              │
└─────────────────────────────────────────────────────────────────────────────┘

┌───────────────┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│ 📥 Input      │ │ ⚙️ Processing │ │ 🌐 API Calls  │ │ 📤 Output     │
│ (Green)       │ │ (Blue)        │ │ (Purple)      │ │ (Blue)        │
│               │ │               │ │               │ │               │
│ [Trigger]     │ │ [Code]        │ │ [HTTP Req]    │ │ [Final Set]   │
└───────────────┘ └───────────────┘ └───────────────┘ └───────────────┘
```

### MCP Operations for Visual Organization

```python
# Add sticky note section
n8n_update_partial_workflow(
    id="workflow-id",
    operations=[{
        "type": "addNode",
        "node": {
            "name": "📥 Input Section",
            "type": "n8n-nodes-base.stickyNote",
            "position": [100, 150],
            "parameters": {
                "content": "## 📥 Input\n\nReceives and validates incoming data.",
                "width": 500,
                "height": 300,
                "color": 2
            }
        }
    }]
)

# Move node to organized position
n8n_update_partial_workflow(
    id="workflow-id",
    operations=[{
        "type": "moveNode",
        "nodeName": "Webhook Trigger",
        "position": [150, 250]
    }]
)
```

### Command: `/beautify-workflow`

Quick beautification command:

```bash
/beautify-workflow WF-09           # By name pattern
/beautify-workflow 61qxAjTDrUCeELc2 # By workflow ID
```

**What it does**:
1. Analyzes workflow structure
2. Detects logical sections
3. Adds section sticky notes
4. Organizes node positions
5. Adds overview sticky note at top

**Rule**: Beautify workflows before client presentations. Organize nodes into visual sections with descriptive sticky notes.

**Derived from**: N21 (Folders + Tags) - extends organization from project-level to workflow-level visual clarity.

**See**: [/beautify-workflow command](../commands/beautify-workflow.md) for full implementation.

---

## N24: Tags/Folders API Limitations (MCP Incomplete Operations)

The n8n MCP `addTag` operation silently fails because it implements only half the required API flow. Folders have no public API at all.

**Problem**: When using MCP to organize workflows with tags or folders:
- `addTag` operation reports success but tags don't persist
- No MCP operations exist for folder management
- No error messages indicate what went wrong

**Root Cause Analysis**:

### Tags API (Two-Step Process)

The n8n public API (v1.29.0+) requires a **two-step process** for tags:

```bash
# Step 1: Create tag (if doesn't exist)
POST /api/v1/tags
Body: {"name": "production"}
Response: {"id": "abc123", "name": "production"}

# Step 2: Assign tag to workflow using tag ID
PUT /api/v1/workflows/{workflowId}/tags
Body: [{"id": "abc123"}]
```

**MCP `addTag` only implements step 2**, passing a tag name instead of ID. The API silently ignores invalid IDs, causing the "success but no effect" behavior.

**Workaround**: Use direct API calls via curl:

```bash
# Get API key from Doppler
N8N_API_KEY=$(doppler secrets get N8N_API_KEY --plain)

# Step 1: Create tag
TAG_RESPONSE=$(curl -s -X POST "https://{instance}/api/v1/tags" \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"name": "production"}')
TAG_ID=$(echo $TAG_RESPONSE | jq -r '.id')

# Step 2: Assign to workflow
curl -X PUT "https://{instance}/api/v1/workflows/{workflowId}/tags" \
  -H "X-N8N-API-KEY: $N8N_API_KEY" \
  -H "Content-Type: application/json" \
  -d "[{\"id\": \"$TAG_ID\"}]"
```

### Folders API (Not Exposed)

| Feature | n8n UI | Public API | MCP |
|---------|--------|------------|-----|
| Create folders | ✅ | ❌ Not exposed | ❌ |
| Move to folder | ✅ | ❌ Not exposed | ❌ |
| List by folder | ✅ | ❌ Not exposed | ❌ |

The internal API exists but is undocumented and will break with updates.

**Recommendation**: Manage folders via n8n UI until public API is available.

### API Versions Reference

| Feature | n8n Version | Notes |
|---------|-------------|-------|
| Tags API | v1.29.0+ | Requires two-step process |
| Current Cloud | v2.33.5 | Tags supported, Folders UI-only |
| Folders | v1.85.0+ | UI only, no public API |

**Rule**: Don't use MCP `addTag` operation. Use direct API calls for tags. Use n8n UI for folders.

**Derived from**: Core Principle #2 (Progressive Evidence) — Layer 1 success (operation reported OK) didn't match Layer 4 reality (tag not persisted).

**See**: [n8n-workflow-development skill](../skills/n8n-workflow-development/) for workaround examples.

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
│   ├── N17 (Credential Separation) — DRY secrets via Python endpoint
│   └── N18 (Four-Tier Testing) — comprehensive testing pyramid
│       ├── N19 (DRY Fixtures) — single source of truth
│       └── N20 (MCP Automation) — automated Tier 4
├── N8 (Expression Limits)
│   └── N7 (Merge Semantics) — branch behavior is non-obvious
├── N21 (Folders + Tags) — dual-axis organization for Claude scope control
│   ├── N23 (Visual Organization) — extends to workflow-level visual clarity
│   └── N24 (API Limitations) — documents MCP/API gaps for tags/folders
└── N22 (State Checkpointing) — hybrid n8n native + git for recovery
```
