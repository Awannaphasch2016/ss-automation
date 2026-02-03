# n8n Testing Principles (N18-N20, N25-N28)

**Load when**: Writing tests for n8n workflows, debugging test failures, setting up test fixtures, enforcing test-first development, validating data flow contracts.

**Keywords**: pytest, test, fixture, MCP, n8n_test_workflow, pin data, four-tier, unit, composition, endpoint, contract, scope, $json, sentinel, N/A, data flow

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N18 | Four-Tier Testing Strategy | Test function -> composition -> endpoint -> n8n node |
| N19 | DRY Test Fixtures | Single source of truth in tests/fixtures/ |
| N20 | MCP Testing Automation | Automate Tier 4 with n8n_test_workflow + n8n_executions |
| N25 | Test-First n8n Development | Tests MUST pass before pushing to n8n |
| N26 | Topological Scope Testing | n8n scope is connections, not code - test data flow through graph |
| N27 | Connection Contract Validation | Validate upstream output ⊇ downstream $json expectations |
| N28 | Sentinel Value Detection | N/A, -, null in required fields indicate upstream contract violations |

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
| Pass | Pass | Pass | Fail | n8n orchestration (node config, expressions, connections) |
| Pass | Pass | Fail | - | API contract (routes, middleware, serialization) |
| Pass | Fail | - | - | Composition (function interaction, data flow) |
| Fail | - | - | - | Unit logic (algorithm, edge case) |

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

## N25: Test-First n8n Development Protocol

n8n changes happen immediately (live on cloud) while tests never get written. This causes code/test/n8n drift where Python code, Python tests, and n8n workflows become unsynchronized.

**Problem**: Without enforcement, the development workflow becomes:
1. User: "Fix WF-09"
2. Claude: Fixes Python code
3. Claude: Pushes to n8n
4. User: "It works!"
5. Tests never written

**Solution**: Mandatory test-first protocol based on change layer classification:

**For Python Logic Changes** (60% of cases):
```
1. Write/update pytest → 2. Run pytest (MUST PASS) → 3. Implement code → 4. Run pytest (MUST PASS) → 5. Push to n8n → 6. Update contracts.yaml
```

**For n8n-Only Changes** (40% of cases):
```
1. Update contracts.yaml → 2. Make n8n change → 3. Run n8n execution → 4. Verify against contract
```

**Change Layer Classification**:

| Bug/Change Type | Layer | Protocol |
|-----------------|-------|----------|
| Business logic error | Python | Full Test-First |
| API contract mismatch | Python | Full Test-First |
| New endpoint needed | Python | Full Test-First |
| Wrong `$('NodeName')` reference | n8n | Contract Check |
| Merge node deadlock (N7) | n8n | Contract Check |
| Webhook not registered (N4) | n8n | Contract Check |

**Rule**: Do NOT call `n8n_update_*` until Python tests pass (for Python changes). For n8n-only changes, `contracts.yaml` serves as the "test".

**Derived from**: N16 (Fault Isolation) + N18 (Four-Tier Testing) + Core Principle #2 (Progressive Evidence).

**See**: [n8n-workflow-development skill](../skills/n8n-workflow-development/) for full protocol checklist.

---

## Derivation Chain

```
Core Principles
├── #2 (Progressive Evidence)
│   └── N18, N20, N25 — evidence strengthening through test tiers
├── #20 (Execution Boundary)
│   └── N20 (MCP Automation) — verify at runtime, not just reading code
└── #23 (Configuration Variation)
    └── N19 (DRY Fixtures) — single source of truth for test data

n8n Testing Derivations
├── N13 (Two-Layer Architecture) → N18 (Four-Tier) — testable logic separation
├── N16 (Fault Isolation) → N25 (Test-First) — classify before debug
└── N18 (Four-Tier Testing)
    ├── N19 (DRY Fixtures) — single source of truth
    ├── N20 (MCP Automation) — automated Tier 4
    └── N25 (Test-First Protocol) — mandatory pytest before n8n push
```

---

## Contract Testing (tests/n8n/contracts.yaml)

Workflow contracts define expected behavior for n8n-only verification:

```yaml
workflows:
  WF-07:
    id: "abc123"
    name: "WF-07 Deliverable Tracker Creation"
    trigger: "Execute Workflow Trigger"
    input_schema:
      required: [project_name, project_folder_id]
    output_schema:
      required: [spreadsheet_url, spreadsheet_id]
    behavior:
      - "Creates spreadsheet in specified folder"
      - "Returns valid spreadsheet URL"
```

**Rule**: Update `contracts.yaml` when n8n behavior changes. Contracts are the "tests" for n8n-only changes.

---

---

## N26: Topological Scope Testing

n8n variables follow **topological scope** (defined by connections), not **lexical scope** (defined by code structure like Python). This fundamental difference requires specialized testing.

**Problem**: Python tests validate code correctness but cannot validate n8n's connection-based data flow:

| Python Scope | n8n Scope |
|--------------|-----------|
| Lexical (code structure) | Topological (connection graph) |
| Any variable in scope | Only from connected upstream nodes |
| `variable_name` | `$json`, `$('Node Name').item.json` |
| Static analysis validates | Requires graph traversal to validate |

**Example Bug**: Slack node references `$json.ids.campaign_id`, but `$json` comes from Google Sheets node (which outputs `{Step, Status, Details}`, not `ids`). Python tests pass because the expression is syntactically valid.

**Solution**: Test the **connection graph**, not just node code:

```python
def test_node_receives_expected_data(workflow_graph):
    """
    For each node that uses $json, verify:
    1. It has an upstream connection
    2. Upstream node outputs the fields being referenced
    """
    for node in workflow_graph.nodes:
        json_refs = extract_json_refs(node.code)  # e.g., ["$json.ids.campaign_id"]
        upstream = workflow_graph.get_upstream(node)
        upstream_output = get_output_schema(upstream)

        for ref in json_refs:
            assert field_exists(ref, upstream_output), (
                f"Node '{node.name}' references '{ref}' but upstream "
                f"'{upstream.name}' doesn't output it"
            )
```

**Rule**: When testing n8n workflows, test the **graph topology** (who connects to whom) and **data contracts** (what flows through connections), not just individual node configuration.

**Derived from**: Core Principle #20 (Execution Boundary) + N18 (Four-Tier Testing).

---

## N27: Connection Contract Validation

Every connection in an n8n workflow is an implicit contract: upstream node's output must satisfy downstream node's input expectations.

**Problem**: Existing tests validate node configuration but not connection contracts:

```
[Step 7] outputs: {ids: {campaign_id, ad_id}}
    ↓ (transformation)
[Format Step 7] outputs: {Step, Status, Details}  ← ids LOST here
    ↓
[Update Sheet] outputs: {Step, Status, Details}
    ↓
[Slack] expects: $json.ids.campaign_id  ← CONTRACT VIOLATION
```

**Solution**: Define and test connection contracts:

```yaml
# tests/n8n/contracts/wf07_connections.yaml
connection_contracts:
  - source: "Update Deliverable Step 7"
    target: "Slack: Meta Ads Complete"
    expected_fields:
      - path: "ids.campaign_id"
        required: true
      - path: "ids.ad_id"
        required: true
```

```python
def validate_connection_contract(source_node, target_node, expected_fields):
    """Validate upstream output ⊇ downstream expectations."""
    source_output = get_node_output_schema(source_node)

    for field_spec in expected_fields:
        if field_spec.required:
            assert field_exists(field_spec.path, source_output), (
                f"Connection contract violation: {target_node.name} expects "
                f"'{field_spec.path}' but {source_node.name} doesn't output it"
            )
```

**Contract Test Types**:

| Test Type | What It Validates | Catches |
|-----------|-------------------|---------|
| Output Schema | Node produces expected fields | Missing output fields |
| Input Expectations | Node's `$json.X` refs exist upstream | Slack N/A bug |
| Data Flow Tracing | Field exists via upstream path | Fields lost in transformation |

**Rule**: For every `$json.field` reference, validate that the immediate upstream node actually outputs that field. Contract: `upstream.output_schema ⊇ downstream.input_expectations`.

**Derived from**: N26 (Topological Scope) + Core Principle #1 (Defensive Programming).

---

## N28: Sentinel Value Detection

Sentinel values (`N/A`, `-`, `null`, `undefined`) in workflow output often indicate **upstream contract violations**, not legitimate data states.

**Problem**: Defensive coding like `value || 'N/A'` prevents crashes but hides contract violations:

```javascript
// This looks like good defensive code:
'Campaign ID: ' + ($json.ids ? $json.ids.campaign_id : 'N/A')

// But in production, N/A means: "contract violated, data was lost"
```

**Solution**: Classify fields as "required" vs "optional" and detect sentinels:

```yaml
# tests/n8n/contracts/wf07_sentinels.yaml
required_fields:
  "Slack: Meta Ads Complete":
    - field: "campaign_id"
      reason: "Step 7 succeeded, so campaign was created"
      sentinels: ["N/A", "-", ""]
    - field: "ad_id"
      reason: "Step 7 succeeded, so ad was created"
      sentinels: ["N/A", "-", ""]

optional_fields:
  "Slack: Brief Complete":
    - field: "completeness_score"
      reason: "May not be calculated for all input types"
```

```python
SENTINEL_VALUES = ["N/A", "n/a", "-", "--", "TBD", "undefined", "null", ""]

def test_no_sentinels_in_required_fields(execution_output, contracts):
    """Sentinel values in required fields indicate upstream bugs."""
    for node_name, fields in contracts["required_fields"].items():
        for field_spec in fields:
            value = get_field_value(execution_output, node_name, field_spec["field"])

            for sentinel in field_spec.get("sentinels", SENTINEL_VALUES):
                assert value != sentinel, (
                    f"Field '{field_spec['field']}' contains sentinel '{sentinel}'.\n"
                    f"Reason this is a bug: {field_spec['reason']}\n"
                    f"Trace upstream to find where data was lost."
                )
```

**Classification Matrix**:

| Field Type | Sentinel Value | Interpretation |
|------------|---------------|----------------|
| **Required** | Present | 🐛 **BUG** - contract violation |
| **Optional** | Present | ✅ Valid - expected fallback |
| **Conditional** | Present | ⚠️ Check condition - may be bug |

**Rule**: When execution output contains sentinel values (`N/A`, `-`, etc.) in required fields, it indicates an upstream contract violation. Trace back through the connection graph to find where data was lost.

**Derived from**: N27 (Connection Contracts) + Core Principle #2 (Progressive Evidence).

---

## Derivation Chain (Updated)

```
Core Principles
├── #1 (Defensive Programming)
│   └── N27 (Connection Contracts) — validate contracts at boundaries
├── #2 (Progressive Evidence)
│   ├── N18, N20, N25 — evidence strengthening through test tiers
│   └── N28 (Sentinel Detection) — sentinel = weak evidence of bug
├── #20 (Execution Boundary)
│   ├── N20 (MCP Automation) — verify at runtime
│   └── N26 (Topological Scope) — n8n scope differs from Python
└── #23 (Configuration Variation)
    └── N19 (DRY Fixtures) — single source of truth

n8n Testing Derivations
├── N26 (Topological Scope)
│   └── N27 (Connection Contracts) — validate graph topology
│       └── N28 (Sentinel Detection) — detect contract violations at runtime
└── N18 (Four-Tier Testing)
    ├── N19 (DRY Fixtures)
    ├── N20 (MCP Automation)
    └── N25 (Test-First Protocol)
```

---

## Related Clusters

- **Core**: [n8n-core-principles.md](n8n-core-principles.md) (N1-N8) - node mechanics affecting tests
- **Deployment**: [n8n-deployment-principles.md](n8n-deployment-principles.md) (N9-N12) - deployment verification
- **Architecture**: [n8n-architecture-principles.md](n8n-architecture-principles.md) (N13-N17) - Two-Layer enables testing
- **Organization**: [n8n-organization-principles.md](n8n-organization-principles.md) (N21-N24) - workflow organization
