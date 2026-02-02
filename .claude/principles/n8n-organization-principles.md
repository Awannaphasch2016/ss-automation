# n8n Organization Principles (N21-N24)

**Load when**: Organizing workflows with folders/tags, beautifying for presentations, setting up recovery/checkpoints, understanding API limitations.

**Keywords**: folder, tag, sticky note, beautify, visual, checkpoint, version, rollback, API limitation, addTag

---

## Quick Index

| # | Principle | One-Line Summary |
|---|-----------|------------------|
| N21 | Folders + Tags Organization | Folders for scope, Tags for metadata |
| N22 | Workflow State Checkpointing | Hybrid native + git snapshots for recovery |
| N23 | Visual Organization | Sticky notes + node positioning for client presentations |
| N24 | Tags/Folders API Limitations | MCP addTag silently fails, Folders API not exposed |

---

## N21: Folders + Tags Organization (Dual-Axis Workflow Management)

n8n provides Folders and Tags as complementary organization tools. Using them together enables clear project boundaries AND cross-cutting workflow metadata.

**Problem**: With 10+ workflows across multiple projects, Claude (via MCP) can accidentally mix up unrelated workflows or miss context about what needs attention.

**Solution**: Use Folders for **project scope** and Tags for **workflow state/type**.

### Folders (Project Boundaries)

Folders answer: **"Which project am I working on?"**

```
SS-Automation          <- Main fulfillment pipeline
   ├── WF-01 through WF-10
LinkedIn               <- Separate project
   ├── Research Bot
   └── Auto-Responder
Sandbox                <- Test/experimental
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
| "Fix the fulfillment pipeline" | Look in SS-Automation folder |
| "What's broken?" | Filter by tag `needs-fix` |
| "Don't touch LinkedIn stuff" | Ignore LinkedIn folder |
| "Which are deployed?" | Filter by tag `production` |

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

### Decision Matrix

| Scenario | Use n8n Native | Use Git Snapshot |
|----------|---------------|------------------|
| Just broke something | `rollback` | |
| Debugging yesterday's state | `get` | |
| Pre-refactor backup | implicit | commit message |
| Audit 3 months ago | | git history |
| Team documentation | | PR description |
| Cross-workflow change set | | single commit |

**Rule**: Use n8n native for quick recovery (within session). Use git snapshots for milestones and long-term versioning.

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

| Property | Purpose | Example |
|----------|---------|---------|
| `content` | Markdown description | `## Input\n\nReceives incoming data.` |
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
Trigger/Webhook -> INPUT section
IF/Switch/Merge -> BRANCHING section
HTTP Request    -> API section
Code/Set        -> PROCESSING section
Slack/Email     -> NOTIFICATION section
Final Code/Set  -> OUTPUT section
```

### Layout Pattern

Organize sections left-to-right with sticky notes behind node groups:

```
+-----------------------------------------------------------------------------+
| ## Workflow Name (Yellow - full width overview)                              |
+-----------------------------------------------------------------------------+

+---------------+ +---------------+ +---------------+ +---------------+
| Input         | | Processing    | | API Calls     | | Output        |
| (Green)       | | (Blue)        | | (Purple)      | | (Blue)        |
|               | |               | |               | |               |
| [Trigger]     | | [Code]        | | [HTTP Req]    | | [Final Set]   |
+---------------+ +---------------+ +---------------+ +---------------+
```

**Command**: `/beautify-workflow WF-09`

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

**Workaround**: Use direct API calls via curl.

### Folders API (Not Exposed)

| Feature | n8n UI | Public API | MCP |
|---------|--------|------------|-----|
| Create folders | Yes | Not exposed | No |
| Move to folder | Yes | Not exposed | No |
| List by folder | Yes | Not exposed | No |

**Recommendation**: Manage folders via n8n UI until public API is available.

### API Versions Reference

| Feature | n8n Version | Notes |
|---------|-------------|-------|
| Tags API | v1.29.0+ | Requires two-step process |
| Current Cloud | v2.33.5 | Tags supported, Folders UI-only |
| Folders | v1.85.0+ | UI only, no public API |

**Rule**: Don't use MCP `addTag` operation. Use direct API calls for tags. Use n8n UI for folders.

**Derived from**: Core Principle #2 (Progressive Evidence) - Layer 1 success (operation reported OK) didn't match Layer 4 reality (tag not persisted).

---

## Derivation Chain

```
Core Principles
├── #1 (Defensive Programming)
│   └── N21 (Folders + Tags) — prevent cross-project interference
├── #2 (Progressive Evidence)
│   ├── N22 (Checkpointing) — snapshots are Layer 4 evidence
│   └── N24 (API Limitations) — Layer 1 success != Layer 4 reality
└── #35 (Principle Instantiation)
    └── All organization principles — abstract "organize for clarity" → n8n-specific

n8n Organization Derivations
└── N21 (Folders + Tags)
    ├── N23 (Visual Organization) — extends to workflow-level visual clarity
    └── N24 (API Limitations) — documents MCP/API gaps for tags/folders
```

---

## Related Clusters

- **Core**: [n8n-core-principles.md](n8n-core-principles.md) (N1-N8) - node mechanics
- **Deployment**: [n8n-deployment-principles.md](n8n-deployment-principles.md) (N9-N12) - cloud deployment
- **Architecture**: [n8n-architecture-principles.md](n8n-architecture-principles.md) (N13-N17) - Two-Layer pattern
- **Testing**: [n8n-testing-principles.md](n8n-testing-principles.md) (N18-N20, N25) - verification strategies
