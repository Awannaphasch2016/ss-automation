---
title: Generated Google Sheet title is 'Untitled spreadsheet'
bug_type: data-corruption
date: 2026-02-05
status: root_cause_found
confidence: High
---

# Bug Hunt Report: Google Sheet Untitled Spreadsheet

## Symptom

**Description**: Google Sheet created by WF-07 "Create Deliverable Tracker" node has title "Untitled spreadsheet" instead of expected "Deliverable Tracker - {ClientName} - {Date}"

**First occurrence**: Execution 363 (2026-02-05T16:19:21)

**Affected scope**: All WF-07 pipeline executions

**Impact**: Medium - Tracker sheets are created but unnamed, making them hard to identify

---

## Investigation Summary

**Bug type**: data-corruption (incorrect data in title field)

**Status**: Root cause found and fixed

---

## Evidence Gathered

### Execution 363 Data

**Demo Start Webhook output**:
```json
{
  "body": {
    "client_name": "GreenLeaf Landscaping",
    ...
  }
}
```

**Slack: Pipeline Started output**:
```json
{
  "data": "ok"
}
```
↑ **Problem**: Slack API returns `{"data": "ok"}`, NOT the original webhook data

**Create Deliverable Tracker** tried to read `$json.body.client_name` but received `$json = {"data": "ok"}` from Slack node, so `$json.body` was `undefined`.

### Code Reference

- Node: `Create Deliverable Tracker` (id: `create-tracker`)
- Original expression: `={{ 'Deliverable Tracker - ' + ($json.body.client_name || 'Demo Client') + ' - ' + new Date().toISOString().split('T')[0] }}`
- Problem: `$json.body` is undefined (not just `client_name`), so the entire expression fails

---

## Root Cause

**Identified cause**: n8n data flow breaks when HTTP Request node (Slack webhook) returns its own response instead of passing through input data. The "Create Deliverable Tracker" node reads from the previous node's output (`$json`), which is Slack's `{"data": "ok"}` response, not the original webhook data.

**Confidence**: High (verified with execution data)

**Supporting evidence**:
1. Slack node output: `{"data": "ok"}` - no `body` property
2. Create Deliverable Tracker expects `$json.body.client_name`
3. JavaScript expression `($json.body.client_name || 'Demo Client')` fails silently when `$json.body` is undefined
4. n8n Google Sheets node creates spreadsheet with empty/undefined title, resulting in "Untitled spreadsheet"

**Why this causes the symptom**: When `$json.body` is undefined, accessing `.client_name` throws an error in the expression evaluation, causing n8n to use an empty/default value for the title parameter.

---

## Reproduction Steps

1. Trigger WF-07 webhook with `{"client_name": "TestClient", "mock": true}`
2. Slack node posts to Slack and returns `{"data": "ok"}`
3. Create Deliverable Tracker node evaluates `$json.body.client_name`
4. Since `$json.body` is undefined, expression fails
5. Google Sheet is created with "Untitled spreadsheet"

**Expected behavior**: Sheet created with "Deliverable Tracker - TestClient - 2026-02-05"

**Actual behavior**: Sheet created with "Untitled spreadsheet"

---

## Fix Applied

**Fix**: Reference the webhook node directly instead of relying on data passing through intermediate nodes.

**Before**:
```javascript
={{ 'Deliverable Tracker - ' + ($json.body.client_name || 'Demo Client') + ' - ' + new Date().toISOString().split('T')[0] }}
```

**After**:
```javascript
={{ 'Deliverable Tracker - ' + $('Demo Start Webhook').item.json.body.client_name + ' - ' + new Date().toISOString().split('T')[0] }}
```

**Applied via**: `mcp__n8n__n8n_update_partial_workflow` with `updateNode` operation on `create-tracker`

---

## Verification

**Execution 367** (after fix):
```json
{
  "properties": {
    "title": "Deliverable Tracker - BugFixTest - 2026-02-05"
  }
}
```

✅ Fix confirmed working

---

## Lessons Learned

1. **n8n HTTP Request nodes return their own response**, not the input data. Always reference the original source node directly for critical data.

2. **JavaScript OR fallback (`||`) doesn't work when parent object is undefined**. `$json.body.client_name || 'default'` fails if `$json.body` is undefined, not just if `client_name` is undefined.

3. **Use explicit node references** like `$('NodeName').item.json.path` instead of `$json.path` when data must survive intermediate HTTP nodes.

---

## Investigation Trail

**What was checked**:
- Execution 363 node-by-node data flow
- Create Deliverable Tracker node parameters
- Slack: Pipeline Started node output

**What was ruled out**:
- Google Sheets API issue (API worked correctly, just received empty title)
- OAuth credential issue (authentication was fine)

**Tools used**:
- mcp__n8n__n8n_executions (get execution details)
- mcp__n8n__n8n_get_workflow (check node parameters)
- mcp__n8n__n8n_update_partial_workflow (apply fix)
