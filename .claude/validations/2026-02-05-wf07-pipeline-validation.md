# Validation Report: WF-07 Pipeline

**Claim**: "WF-07 End-to-End Demo Pipeline executes successfully"
**Type**: behavior (system behavior validation)
**Date**: 2026-02-05

---

## Status: ✅ TRUE

## Evidence Summary

### 1. Unit Tests (70/70 passed)

**Test Files**:
- `tests/n8n/test_wf07_data_flow.py` - 12 tests
- `tests/n8n/test_wf07_node_config.py` - 47 tests
- `tests/n8n/test_wf07_step7_contracts.py` - 11 tests

**Coverage**:
- Client name propagation
- Project slug generation
- Data flow between workflows (WF-07 → WF-06 → WF-06b)
- Google Sheets node configuration (append operation, credentials, document ID)
- Execute Workflow node configuration
- Step 7 Meta Ads content contracts
- Slack notification contracts

### 2. Live Pipeline Execution (SUCCESS)

**Webhook**: `POST http://localhost:5678/webhook/full-pipeline-demo`

**Input**:
```json
{
  "client_name": "Validation Test",
  "client_brief": "A local landscaping company specializing in residential lawn care and garden design services in Austin, Texas."
}
```

**Output** (Layer 4 - Ground Truth):
| Deliverable | Status | Evidence |
|-------------|--------|----------|
| Tracker Sheet | ✅ Created | `https://docs.google.com/spreadsheets/d/10iQwYPD25nwFc9c8M8P34WabHiZPGpi2cg5k7BnObJc/edit` |
| Landing Page | ✅ Deployed | `https://validation-test-7m9njn5ka-anak-wannaphaschaiyongs-projects.vercel.app` |
| Meta Ads | ✅ Created | Campaign ID: `120237713367460727` |
| Archive Folder | ✅ Created | `https://drive.google.com/drive/folders/11vFfq5z8YYsjwtU7uS6CrgAIVJNFrsUd` |

**Pipeline Steps Completed**:
1. ✅ Step 1: Parse Brief
2. ✅ Step 2: Generate Copy Package
3. ✅ Step 3: Generate Page Specification
4. ✅ Step 4: Generate Campaign Package
5. ✅ Step 5: Build Landing Page (via WF-06)
6. ✅ Step 6: Deploy to Vercel (via WF-06b-v3)
7. ✅ Step 7: Create Meta Ads (PAUSED state)
8. ✅ Archive to Google Drive (via WF-09)

---

## Analysis

### Overall Assessment

The WF-07 End-to-End Demo Pipeline is **fully operational**. All 7 steps execute successfully, sub-workflows (WF-05, WF-06b-v3, WF-09) are called correctly, and all external integrations work:

- **Google Sheets**: Tracker created and updated
- **Vercel**: Landing page deployed
- **Meta Ads API**: Campaign created in PAUSED state
- **Google Drive**: Files archived

### Key Findings

1. **Execute Workflow nodes now work**: After fixing the `inputSource: "passthrough"` parameter in WF-06b-v3 and correcting the workflow ID in "Archive to Google Drive" node.

2. **OAuth credentials functional**: Google Sheets and Drive operations work via OAuth (not service account).

3. **Meta Ads in PAUSED state**: Ads are created correctly but require manual review before activation.

### Confidence Level: High

**Reasoning**:
- Layer 1 (Surface): HTTP 200, "success" status ✅
- Layer 2 (Content): All deliverables present in response ✅
- Layer 3 (Observability): n8n execution logs available ✅
- Layer 4 (Ground Truth): External resources verified (Vercel URL accessible, Google Sheet exists, Meta campaign ID valid) ✅

---

## Recommendations

**Status: TRUE** - Pipeline is production-ready for demo use.

### Maintenance Notes

1. **Monitor OAuth tokens**: Google OAuth tokens may expire; refresh handled automatically by n8n.

2. **Meta Ads review**: New campaigns are created PAUSED - manual review required before activation.

3. **Vercel deployments**: Each run creates a new deployment; consider cleanup for old previews.

---

## Test Commands

### Run Unit Tests
```bash
doppler run -- python -m pytest tests/n8n/test_wf07*.py -v
```

### Trigger Pipeline
```bash
curl -X POST "http://localhost:5678/webhook/full-pipeline-demo" \
  -H "Content-Type: application/json" \
  -d '{"client_name": "Test", "client_brief": "Test brief"}'
```

---

## References

**Bug Hunt**: `.claude/bug-hunts/2026-02-04-docker-network-google-sheets-timeout.md`

**Test Files**:
- `tests/n8n/test_wf07_data_flow.py`
- `tests/n8n/test_wf07_node_config.py`
- `tests/n8n/test_wf07_step7_contracts.py`

**Workflows**:
- WF-07: `IbrhotLJLsngcojc` (main pipeline)
- WF-05: `i2K2KSMloHzwt0Nr` (campaign preparation)
- WF-06b-v3: `OrxBEdirGfKuSADY` (Vercel deployment)
- WF-09: `IUE0WfwHt5Y7zeWe` (Google Drive archive)
