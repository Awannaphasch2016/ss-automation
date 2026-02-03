---
name: two-layer-n8n-architecture
description: Design and implement code-first n8n workflows using Two-Layer Architecture pattern. Separates orchestration (n8n) from logic (Python/FastAPI). Uses TDD with Python as ground truth.

# Agent Kernel Protocol (Principle #29)
domain: n8n
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Python tests pass, n8n workflow executes successfully, E2E test validates contract, four-tier testing complete"
entities:
  - workflow
  - endpoint
  - workflow_step
  - test_tier
  - contract
  - fixture
relations:
  - workflow_calls_endpoint
  - endpoint_implements_step
  - test_validates_endpoint
  - workflow_conforms_to_contract
  - fixture_used_by_test
  - test_belongs_to_tier
---

# Two-Layer n8n Architecture

**Focus**: Code-first development with n8n as visual orchestration layer. TDD makes Python the ground truth.

**Source**: Research synthesis from n8n community patterns + ss-automation project learnings (WF-01 through WF-09)

**Parent Principle**: N13 (Orchestration-Logic Separation)

---

## When to Use This Skill

Use two-layer-n8n-architecture when:
- Building new n8n workflows with complex business logic
- Refactoring existing workflows that have >10 nodes
- Need better debugging/testing than n8n Code nodes provide
- Want code-first development with n8n for client visualization

**DO NOT use for:**
- Simple integration workflows (3-5 nodes, no custom logic)
- Workflows using only built-in n8n nodes (no Code nodes needed)
- Quick prototypes that won't go to production

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│             LAYER 2: n8n (Orchestration)                    │
│                                                             │
│  [Webhook] → [HTTP: step1] → [IF] → [HTTP: step2] → [Slack] │
│                               ↓                             │
│                         [HTTP: step2b]                      │
│                                                             │
│  Responsibilities:                                          │
│  ✓ Triggers (webhook, schedule, events)                     │
│  ✓ Routing (IF, Switch, Merge)                              │
│  ✓ Notifications (Slack, email)                             │
│  ✓ Simple transforms (rename fields)                        │
│  ✗ Complex logic (delegate to Layer 1)                      │
└─────────────────────────────────────────────────────────────┘
                         ↓↑ HTTP/JSON
┌─────────────────────────────────────────────────────────────┐
│             LAYER 1: Python/FastAPI (Logic)                 │
│                                                             │
│  /wf02/extract-brief     → extract_brief()                  │
│  /wf03/generate-copy     → generate_copy()                  │
│  /wf04/create-page-spec  → create_page_spec()               │
│                                                             │
│  Responsibilities:                                          │
│  ✓ Business logic                                           │
│  ✓ LLM calls with retry/fallback                            │
│  ✓ Data validation (Pydantic)                               │
│  ✓ Error handling                                           │
│  ✓ Unit tests (pytest)                                      │
└─────────────────────────────────────────────────────────────┘
```

---

## Step-by-Step Implementation

### Step 1: Design the Workflow Steps

Before writing code, map the workflow to discrete steps:

```yaml
# Example: WF-02 (Call → Client Profile)
workflow: WF-02
steps:
  - name: transcribe
    input: { audio_path: string }
    output: { transcript: string }

  - name: extract_brief
    input: { transcript: string }
    output: { brief: object, completeness: float }

  - name: validate_brief
    input: { brief: object }
    output: { valid: boolean, missing_fields: list }

  - name: save_to_drive
    input: { brief: object, folder_id: string }
    output: { file_url: string }
```

### Step 2: Implement Python Endpoints

Create FastAPI endpoints for each step:

```python
# src/fulfillment/api/wf02_endpoints.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()

# --- Input/Output Contracts ---

class TranscribeRequest(BaseModel):
    audio_path: str

class TranscribeResponse(BaseModel):
    transcript: str
    duration_sec: float

class ExtractBriefRequest(BaseModel):
    transcript: str
    client_name: str

class ExtractBriefResponse(BaseModel):
    brief: dict
    completeness: float
    missing_fields: list[str]

# --- Endpoints ---

@app.post("/wf02/transcribe", response_model=TranscribeResponse)
def transcribe(request: TranscribeRequest) -> TranscribeResponse:
    """
    Step 1: Transcribe audio recording.
    Maps to n8n HTTP Request node.
    """
    from src.fulfillment.wf02_extract_brief import transcribe_audio

    result = transcribe_audio(request.audio_path)
    return TranscribeResponse(
        transcript=result.text,
        duration_sec=result.duration
    )

@app.post("/wf02/extract-brief", response_model=ExtractBriefResponse)
def extract_brief(request: ExtractBriefRequest) -> ExtractBriefResponse:
    """
    Step 2: Extract structured brief from transcript.
    Maps to n8n HTTP Request node.
    """
    from src.fulfillment.wf02_extract_brief import extract_structured_brief

    result = extract_structured_brief(
        transcript=request.transcript,
        client_name=request.client_name
    )
    return ExtractBriefResponse(
        brief=result.brief,
        completeness=result.completeness,
        missing_fields=result.missing_fields
    )
```

### Step 3: Write Unit Tests

Test Python logic independently of n8n:

```python
# tests/fulfillment/test_wf02_endpoints.py
import pytest
from fastapi.testclient import TestClient
from src.fulfillment.api.wf02_endpoints import app

client = TestClient(app)

def test_extract_brief_returns_completeness():
    response = client.post("/wf02/extract-brief", json={
        "transcript": "My business is a landscaping company...",
        "client_name": "Test Client"
    })
    assert response.status_code == 200
    data = response.json()
    assert "brief" in data
    assert "completeness" in data
    assert 0 <= data["completeness"] <= 1

def test_extract_brief_identifies_missing_fields():
    response = client.post("/wf02/extract-brief", json={
        "transcript": "Just a short call.",  # Incomplete
        "client_name": "Test Client"
    })
    data = response.json()
    assert len(data["missing_fields"]) > 0
```

### Step 4: Create n8n Workflow

Now create the n8n workflow that calls Python endpoints:

```javascript
// n8n WF-02 workflow structure
[
  {
    "name": "Webhook",
    "type": "n8n-nodes-base.webhook",
    "parameters": {
      "path": "wf02-extract-brief",
      "responseMode": "responseNode"
    }
  },
  {
    "name": "Step 1: Transcribe",
    "type": "n8n-nodes-base.httpRequest",
    "parameters": {
      "method": "POST",
      "url": "{{ $env.API_BASE_URL }}/wf02/transcribe",
      "sendBody": true,
      "specifyBody": "json",
      "jsonBody": "={{ JSON.stringify({ audio_path: $json.audio_path }) }}"
    }
  },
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
  },
  // ... additional steps
]
```

### Step 5: Configure n8n Variables

Set environment-specific API base URL:

```
# n8n Variables (Settings → Variables)
API_BASE_URL = https://api.your-domain.com  # Production
API_BASE_URL = http://localhost:8000         # Development
```

---

## Naming Convention

Maintain semantic connascence between Python and n8n:

| Python Endpoint | n8n Node Name | n8n Workflow |
|-----------------|---------------|--------------|
| `/wf02/transcribe` | Step 1: Transcribe | WF-02 |
| `/wf02/extract-brief` | Step 2: Extract Brief | WF-02 |
| `/wf03/generate-copy` | Generate Copy | WF-03 |
| `/wf04/create-page-spec` | Create Page Spec | WF-04 |

**Convention**: `wf{NN}/{verb}-{noun}` for endpoints, matching workflow ID.

---

## Error Handling

### Python Layer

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

### n8n Layer

Configure error handling on HTTP Request nodes:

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

---

## Testing Strategy

### Layer 1 (Python): Unit Tests

```bash
# Run Python tests independently
pytest tests/fulfillment/test_wf02_endpoints.py -v
```

### Layer 2 (n8n): Integration Tests

1. **Pin sample data** in n8n for reproducible tests
2. **Use staging environment** with test API endpoints
3. **Verify node-by-node** output matches expected

### End-to-End: Contract Tests

```python
# tests/n8n/test_workflow_contracts.py
def test_wf02_contract():
    """Verify n8n workflow output matches Python API contract"""
    # Trigger n8n workflow with test data
    response = trigger_webhook("wf02-extract-brief", {
        "audio_path": "test/fixtures/sample.mp3",
        "client_name": "Test Client"
    })

    # Verify response matches ExtractBriefResponse schema
    assert "brief" in response
    assert "completeness" in response
    assert isinstance(response["missing_fields"], list)
```

---

## Migration Checklist

When refactoring existing n8n-heavy workflow to two-layer:

- [ ] **Inventory**: List all Code nodes in current workflow
- [ ] **Extract**: Move Code node logic to Python functions
- [ ] **Expose**: Create FastAPI endpoints for each function
- [ ] **Test**: Write unit tests for Python logic
- [ ] **Replace**: Swap Code nodes with HTTP Request nodes
- [ ] **Verify**: Run end-to-end tests
- [ ] **Document**: Update workflow description with API dependency

---

## Benefits Summary

| Aspect | n8n-Heavy | Two-Layer |
|--------|-----------|-----------|
| **Debugging** | n8n execution logs only | Python debugger + logs |
| **Testing** | Manual webhook testing | pytest unit tests |
| **Iteration** | Update workflow → activate → test | Run pytest locally |
| **Visibility** | Code hidden in nodes | Code in version control |
| **Reusability** | Duplicate Code nodes | Import Python functions |
| **Client demo** | Complex workflow | Clean orchestration graph |

---

## Fault Isolation Pattern

**Core Insight**: Code tests guarantee logic correctness. When Python tests pass but n8n workflow fails, the fault is definitively in the orchestration layer.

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

### Contract Tests

```python
# tests/fulfillment/test_wf02_contract.py
def test_layer1_logic():
    """L1: Business logic works."""
    result = extract_brief("transcript...")
    assert result.brief is not None

def test_layer1_contract():
    """L1↔L2: Endpoint accepts n8n-like request."""
    response = client.post("/wf02/extract-brief", json={
        "transcript": "...",  # Exact fields n8n sends
        "client_name": "Test"
    })
    assert response.status_code == 200
    assert "brief" in response.json()  # Field n8n expects
```

See **N16: Two-Layer Fault Isolation Pattern** for full details.

---

## TDD for Two-Layer Architecture

**Core Insight**: TDD makes Python code the "ground truth" for business logic, providing versioned, testable contracts with fast CI/CD feedback.

**MANDATORY**: See [Test-First n8n Development Protocol (N25)](../n8n-workflow-development/SKILL.md#methodology-test-first-n8n-development-protocol-n25) for the required workflow. Tests MUST pass before pushing to n8n.

### Why TDD Fits Two-Layer

| Aspect | Traditional n8n | Two-Layer + TDD |
|--------|-----------------|-----------------|
| **Ground truth** | Visual workflow (fragile) | Python tests (versioned) |
| **Contract definition** | Implicit in nodes | Explicit in test cases |
| **Regression detection** | Manual testing | Automated test suite |
| **Debugging** | n8n execution logs (opaque) | Python stack traces (clear) |
| **Refactoring** | Risky (no safety net) | Safe (tests catch breaks) |

### Testing Pyramid for Two-Layer

```
                    ┌───────────────────┐
                    │  E2E (n8n → Python)│  ← Few, slow, catches
                    │  Webhook smoke     │    integration bugs
                    └─────────┬─────────┘
                              │
              ┌───────────────┴───────────────┐
              │  Integration (Python API)      │  ← API contract tests
              │  TestClient, mock externals    │    (what n8n calls)
              └───────────────┬───────────────┘
                              │
      ┌───────────────────────┴───────────────────────┐
      │  Unit Tests (Python logic)                     │  ← TDD lives here
      │  pytest, fast, comprehensive                   │    (ground truth)
      └────────────────────────────────────────────────┘
```

### TDD Coverage vs n8n-Specific Issues

TDD covers Python logic but **cannot** catch n8n-specific issues:

| TDD Covers | TDD Does NOT Cover |
|------------|-------------------|
| ✅ Business logic | ❌ Node reference bugs (`$json`) |
| ✅ Data processing | ❌ Merge/branch semantics (N7) |
| ✅ API contracts | ❌ Webhook registration (N4) |
| ✅ Error handling | ❌ Credential configuration |
| ✅ Edge cases | ❌ n8n Cloud environment quirks (N3) |

**Implication**: TDD + N1-N17 checklist = complete coverage.

### TDD Workflow for Two-Layer

**IMPORTANT**: This workflow is MANDATORY for all n8n changes involving Python logic. Do NOT skip to step 4.

```bash
# 1. Write failing test (define contract)
pytest tests/api/test_wf02.py -v  # FAIL

# 2. Implement Python endpoint
# Edit src/api/wf02_endpoints.py

# 3. Run test again - MUST PASS BEFORE STEP 4
pytest tests/api/test_wf02.py -v  # PASS

# 4. ONLY NOW: Update n8n to call the tested endpoint
# HTTP Request node calls tested endpoint

# 5. Run n8n execution to verify integration
# n8n_test_workflow(...) or live trigger

# 6. Update contracts.yaml if workflow structure changed
# tests/n8n/contracts.yaml
```

**Enforcement**: If step 3 fails, DO NOT proceed to step 4. Fix the Python code first.

### Contract-First Test Pattern

```python
# tests/api/test_wf02_contract.py
"""
Tests define the contract BEFORE implementation.
n8n will call these exact endpoints with these exact schemas.
"""

def test_extract_brief_contract():
    """Contract: n8n sends transcript, expects brief + completeness."""
    response = client.post("/wf02/extract-brief", json={
        "transcript": "My landscaping business...",
        "client_name": "Test Client"
    })

    assert response.status_code == 200
    data = response.json()

    # Contract: These fields MUST exist for n8n workflow
    assert "brief" in data
    assert "completeness" in data
    assert isinstance(data.get("missing_fields"), list)

def test_extract_brief_handles_empty_transcript():
    """Edge case: Empty input should return meaningful error."""
    response = client.post("/wf02/extract-brief", json={
        "transcript": "",
        "client_name": "Test"
    })

    # Contract: 422 with validation error, not 500
    assert response.status_code == 422
```

### References to Testing Principles

This TDD approach implements:

- **#10 Testing Anti-Patterns Awareness**: Test outcomes (API response), not execution. Test sabotage verification (break endpoint, test should fail).
- **#19 Cross-Boundary Contract Testing**: Tests verify n8n → Python boundary (what n8n sends, what it expects back).
- **N16 Two-Layer Fault Isolation**: Python tests passing + n8n failing = orchestration fault (not logic).

See [testing-principles](.claude/principles/testing-principles.md) for test tiers and anti-patterns.

---

## Four-Tier Testing Strategy (N18)

The Two-Layer Architecture enables comprehensive testing through a four-tier pyramid.

### Tier Overview

```
┌─────────────────────────────────────────────────────────┐
│  Tier 4: n8n Node (MCP + pin data)                      │
│  Orchestration correctness, node config, expressions    │
├─────────────────────────────────────────────────────────┤
│  Tier 3: E2E Endpoint (TestClient)                      │
│  HTTP contract, status codes, response schema           │
├─────────────────────────────────────────────────────────┤
│  Tier 2: Composition (pytest)                           │
│  Integration between functions                          │
├─────────────────────────────────────────────────────────┤
│  Tier 1: Unit (pytest)                                  │
│  Pure logic correctness                                 │
└─────────────────────────────────────────────────────────┘
```

### Test Directory Structure

```
tests/
├── fixtures/                    # SINGLE SOURCE OF TRUTH (N19)
│   ├── wf02/
│   │   ├── input.json           # Standard input for WF-02
│   │   └── expected.json        # Expected output
│   └── common/
│       └── valid_client.json    # Shared fixtures
├── conftest.py                  # Fixture loader
├── unit/                        # Tier 1: Single functions
│   └── test_extract_brief.py
├── composition/                 # Tier 2: Functions together
│   └── test_wf02_pipeline.py
├── api/                         # Tier 3: API endpoints
│   └── test_wf02_endpoint.py
└── n8n/                         # Tier 4: n8n workflows
    └── test_wf02_workflow.py
```

### Fixture Loader Pattern (N19)

```python
# tests/conftest.py
import json
from pathlib import Path
from typing import Any

FIXTURES_DIR = Path(__file__).parent / "fixtures"

def load_fixture(path: str) -> Any:
    """Load fixture from single source of truth."""
    return json.loads((FIXTURES_DIR / path).read_text())

@pytest.fixture
def wf02_input():
    return load_fixture("wf02/input.json")

@pytest.fixture
def wf02_expected():
    return load_fixture("wf02/expected.json")
```

### Tier 1: Unit Tests

```python
# tests/unit/test_extract_brief.py
from src.fulfillment.wf02 import extract_structured_brief

def test_extract_brief_from_transcript(wf02_input):
    """Tier 1: Pure function test."""
    result = extract_structured_brief(wf02_input["transcript"])
    assert result.brief is not None
    assert 0 <= result.completeness <= 1
```

### Tier 2: Composition Tests

```python
# tests/composition/test_wf02_pipeline.py
def test_full_pipeline(wf02_input):
    """Tier 2: Multiple functions together."""
    transcript = transcribe_audio(wf02_input["audio_path"])
    brief = extract_structured_brief(transcript)
    validated = validate_brief(brief)

    assert validated.is_valid
    assert brief.completeness > 0.8
```

### Tier 3: E2E Endpoint Tests

```python
# tests/api/test_wf02_endpoint.py
from fastapi.testclient import TestClient

def test_endpoint_contract(client, wf02_input):
    """Tier 3: Full API contract test."""
    response = client.post("/wf02/extract-brief", json=wf02_input)

    assert response.status_code == 200
    data = response.json()
    assert "brief" in data
    assert "completeness" in data
    assert isinstance(data.get("missing_fields"), list)
```

### Tier 4: n8n Workflow Tests (N20)

```python
# tests/n8n/test_wf02_workflow.py
from tests.conftest import load_fixture

def test_wf02_workflow_via_mcp():
    """Tier 4: n8n workflow via MCP automation."""
    # Load same fixture used by other tiers
    input_data = load_fixture("wf02/input.json")
    expected = load_fixture("wf02/expected.json")

    # Trigger workflow via MCP
    result = n8n_test_workflow(
        workflowId="wf02-id",
        data=input_data
    )

    # Inspect execution
    execution = n8n_executions(
        action="get",
        id=result["executionId"],
        mode="full"
    )

    # Verify output matches expected
    output = execution["data"]["resultData"]["lastNodeExecutionData"]
    assert output["brief"] == expected["brief"]
```

### Fault Diagnosis with Four Tiers

| Tier 1 | Tier 2 | Tier 3 | Tier 4 | Fault Location |
|--------|--------|--------|--------|----------------|
| ✅ | ✅ | ✅ | ❌ | n8n orchestration (node config, expressions) |
| ✅ | ✅ | ❌ | - | API contract (routes, middleware, serialization) |
| ✅ | ❌ | - | - | Composition (function interaction, data flow) |
| ❌ | - | - | - | Unit logic (algorithm, edge case) |

**Rule**: Run all four tiers when debugging. The FIRST failing tier identifies fault location.

---

## Related Principles

| Principle | Relationship |
|-----------|--------------|
| N13: Orchestration-Logic Separation | Parent principle |
| N14: Workflow Modularization Threshold | Complementary |
| N15: Long-Running Operation Pattern | For async steps |
| N16: Two-Layer Fault Isolation | Testing/debugging strategy |
| N17: Credential Management Separation | DRY secrets via Python endpoint |
| N18: Four-Tier Testing Strategy | Testing pyramid for Two-Layer |
| N19: DRY Test Fixtures | Single source of truth |
| N20: MCP Testing Automation | Automated Tier 4 |
| N26: Topological Scope Testing | n8n scope differs from Python - test graph topology |
| N27: Connection Contract Validation | Validate upstream output ⊇ downstream expectations |
| N28: Sentinel Value Detection | N/A in required fields = contract violation |
| N4: $json Reference Dangers | Still applies in n8n layer |
| #10: Testing Anti-Patterns | Test outcomes, sabotage verification |
| #19: Cross-Boundary Testing | n8n → Python contract tests |

---

## Quick Start Template

```bash
# 1. Create endpoint structure
mkdir -p src/fulfillment/api
touch src/fulfillment/api/__init__.py
touch src/fulfillment/api/wf02_endpoints.py

# 2. Create test structure
mkdir -p tests/fulfillment
touch tests/fulfillment/test_wf02_endpoints.py

# 3. Run local API server
uvicorn src.fulfillment.api.wf02_endpoints:app --reload --port 8000

# 4. Test endpoint directly
curl -X POST http://localhost:8000/wf02/extract-brief \
  -H "Content-Type: application/json" \
  -d '{"transcript": "...", "client_name": "Test"}'

# 5. Point n8n to local server for development
# Set API_BASE_URL = http://host.docker.internal:8000 (if n8n in Docker)
```
