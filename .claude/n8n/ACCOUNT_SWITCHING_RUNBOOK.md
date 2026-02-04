# n8n Account Switching Runbook

**Purpose**: Continue WF-07 development when one n8n Cloud account exhausts execution quota.

**Related Linear Issues**: SS-98, SS-99

---

## Quick Reference

| Account | Doppler Config | Status |
|---------|----------------|--------|
| Anak | `dev_anak` or `dev` (default) | Active |
| Claudio | `dev_claudio` | Pending setup |

---

## Prerequisites

Before switching accounts:

1. **Target account exists** with n8n Cloud
2. **API key generated** in target account (Settings → API)
3. **Doppler config updated** with real values (not placeholders)

---

## Step 1: Update Doppler Config

```bash
# Check current config
doppler secrets get N8N_API_URL N8N_API_KEY --project ss-automation --config dev

# Update target account config (e.g., dev_claudio)
doppler secrets set \
  N8N_API_URL="https://TARGET_ACCOUNT.app.n8n.cloud/api/v1" \
  N8N_API_KEY="actual_api_key_here" \
  --project ss-automation --config dev_claudio
```

---

## Step 2: Export Workflows from Source Account

Workflows are already exported to `.claude/n8n/exports/`:

```
.claude/n8n/exports/
├── WF-07_anak.json    # Full pipeline (50 nodes)
└── WF-10_anak.json    # Meta Ads creation (12 nodes)
```

To export manually via MCP:
```bash
# Use n8n MCP to get workflow
mcp__n8n-mcp__n8n_get_workflow --id "s5hY6CdT1G8zhB3K" --mode full
```

---

## Step 3: Import Workflows to Target Account

### Option A: Via n8n UI (Recommended)

1. Go to target account's n8n Cloud dashboard
2. Click "Add workflow" → "Import from File"
3. Upload JSON from `.claude/n8n/exports/`
4. Note the new workflow ID (will be different!)

### Option B: Via MCP (If available)

```bash
# Create workflow in target account
mcp__n8n-mcp__n8n_create_workflow --name "WF-07: End-to-End Demo" --nodes [...] --connections {...}
```

---

## Step 4: Update Workflow Registry

After import, update `.claude/n8n/mappings/workflow_registry.yaml`:

```yaml
workflows:
  WF-07:
    accounts:
      anak: "s5hY6CdT1G8zhB3K"
      claudio: "NEW_ID_HERE"  # <-- Update this
```

---

## Step 5: Re-authorize Credentials (⚠️ CRITICAL)

**Meta Ads OAuth** must be re-authorized in the target account:

1. Go to target n8n account → Credentials
2. Create new "Facebook Graph API" credential
3. Click "Connect" to start OAuth flow
4. Authorize with Meta Business account
5. Update workflow nodes to use new credential ID

**Google Sheets** (if used):
1. Export service account JSON from source
2. Create new credential in target account
3. Paste service account JSON

---

## Step 6: Update MCP Configuration

The n8n MCP server reads `N8N_API_URL` and `N8N_API_KEY` from environment.

### For Claude Code sessions:

Restart Claude Code after changing Doppler config:
```bash
# Terminal 1: Set Doppler config
export DOPPLER_CONFIG=dev_claudio

# Terminal 2: Restart Claude Code
claude --restart
```

Or update MCP server config if using explicit env vars.

---

## Step 7: Verify Account Switch

```bash
# Check MCP connectivity
mcp__n8n-mcp__n8n_health_check

# List workflows (should show target account's workflows)
mcp__n8n-mcp__n8n_list_workflows

# Verify specific workflow exists
mcp__n8n-mcp__n8n_get_workflow --id "NEW_WORKFLOW_ID"
```

---

## Step 8: Update Webhook URLs

Webhook URLs include the account subdomain:

| Workflow | Source URL | Target URL |
|----------|------------|------------|
| WF-07 | `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/wf07-demo` | `https://TARGET.app.n8n.cloud/webhook/wf07-demo` |
| WF-06 | `https://anakwannaphaschaiyong.app.n8n.cloud/webhook/wf06-status` | `https://TARGET.app.n8n.cloud/webhook/wf06-status` |

Update any systems that call these webhooks.

---

## Switching Back

To switch back to the original account:

1. Update Doppler config (or use `dev` default)
2. Restart Claude Code / MCP server
3. Verify with health check

No workflow import needed - original workflows still exist.

---

## Troubleshooting

### MCP returns wrong account's workflows
- Verify `N8N_API_URL` in active Doppler config
- Restart Claude Code to pick up new env vars

### OAuth credential errors
- Meta Ads OAuth is account-specific
- Must re-authorize in each n8n account

### Workflow execution fails
- Check credential IDs in workflow nodes
- Verify credentials exist in target account

### Quota check
- n8n Cloud dashboard shows remaining executions
- Switch accounts before hitting 0 (leave ~500 buffer)

---

## Files Reference

```
.claude/n8n/
├── ACCOUNT_SWITCHING_RUNBOOK.md    # This file
├── exports/
│   ├── WF-07_anak.json             # Full pipeline export
│   └── WF-10_anak.json             # Meta Ads export (TODO)
└── mappings/
    └── workflow_registry.yaml       # Logical name → account ID mapping
```

---

## Related

- **SS-98**: Multi-account workflow strategy documentation
- **SS-99**: Self-hosting alternative (eliminates quota issue)
- **SS-97**: Polling vs Push patterns (reduces execution consumption)
