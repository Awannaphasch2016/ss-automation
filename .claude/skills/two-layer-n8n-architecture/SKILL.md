---
name: two-layer-n8n-architecture
description: Design and implement code-first n8n workflows using Two-Layer Architecture pattern. Separates orchestration (n8n) from logic (Python/FastAPI).
---

# Two-Layer n8n Architecture

**Focus**: Code-first development with n8n as visual orchestration layer

**Source**: Research synthesis from n8n community patterns + ss-automation project learnings (WF-01 through WF-07)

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

## Related Principles

| Principle | Relationship |
|-----------|--------------|
| N13: Orchestration-Logic Separation | Parent principle |
| N14: Workflow Modularization Threshold | Complementary |
| N15: Long-Running Operation Pattern | For async steps |
| N4: $json Reference Dangers | Still applies in n8n layer |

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
