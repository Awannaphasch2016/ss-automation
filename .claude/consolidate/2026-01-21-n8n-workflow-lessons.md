# n8n Workflow Building: Lessons Learned

**Date**: 2026-01-21
**Session**: LinkedIn Auto-Responder workflow debugging
**Goal**: Distill principles for Agent Kernel evolution

---

## Executive Summary

Building n8n workflows via MCP revealed 5 patterns that generalize beyond n8n to any workflow automation or managed platform integration:

1. **Atomic Platform State** — Delete+create > incremental mutation when caches are opaque
2. **Reference Implementation First** — Diff against working code before consulting docs
3. **Context Boundary Escaping** — Always escape LLM output at format boundaries
4. **Platform State Verification** — "Saved" ≠ "Active" for managed platforms
5. **Production-Shape Test Data** — Real data preserves referential integrity

---

## Failure Modes Encountered

| Failure | Root Cause | What Worked |
|---------|------------|-------------|
| Webhook 404 | n8n Cloud tenant routing | Pin data bypass |
| API key not resolving | n8n Cloud caching | Delete and recreate workflow |
| Extract returns null | Cached execution state | Delete and recreate |
| JSON parse error | LLM output breaks JSON | Wrap in code blocks |
| Chat not found | Fake test data | Real Unipile data |
| Wrong data path | `$json.*` vs `$json.body.*` | Match reference workflow |

---

## Proposed Agent Kernel Evolution

### New Principle: #31 Platform Integration Discipline

**Tier**: 2 (Context-specific)
**Cluster**: Integration

**Sub-principles**:

#### 31a. Atomic Platform State
When platform caches are opaque and cannot be invalidated via API, prefer atomic replacement (delete+create) over incremental mutation for configuration changes.

**Trigger**: API updates succeed but behavior unchanged
**Evidence Layer**: 5 (Platform State) — verify through execution, not API response

#### 31b. Reference Implementation First
When debugging integration failures, find a working reference and diff against it before consulting documentation. Working code > documented behavior.

**Trigger**: Integration returns unexpected data shape
**Example**: Research Bot used `$json.body.*`, Auto-Responder used `$json.*` — diffing would have caught this immediately

#### 31c. Context Boundary Escaping
When embedding dynamic content (especially LLM output) into structured formats (JSON, SQL, HTML), always apply format-appropriate escaping at context boundaries.

**Trigger**: Parse errors with interpolated content
**Example**: LLM JSON response embedded in Slack JSON broke parsing → wrap in markdown code blocks

#### 31d. Production-Shape Test Data
Integration tests should use data with the same shape, relationships, and edge cases as production. Fake IDs fail referential integrity; sanitized real data preserves structural validity.

**Trigger**: Tests pass but production fails (or vice versa)

---

### Principle #2 Refinement: Add Layer 5

Current layers:
- Layer 1 (Surface): Status codes, exit codes
- Layer 2 (Content): Payloads, data structures
- Layer 3 (Observability): Traces, logs
- Layer 4 (Ground truth): Actual state changes

**Add**:
- **Layer 5 (Platform State)**: For managed platforms with opaque caching, verify through execution behavior, not just API response. "Saved" ≠ "Active".

---

### New DSLP Domain: workflow_automation

```yaml
domain_pack:
  name: workflow_automation

  L1_semantic:
    triggers: [webhook, schedule, manual, event]
    transforms: [extract, filter, map, aggregate]
    actions: [http_request, send_message, store_data]
    integrations: [llm, slack, api, database]

  L2_patterns:
    webhook_to_llm_to_action:
      structure: trigger → extract → llm_process → action → log
      common_failures: [data_path_mismatch, json_escaping, credential_resolution]

    human_in_the_loop:
      structure: trigger → llm_draft → notify_human → await_approval → action
      common_failures: [notification_formatting, state_persistence]

  L3_backends: [n8n, zapier, make, temporal]
```

---

### Command Proposal: /workflow

Domain-specialized command for workflow automation:

```yaml
command:
  name: workflow
  base: design
  domain: workflow_automation

  modes:
    create: Generate workflow from intent
    debug: Trace execution failures using platform-specific MCP
    migrate: Port workflows between platforms
```

---

## Meta-Observations

### On Debugging Strategy

The session revealed a debugging anti-pattern: **incremental fix attempts** when the platform's state model is opaque. Multiple attempts to update via API all "succeeded" but the execution engine used cached state.

**Better strategy**: When first fix attempt fails unexpectedly, immediately suspect platform caching and try atomic replacement.

### On Evidence Layers

Existing Principle #2 stops at Layer 4 (ground truth). But managed platforms introduce a gap: the platform's internal state is invisible. API says "updated" (Layer 1), workflow JSON is correct (Layer 2), but execution uses old config.

This suggests Layer 5 specifically for managed platform verification through behavioral observation.

### On LLM Integration

LLM output is inherently unstructured even when prompted for JSON. Treating it as "trusted structured data" causes cascading parse failures. The principle should be: **LLM output is untrusted input** requiring validation and escaping at every boundary.

---

## Action Items

1. [ ] Add Principle #31 to `.claude/principles/integration-principles.md`
2. [ ] Update Principle #2 with Layer 5 in `CLAUDE.md`
3. [ ] Create `.claude/domain_packs/workflow_automation/` skeleton
4. [ ] Create `/workflow` command in `.claude/commands/workflow.md`
5. [ ] Add n8n-specific patterns to skill: `.claude/skills/n8n-workflow/`

---

## Session Statistics

- **Executions analyzed**: 6 (193, 199, 200, 201, 203, 206)
- **Workflows created**: 2 (Research Bot, Auto-Responder)
- **Workflows deleted**: 1 (GrVnB29PLCbKEPlq)
- **API calls**: ~50+ via MCP
- **Time to convergence**: Required delete+recreate after 4+ update attempts
