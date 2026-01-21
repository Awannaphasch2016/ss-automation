# Research: Linear → GitHub → Claude Automation Pipeline

**Date**: 2026-01-22
**Status**: Research Complete
**Objective**: Design a workflow where team ideas in Linear trigger Claude to create PRDs, with human review, then automated implementation.

---

## Executive Summary

This research explores how to implement an end-to-end automation pipeline:

```
Team Idea (Linear) → PRD Generation (Claude) → Human Review → Implementation (Claude) → PR Merge → Cleanup
```

**Key Finding**: This is achievable using existing tools with minimal custom code. The critical integration points are:

1. **Linear → GitHub bridge**: Linear webhook → n8n/Pipedream → GitHub `repository_dispatch`
2. **Claude automation**: Official `anthropics/claude-code-action` handles PRD creation and implementation
3. **Human-in-the-loop**: GitHub Issue-based approval workflow (works on free GitHub plans)

---

## Research Findings

### 1. Linear Webhook Capabilities

**Source**: [Linear Developers - Webhooks](https://linear.app/developers/webhooks)

| Capability | Details |
|------------|---------|
| Trigger events | Issue created, updated, deleted; Comment added; State changes |
| Payload | Full issue data including title, description, labels, state |
| Retry policy | 3 retries with backoff (1 min, 1 hour, 6 hours) |
| Requirements | HTTPS endpoint, respond with HTTP 200 within 5 seconds |
| Setup | Requires admin permissions |

**Key webhook payload for issue creation**:
```json
{
  "action": "create",
  "type": "Issue",
  "data": {
    "id": "abc123",
    "title": "Feature: Add dark mode",
    "description": "Users should be able to toggle dark mode...",
    "state": { "name": "Backlog" },
    "labels": [{ "name": "feature" }],
    "team": { "key": "SS" }
  }
}
```

### 2. GitHub Actions Trigger Methods

**Sources**:
- [GitHub - repository_dispatch](https://www.anantacloud.com/post/github-repository-dispatch-event-for-custom-triggers)
- [How to trigger GitHub Actions with webhooks](https://www.howtogeek.com/devops/how-to-trigger-github-actions-remotely-using-webhooks/)

| Method | Use Case | Limitations |
|--------|----------|-------------|
| `repository_dispatch` | External webhook trigger | Only triggers default branch |
| `workflow_dispatch` | Manual UI trigger with inputs | Requires GitHub UI or API |
| `issue_comment` | @claude mention in comments | Requires issue to exist first |
| `issues: opened` | When GitHub issue created | Native GitHub only |

**repository_dispatch setup**:
```yaml
on:
  repository_dispatch:
    types: [linear-idea-created]

jobs:
  create-prd:
    runs-on: ubuntu-latest
    steps:
      - name: Extract Linear data
        run: |
          echo "Issue: ${{ github.event.client_payload.title }}"
          echo "Description: ${{ github.event.client_payload.description }}"
```

**API call to trigger**:
```bash
curl -X POST \
  -H "Authorization: token $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github.v3+json" \
  https://api.github.com/repos/OWNER/REPO/dispatches \
  -d '{"event_type": "linear-idea-created", "client_payload": {...}}'
```

### 3. Claude Code GitHub Action

**Sources**:
- [Official Action](https://github.com/anthropics/claude-code-action)
- [Claude Code Docs](https://code.claude.com/docs/en/github-actions)

| Feature | Details |
|---------|---------|
| Trigger | @claude mention, issue assignment, explicit prompts |
| Capabilities | Answer questions, review code, implement features, create PRs |
| Mode detection | Automatic (interactive vs automation) |
| Branch handling | Creates PRs with isolated changes |
| Configuration | CLAUDE.md for project standards |

**Key capabilities for our workflow**:

1. **Issue-to-Implementation**:
   > "A product manager can create a new issue laying out a feature request. Then, a developer can just comment `@claude implement this` on the issue. Claude will read the request, scan the codebase for context, write the necessary code, and then open a new pull request for a human to review."

2. **Parallel Feature Development**:
   > "If you have 20 GitHub Issues, you can mention @Claude on each of them and have 20 Claude agents get to work adding 20 features to your app, each in an isolated environment."

3. **Custom Prompts**:
   ```yaml
   - uses: anthropics/claude-code-action@v1
     with:
       prompt: "Convert this idea into a detailed PRD with acceptance criteria"
       claude_args: "--max-turns 10"
   ```

### 4. Human-in-the-Loop Patterns

**Sources**:
- [Manual Approval Action](https://github.com/trstringer/manual-approval)
- [GitHub Environments](https://devops.silvanasblog.com/blog/github-action-deployment-gates/)

| Approach | Pros | Cons |
|----------|------|------|
| **GitHub Environments** | Native, clean UI | Requires paid plan for private repos |
| **Issue-based approval** | Works on free plans, flexible | More setup, polling-based |
| **PR review** | Familiar flow, built-in | Requires PR to exist |

**Issue-based approval (works on free GitHub)**:

```yaml
- name: Wait for PRD approval
  uses: trstringer/manual-approval@v1
  with:
    secret: ${{ secrets.GITHUB_TOKEN }}
    approvers: dev-team
    issue-title: "PRD Review: ${{ github.event.client_payload.title }}"
    issue-body: |
      ## PRD Ready for Review

      **Linear Issue**: ${{ github.event.client_payload.linear_url }}

      Please review the PRD in `.claude/specs/${{ env.SPEC_SLUG }}/`

      **To approve**: Comment `approved` or `LGTM`
      **To reject**: Comment `denied`
```

### 5. Bridge Solutions (Linear → GitHub)

**Sources**:
- [n8n - GitHub and Linear integration](https://n8n.io/integrations/github/and/linear/)
- [Pipedream - Linear integrations](https://pipedream.com/apps/linear-app/integrations/http)

| Solution | Pros | Cons |
|----------|------|------|
| **n8n** | Self-hosted, free, visual | Polling-based triggers |
| **Pipedream** | Instant triggers, free tier | Hosted, limited runs |
| **Zapier** | Easy, reliable | Paid, limited customization |
| **Custom Lambda/Cloudflare Worker** | Full control | More code to maintain |

**Recommended: Pipedream** (instant triggers, generous free tier, code flexibility)

```javascript
// Pipedream workflow: Linear webhook → GitHub dispatch
export default defineComponent({
  async run({ steps, $ }) {
    const linearEvent = steps.trigger.event;

    if (linearEvent.action === "create" && linearEvent.type === "Issue") {
      await $.http.request({
        method: "POST",
        url: `https://api.github.com/repos/${process.env.GITHUB_REPO}/dispatches`,
        headers: {
          "Authorization": `token ${process.env.GITHUB_TOKEN}`,
          "Accept": "application/vnd.github.v3+json"
        },
        data: {
          event_type: "linear-idea-created",
          client_payload: {
            linear_id: linearEvent.data.id,
            title: linearEvent.data.title,
            description: linearEvent.data.description,
            linear_url: linearEvent.data.url
          }
        }
      });
    }
  }
});
```

---

## Proposed Architecture

### Complete Workflow Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 1: IDEA CAPTURE                                                           │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Team member creates Linear issue with idea
     │  Labels: "idea" or specific trigger label
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Linear Webhook (Issue Created)                                                  │
│  - Fires when issue created with trigger label                                   │
│  - Payload includes: title, description, labels, creator                         │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Webhook POST to Pipedream
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 2: BRIDGE (Pipedream Workflow)                                            │
│  - Receive Linear webhook                                                        │
│  - Validate: has "idea" label? is new issue?                                     │
│  - Transform payload for GitHub                                                  │
│  - Call GitHub API: repository_dispatch                                          │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  GitHub API: POST /repos/{owner}/{repo}/dispatches
     │  event_type: "linear-idea-created"
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 3: PRD GENERATION (GitHub Actions Workflow #1)                            │
│  Trigger: repository_dispatch [linear-idea-created]                              │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 1: Create GitHub Issue from Linear idea
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  GitHub Issue Created                                                            │
│  Title: "[PRD] {Linear Issue Title}"                                             │
│  Body: Linear description + link                                                 │
│  Labels: ["prd-draft", "awaiting-claude"]                                        │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 2: Claude generates PRD
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Claude Code Action                                                              │
│  - prompt: "Convert this idea into a detailed PRD..."                            │
│  - Creates: .claude/specs/{slug}/spec.yaml, invariants.md, acceptance.md         │
│  - Creates PR with PRD files                                                     │
│  - Comments on GitHub issue with PRD link                                        │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 3: Request human review
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 4: HUMAN-IN-THE-LOOP (PRD Review)                                         │
│  - Update Linear issue: state → "PRD Review"                                     │
│  - Notify dev team (Slack/Discord/Email via Linear)                              │
│  - Create approval request issue OR use PR review                                │
│  - WAIT for: "approved" comment or PR approval                                   │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Developer reviews PRD, comments "approved" or requests changes
     │  If changes requested → Claude revises → loop back
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PRD Approved (via comment or PR merge)                                          │
│  - Merge PRD PR to main                                                          │
│  - Update GitHub issue labels: ["prd-approved", "ready-for-implementation"]      │
│  - Update Linear issue: state → "Ready for Dev"                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Trigger: issue labeled "ready-for-implementation"
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 5: IMPLEMENTATION (GitHub Actions Workflow #2)                            │
│  Trigger: issues.labeled [ready-for-implementation]                              │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 1: Create feature branch
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Feature Branch: claude/{slug}                                                   │
│  - Checkout from main                                                            │
│  - Load PRD from .claude/specs/{slug}/                                           │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 2: Claude implements feature
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Claude Code Action                                                              │
│  - prompt: "Implement the feature according to the PRD in .claude/specs/{slug}"  │
│  - Reads: spec.yaml, invariants.md, acceptance.md                                │
│  - Implements: code changes, tests                                               │
│  - Creates: PR from claude/{slug} → main                                         │
│  - Updates: GitHub issue with PR link                                            │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Job 3: Update tracking
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  Implementation PR Created                                                       │
│  - PR title: "feat: {feature name}"                                              │
│  - PR body: references GitHub issue, Linear issue, PRD                           │
│  - Labels: ["claude-implementation", "needs-review"]                             │
│  - Update Linear: state → "In Review"                                            │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  Human reviews implementation PR
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 6: HUMAN-IN-THE-LOOP (Code Review)                                        │
│  - Standard PR review process                                                    │
│  - If changes requested → @claude fix requested changes                          │
│  - If approved → merge PR                                                        │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     │  PR merged
     ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE 7: CLEANUP (GitHub Actions Workflow #3)                                   │
│  Trigger: pull_request.merged                                                    │
│  Condition: branch starts with "claude/"                                         │
└─────────────────────────────────────────────────────────────────────────────────┘
     │
     ├── Delete feature branch (claude/{slug})
     ├── Close GitHub issue
     ├── Update Linear: state → "Done"
     └── Post completion summary to Linear issue
```

---

## Integration Challenges & Solutions

### Challenge 1: Linear ↔ GitHub Bidirectional Sync

**Problem**: Need to keep Linear and GitHub in sync without creating loops.

**Solution**:
- Use **one-way triggers with state checks**
- Linear → GitHub: Only trigger on specific labels ("idea", "needs-prd")
- GitHub → Linear: Update Linear via API, don't create new issues
- Add metadata to prevent re-processing (e.g., `[synced]` in description)

```yaml
# In Pipedream, check for sync marker
if (linearEvent.data.description?.includes("[github-synced]")) {
  return; // Skip - already processed
}
```

### Challenge 2: Human Approval Without Paid GitHub Plan

**Problem**: GitHub Environments with protection rules require paid plans for private repos.

**Solution**: Use issue-based approval with [trstringer/manual-approval](https://github.com/trstringer/manual-approval)

```yaml
- name: Wait for PRD approval
  uses: trstringer/manual-approval@v1
  with:
    secret: ${{ secrets.GITHUB_TOKEN }}
    approvers: your-team-members
    minimum-approvals: 1
    issue-title: "Approve PRD: ${{ env.FEATURE_NAME }}"
```

**Alternative**: Use PR review process
- PRD goes into a PR
- Approval = PR approval
- Changes requested = PR changes requested
- Claude can respond to review comments

### Challenge 3: Branch Isolation and Cleanup

**Problem**: Multiple Claude agents working simultaneously could conflict.

**Solution**:
- **Unique branch names**: `claude/{linear-issue-id}/{slug}`
- **Automatic cleanup on merge**:

```yaml
on:
  pull_request:
    types: [closed]

jobs:
  cleanup:
    if: github.event.pull_request.merged && startsWith(github.head_ref, 'claude/')
    runs-on: ubuntu-latest
    steps:
      - name: Delete branch
        run: git push origin --delete ${{ github.head_ref }}
```

### Challenge 4: Claude Context for PRD Generation

**Problem**: Claude needs enough context to generate useful PRDs.

**Solution**:
- Create a **PRD template** in `CLAUDE.md` or `.claude/templates/prd.md`
- Include project context, coding standards, architecture overview
- Use structured prompts with clear sections

```markdown
# PRD Template for Claude

When generating a PRD, include:
1. **Overview**: What problem does this solve?
2. **User Stories**: As a [user], I want [action] so that [benefit]
3. **Acceptance Criteria**: Testable conditions for "done"
4. **Technical Approach**: High-level implementation strategy
5. **Dependencies**: What must exist before this can be built?
6. **Out of Scope**: What this feature explicitly does NOT include
```

### Challenge 5: Handling PRD Revisions

**Problem**: Dev team might request changes to PRD before approval.

**Solution**: Loop-back mechanism

```yaml
on:
  issue_comment:
    types: [created]

jobs:
  handle-revision-request:
    if: contains(github.event.comment.body, '@claude revise')
    runs-on: ubuntu-latest
    steps:
      - uses: anthropics/claude-code-action@v1
        with:
          prompt: |
            The reviewer requested changes to the PRD.
            Feedback: ${{ github.event.comment.body }}
            Please update the PRD addressing this feedback.
```

---

## Implementation Options

### Option A: Full Automation (Recommended)

**Components**:
1. Pipedream (Free tier) - Linear → GitHub bridge
2. GitHub Actions - All workflow orchestration
3. Claude Code Action - PRD generation and implementation
4. Linear API - State updates

**Complexity**: Medium
**Cost**: ~$0 (within free tiers)
**Maintenance**: Low

### Option B: n8n Self-Hosted

**Components**:
1. n8n (self-hosted) - All orchestration
2. GitHub Actions - Only for Claude execution
3. Linear API - Direct integration

**Complexity**: Higher (need to host n8n)
**Cost**: Server costs only
**Maintenance**: Medium (n8n updates)

### Option C: Minimal MVP

**Components**:
1. Linear webhook → simple Lambda function
2. GitHub Actions - Claude for implementation only
3. PRD created manually, implementation automated

**Complexity**: Low
**Cost**: ~$0
**Maintenance**: Low

---

## Recommended Implementation Plan

### Phase 1: MVP (1-2 days)
1. Set up Pipedream account, create Linear webhook receiver
2. Create GitHub workflow for `repository_dispatch`
3. Configure Claude Code Action for basic PRD generation
4. Test end-to-end with simple idea

### Phase 2: Human-in-the-Loop (1 day)
1. Add manual approval step using issue-based approval
2. Configure Linear state updates via API
3. Add Slack/Discord notifications (optional)

### Phase 3: Implementation Automation (1-2 days)
1. Create implementation workflow triggered by label
2. Configure branch creation and PR automation
3. Add cleanup workflow for merged PRs

### Phase 4: Polish (ongoing)
1. Create PRD templates in CLAUDE.md
2. Add revision handling
3. Improve prompts based on output quality
4. Add metrics/logging

---

## Required Secrets & Permissions

| Secret | Where | Purpose |
|--------|-------|---------|
| `ANTHROPIC_API_KEY` | GitHub Secrets | Claude API access |
| `GITHUB_TOKEN` | Auto-provided | GitHub API (limited) |
| `GH_PAT` | GitHub Secrets | GitHub API (full, for dispatch) |
| `LINEAR_API_KEY` | Pipedream | Update Linear issues |

| Permission | Service | Scope |
|------------|---------|-------|
| Repository admin | GitHub | Install Claude app, manage secrets |
| Webhook admin | Linear | Create webhooks |
| API key | Linear | Update issues, comments |

---

## Sources

- [Linear Webhooks Documentation](https://linear.app/developers/webhooks)
- [GitHub repository_dispatch](https://www.anantacloud.com/post/github-repository-dispatch-event-for-custom-triggers)
- [Claude Code GitHub Action](https://github.com/anthropics/claude-code-action)
- [Claude Code Docs - GitHub Actions](https://code.claude.com/docs/en/github-actions)
- [Manual Approval Action](https://github.com/trstringer/manual-approval)
- [n8n GitHub + Linear Integration](https://n8n.io/integrations/github/and/linear/)
- [Pipedream Linear Integration](https://pipedream.com/apps/linear-app/integrations/http)
- [GitHub Environments Protection Rules](https://devops.silvanasblog.com/blog/github-action-deployment-gates/)
- [Combining Claude Code with GitHub Actions](https://www.aiengineering.report/p/combining-claude-code-with-github)
