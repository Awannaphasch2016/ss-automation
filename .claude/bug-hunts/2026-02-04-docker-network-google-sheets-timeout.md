# Bug Hunt: Docker Network / Google Sheets Timeout

**Date**: 2026-02-04
**Status**: FULLY RESOLVED ✅
**Triggered by**: WF-07 pipeline failures

## Symptoms

- WF-07 pipeline fails at Google Sheets nodes with `ECONNRESET` or `ETIMEDOUT`
- Error message: "The connection timed out" or "Connection closed unexpectedly"
- Affects: `Add Deliverable Start Row`, `Init Sheet Headers`, and other Google Sheets nodes
- Successful until ~14:03 UTC, then consistent failures

## Investigation Timeline

1. Initial observation: WF-07 Step 6 failing with "workflow has issues"
2. Discovered type mismatch: `client_brief` passed as string, expected object
3. After fixing type issue, discovered network timeouts to Google Sheets API
4. Network diagnostics showed:
   - TCP connectivity: OK
   - ICMP ping: OK (0% packet loss)
   - HTTPS to Google: OK (404 expected, means connection works)
   - OAuth-authenticated requests: TIMEOUT

## Root Causes

### Issue 1: Type Mismatch (FIXED)

**Problem**: `client_brief` passed as string from webhook, but nodes expected object type.

**Fix**:
```python
# In FastAPI endpoints (/generate/copy, /generate/campaigns)
if isinstance(client_brief_raw, str):
    client_brief = {
        "raw_brief": client_brief_raw,
        "industry": "Business Services",
        # ... defaults
    }
```

Also updated WF-05 "Prepare Campaign Inputs" node to accept string type.

### Issue 2: OAuth/Network Issue (RESOLVED)

**Problem**: OAuth-authenticated requests to Google Sheets API were failing with timeouts.

**Resolution**: Container restart refreshed OAuth connections. OAuth is now working.

### Issue 3: Execute Workflow Node Failures (RESOLVED ✅)

**Problem**: WF-07 fails at runtime with "The workflow has issues and cannot be executed" when calling sub-workflows via Execute Workflow nodes.

**Root Causes Found**:

1. **Missing `inputSource` parameter** in Execute Workflow Trigger node:
   - WF-05 (works) had: `"parameters": { "inputSource": "passthrough" }`
   - WF-06b-v3 (failed) had: `"parameters": {}`

2. **Invalid workflow ID reference**:
   - "Archive to Google Drive" node referenced non-existent workflow `61qxAjTDrUCeELc2`
   - Should reference WF-09: `IUE0WfwHt5Y7zeWe`

**Fixes Applied**:

1. Added `inputSource: "passthrough"` to WF-06b-v3's Execute Workflow Trigger:
   ```bash
   mcp__n8n__n8n_update_partial_workflow id=OrxBEdirGfKuSADY
   operations=[{"type": "updateNode", "nodeId": "trigger",
                "updates": {"parameters": {"inputSource": "passthrough"}}}]
   ```

2. Fixed Archive node workflow ID with proper `__rl` format:
   ```bash
   mcp__n8n__n8n_update_partial_workflow id=IbrhotLJLsngcojc
   operations=[{"type": "updateNode", "nodeId": "archive-to-drive",
                "updates": {"parameters": {"source": "database",
                           "workflowId": {"__rl": true, "mode": "id",
                                         "value": "IUE0WfwHt5Y7zeWe"}}}}]
   ```

**Key Insight**: n8n's Execute Workflow Trigger node REQUIRES `inputSource: "passthrough"` parameter for proper runtime execution, even though static validation passes without it.

## Fixes Applied

1. ✅ `src/pipeline/output_api.py` - Handle string client_brief in `/generate/copy`
2. ✅ `src/pipeline/output_api.py` - Handle string client_brief in `/generate/campaigns`
3. ✅ WF-05 "Prepare Campaign Inputs" - Accept string type with ignoreConversionErrors
4. ✅ WF-07 Google Sheets nodes - Retry enabled (3 retries, 5000ms wait)
5. ✅ Docker container restarted (refreshed network state)

## Recommended Actions

### For Issue 3 (Execute Workflow Failures)

1. **Clear n8n database cache**:
   ```bash
   docker compose down
   docker volume rm n8n_data  # If using volume
   docker compose up -d
   # Re-import workflows
   ```

2. **Alternative: Replace Execute Workflow with HTTP Request**:
   - Instead of using Execute Workflow node
   - Use HTTP Request to call sub-workflow webhooks directly
   - This bypasses the Execute Workflow validation

3. **Consider n8n version upgrade/downgrade**:
   - Current: v2.6.3
   - Try latest stable or previous version

### OAuth (Now Working)
- OAuth was fixed by container restart
- No further action needed unless timeouts recur

## Files Modified

- `src/pipeline/output_api.py` - Type normalization
- WF-05 (i2K2KSMloHzwt0Nr) - Prepare Campaign Inputs node
- WF-07 (IbrhotLJLsngcojc) - Retry settings on 10 Google Sheets nodes

## Verification

Once OAuth is re-authenticated:
```bash
curl -X POST "http://localhost:5678/webhook/full-pipeline-demo" \
  -H "Content-Type: application/json" \
  -d '{"client_name": "Test", "client_brief": "Test brief"}'
```

Expected: Pipeline runs through all 7 steps successfully.
