# Linear → GitHub → Claude Pipeline: Complete Testing Guide

## Overview

This guide provides step-by-step instructions for testing the automation pipeline that converts Linear ideas into PRDs and implementations.

**Repository**: https://github.com/Awannaphasch2016/ss-automation

**Current Status**:
- ✅ GitHub repository created (private)
- ✅ All workflows implemented and pushed
- ✅ Pipeline labels created
- ⏳ API key needs to be configured

---

## Prerequisites Checklist

Before testing, verify:

- [x] GitHub repository exists and is accessible
- [x] Git remote configured and code pushed
- [x] GitHub CLI (`gh`) installed and authenticated
- [x] All 6 pipeline labels created
- [ ] `OPENROUTER_API_KEY` secret configured
- [ ] Linear workspace access (for full integration testing)

---

## Quick Start

### Set API Key

**Option 1: Use the provided script**
```bash
./scripts/setup_github_secret.sh
```

**Option 2: Use GitHub CLI**
```bash
# You'll be prompted to enter the key
gh secret set OPENROUTER_API_KEY --repo Awannaphasch2016/ss-automation
```

**Option 3: Use GitHub UI**
1. Go to: https://github.com/Awannaphasch2016/ss-automation/settings/secrets/actions
2. Click "New repository secret"
3. Name: `OPENROUTER_API_KEY`
4. Value: Your OpenRouter API key

### Verify Setup

```bash
# Check secret is set
gh secret list --repo Awannaphasch2016/ss-automation

# Should show:
# OPENROUTER_API_KEY  Updated YYYY-MM-DD

# Check labels exist
gh label list --repo Awannaphasch2016/ss-automation | grep -E "prd-|from-linear|awaiting-claude|implementation"

# Should show all 6 labels
```

---

## Testing Phases

### Phase 1: Environment Setup ✅ COMPLETE

- [x] GitHub repository created
- [x] Git remote configured
- [x] Code pushed to GitHub
- [x] Pipeline labels created (6/6)
- [ ] API key configured (user action required)

### Phase 2: Component Testing (Manual Triggers)

Test each workflow independently without requiring Linear/Pipedream integration.

#### Test 2.1: PRD Generation Workflow

**Purpose**: Verify the workflow can create PRD files from a simulated Linear idea.

**Run this command**:
```bash
gh api repos/Awannaphasch2016/ss-automation/dispatches \
  -X POST \
  -f event_type='linear-idea-created' \
  -f client_payload='{"linear_id":"TEST-1","title":"Add user preference settings","description":"Users need a way to configure notification settings, theme, language, and timezone preferences","linear_url":"https://linear.app/test","team_key":"TEST"}'
```

**Expected Results** (5-10 minutes):

1. **Workflow runs**:
   ```bash
   gh run list --workflow=linear-idea-to-prd.yml --limit 1
   ```
   Should show "completed" status with green checkmark

2. **GitHub issue created**:
   ```bash
   gh issue list --label "from-linear" --limit 1
   ```
   Should show: `[PRD] Add user preference settings`

3. **Issue has correct labels**:
   - `prd-draft` (during generation)
   - `from-linear` (origin marker)
   - `awaiting-claude` (during Claude work)
   - `prd-ready-for-review` (after completion)

4. **Pull request created**:
   ```bash
   gh pr list --label "prd-ready-for-review" --limit 1
   ```
   Should show PR with PRD files

5. **Spec files exist**:
   ```bash
   # After the workflow completes, the PR should contain:
   gh pr view {PR-NUMBER} --json files -q '.files[].path'

   # Should show:
   # .claude/specs/add-user-preference-settings/spec.yaml
   # .claude/specs/add-user-preference-settings/invariants.md
   # .claude/specs/add-user-preference-settings/constraints.md
   # .claude/specs/add-user-preference-settings/acceptance.md
   ```

**Verification Steps**:
```bash
# 1. Check workflow ran successfully
gh run list --workflow=linear-idea-to-prd.yml --limit 1

# 2. Get the issue number
ISSUE_NUM=$(gh issue list --label "from-linear" --limit 1 --json number -q '.[0].number')
echo "Issue #$ISSUE_NUM"

# 3. View the issue
gh issue view $ISSUE_NUM

# 4. Get the PR number
PR_NUM=$(gh pr list --label "prd-ready-for-review" --limit 1 --json number -q '.[0].number')
echo "PR #$PR_NUM"

# 5. View PR files
gh pr view $PR_NUM --json files -q '.files[].path'

# 6. View spec.yaml content
gh pr view $PR_NUM --json files -q '.files[] | select(.path | endswith("spec.yaml")) | .path' | xargs gh pr diff $PR_NUM --
```

**Success Criteria**:
- ✅ Workflow completed successfully
- ✅ Issue created with correct labels
- ✅ PR created with 4 spec files
- ✅ spec.yaml follows schema (has `dslp`, `version`, `objective`, etc.)
- ✅ invariants.md covers L0-L4 verification layers
- ✅ acceptance.md has testable criteria

**Common Issues**:

| Problem | Likely Cause | Solution |
|---------|--------------|----------|
| Workflow doesn't start | API key not set | Set `OPENROUTER_API_KEY` secret |
| "Label not found" error | Labels not created | Run Phase 1 setup again |
| No PR created | Workflow failed | Check logs: `gh run view {RUN-ID} --log` |
| Spec files malformed | Prompt issue | Check Claude Code Action logs |

---

#### Test 2.2: Implementation Workflow

**Prerequisites**: Complete Test 2.1 first (or have an existing approved PRD).

**Purpose**: Verify Claude can implement a feature from an approved PRD.

**Steps**:

1. **Merge the PRD PR** (from Test 2.1):
   ```bash
   gh pr merge {PR-NUMBER} --squash
   ```

2. **Mark PRD as approved**:
   ```bash
   gh issue edit {ISSUE-NUMBER} --add-label "prd-approved"
   ```

3. **Trigger implementation**:
   ```bash
   gh issue comment {ISSUE-NUMBER} --body "@claude implement this"
   ```

**Expected Results** (10-20 minutes):

1. **Workflow starts**:
   ```bash
   gh run list --workflow=claude-implement.yml --limit 1
   ```

2. **Branch created**:
   ```bash
   git fetch
   git branch -r | grep claude/add-user-preference-settings
   ```

3. **Implementation PR created**:
   ```bash
   gh pr list --head "claude/add-user-preference-settings-*"
   ```

4. **Issue updated**:
   - Label added: `implementation-in-progress`
   - Comment: "Implementation Started"

5. **PR contains implementation**:
   ```bash
   gh pr view {PR-NUMBER} --json body,files
   ```
   Should include:
   - Feature code
   - Tests (if specified in acceptance criteria)
   - Documentation updates (if needed)

**Verification Steps**:
```bash
# 1. Wait for workflow to complete (may take 10-20 min)
gh run watch $(gh run list --workflow=claude-implement.yml --limit 1 --json databaseId -q '.[0].databaseId')

# 2. Check implementation PR created
gh pr list --head "claude/add-user-preference-settings-*"

# 3. Review PR content
PR_NUM=$(gh pr list --head "claude/add-user-preference-settings-*" --json number -q '.[0].number')
gh pr view $PR_NUM --json title,body,files

# 4. Check if tests were created
gh pr view $PR_NUM --json files -q '.files[] | select(.path | contains("test")) | .path'

# 5. View implementation diff
gh pr diff $PR_NUM
```

**Success Criteria**:
- ✅ Workflow completed successfully
- ✅ Branch created with pattern `claude/{slug}-{issue-number}`
- ✅ PR created with implementation
- ✅ Implementation addresses acceptance criteria from PRD
- ✅ Code follows project conventions
- ✅ Tests included (if specified in acceptance.md)

**Common Issues**:

| Problem | Likely Cause | Solution |
|---------|--------------|----------|
| Workflow doesn't start | Missing `prd-approved` label | Add label: `gh issue edit {N} --add-label "prd-approved"` |
| Can't find PRD | Slug mismatch | Check `.claude/specs/` directory names |
| Implementation incomplete | Max turns too low | Increase `--max-turns` in workflow file |
| Branch already exists | Previous run didn't clean up | Delete: `git push origin --delete claude/{branch}` |

---

#### Test 2.3: Branch Cleanup Workflow

**Prerequisites**: Complete Test 2.2 (or have a merged implementation PR).

**Purpose**: Verify branches are automatically cleaned up after PR merge.

**Steps**:

1. **Review and merge** the implementation PR:
   ```bash
   gh pr review {PR-NUMBER} --approve
   gh pr merge {PR-NUMBER} --squash
   ```

2. **Wait 30 seconds** for cleanup workflow to trigger

**Expected Results**:

1. **Cleanup workflow runs**:
   ```bash
   gh run list --workflow=cleanup-claude-branches.yml --limit 1
   ```

2. **Branch deleted**:
   ```bash
   git fetch --prune
   git branch -r | grep claude/  # Should not show the merged branch
   ```

3. **Issue closed** (if PR body had "Closes #N"):
   ```bash
   gh issue view {ISSUE-NUMBER} --json state
   # Should show: "state": "CLOSED"
   ```

4. **Comment added** to issue:
   - "Feature Implemented"

**Verification Steps**:
```bash
# 1. Check cleanup workflow ran
gh run list --workflow=cleanup-claude-branches.yml --limit 1

# 2. Verify branch deleted
git fetch --prune
git branch -r | grep claude/add-user-preference-settings
# Should return nothing

# 3. Check issue status
gh issue view {ISSUE-NUMBER} --json state,closedAt

# 4. View issue comments
gh issue view {ISSUE-NUMBER} --comments | tail -20
```

**Success Criteria**:
- ✅ Cleanup workflow ran successfully
- ✅ Branch deleted from remote
- ✅ Issue closed (if referenced in PR)
- ✅ Comment added to issue

---

#### Test 2.4: @claude Responder

**Purpose**: Verify Claude can respond to questions in issues/PRs.

**Steps**:

1. **Create a test issue**:
   ```bash
   gh issue create \
     --title "Test: @claude responder" \
     --body "@claude What are the main components of this project? Please summarize the architecture."
   ```

2. **Wait 2-5 minutes** for Claude to respond

**Expected Results**:

1. **Workflow runs**:
   ```bash
   gh run list --workflow=claude-respond.yml --limit 1
   ```

2. **Claude posts comment** answering the question:
   ```bash
   gh issue view {ISSUE-NUMBER} --comments
   ```

**Verification Steps**:
```bash
# 1. Create test issue and capture number
ISSUE_NUM=$(gh issue create \
  --title "Test: @claude responder" \
  --body "@claude What are the main components of this project?" \
  --json number -q '.number')

echo "Created issue #$ISSUE_NUM"

# 2. Wait for workflow (may take 2-5 min)
sleep 120

# 3. Check if Claude responded
gh issue view $ISSUE_NUM --comments | grep -A 20 "commented"

# 4. Check workflow ran
gh run list --workflow=claude-respond.yml --limit 1
```

**Success Criteria**:
- ✅ Workflow triggered on @claude mention
- ✅ Claude posted relevant comment
- ✅ Comment addresses the question asked

---

### Phase 3: Full Integration Testing (Optional)

**Prerequisites**:
- Linear workspace admin access
- Pipedream account

This phase tests the complete pipeline with actual Linear webhooks.

**Setup Steps**:

1. **Configure Pipedream** (see `docs/guides/linear-github-claude-pipeline-setup.md` sections 2.2-2.7)
2. **Configure Linear** (create "idea" label)
3. **Test end-to-end**

**Full Integration Test**:

1. Create Linear issue:
   ```
   Title: Test Pipeline - Add dark mode toggle
   Description: Users should be able to toggle between light and dark mode
   Labels: idea
   ```

2. Verify flow:
   ```
   Linear issue created → Pipedream fires → GitHub dispatch →
   PRD workflow runs → Issue/PR created → Human reviews PRD →
   Merge PRD → Add prd-approved → Comment @claude implement →
   Implementation workflow runs → Implementation PR created →
   Human reviews → Merge → Cleanup runs → Branch deleted, issue closed
   ```

3. Checkpoints:
   - Pipedream dashboard shows execution
   - GitHub Actions shows workflow runs
   - Issues/PRs created automatically
   - PRD and implementation both complete
   - Cleanup successful

---

## Debugging & Troubleshooting

### View Workflow Logs

```bash
# List recent runs
gh run list --limit 10

# View specific run
gh run view {RUN-ID} --log

# Watch run in real-time
gh run watch {RUN-ID}

# Filter by workflow
gh run list --workflow=linear-idea-to-prd.yml --limit 5
```

### Check Workflow Status

```bash
# View failures
gh run list --json conclusion | jq '[.[] | select(.conclusion == "failure")]'

# Get run URL for detailed view
gh run view {RUN-ID} --web
```

### Verify Configuration

```bash
# Check secrets
gh secret list --repo Awannaphasch2016/ss-automation

# Check labels
gh label list --repo Awannaphasch2016/ss-automation

# Check workflows are present
gh workflow list

# View workflow file
gh workflow view linear-idea-to-prd.yml --yaml
```

### Common Error Messages

| Error | Location | Fix |
|-------|----------|-----|
| "Secret OPENROUTER_API_KEY not found" | Any workflow | Set the secret: `gh secret set OPENROUTER_API_KEY` |
| "Label 'prd-draft' not found" | linear-idea-to-prd.yml | Create labels: see Phase 1 |
| "No spec found at .claude/specs/..." | claude-implement.yml | Ensure PRD was merged first |
| "Branch already exists" | claude-implement.yml | Delete branch: `git push origin --delete claude/{name}` |
| "Repository dispatch failed" | Pipedream | Check GitHub PAT permissions |
| "Claude Code Action timeout" | Any workflow | Increase `--max-turns` in workflow |

### Manual Cleanup

If something goes wrong, clean up manually:

```bash
# Delete test issue
gh issue delete {ISSUE-NUMBER}

# Delete test PR
gh pr close {PR-NUMBER} --delete-branch

# Delete branch
git push origin --delete claude/{branch-name}

# Cancel running workflow
gh run cancel {RUN-ID}

# Re-run failed workflow
gh run rerun {RUN-ID}
```

---

## Performance & Limits

### Typical Execution Times

| Workflow | Duration | Factors |
|----------|----------|---------|
| PRD Generation | 5-10 min | Prompt complexity, API latency |
| Implementation | 10-30 min | Feature complexity, tests, max-turns |
| Cleanup | 10-30 sec | Minimal processing |
| @claude Responder | 2-5 min | Question complexity |

### GitHub Actions Limits

- **Free tier**: 2,000 minutes/month for private repos
- **Workflow timeout**: 360 minutes (6 hours) max
- **Concurrent jobs**: Up to 20 (free tier)

Monitor usage:
```bash
gh api /repos/Awannaphasch2016/ss-automation/actions/billing/usage
```

### Cost Estimates (OpenRouter)

Approximate API costs per workflow run:

| Workflow | Tokens | Cost (Claude Sonnet 4) |
|----------|--------|------------------------|
| PRD Generation | 20K-40K | $0.06-$0.12 |
| Implementation | 50K-150K | $0.15-$0.45 |
| @claude Responder | 5K-20K | $0.015-$0.06 |

**Monthly estimate** (10 features):
- PRDs: 10 × $0.09 = $0.90
- Implementations: 10 × $0.30 = $3.00
- Responses: ~30 × $0.03 = $0.90
- **Total**: ~$5/month

---

## Success Metrics

After completing all tests, verify:

### Component Tests (Phase 2)
- [ ] PRD generation creates 4 valid spec files
- [ ] spec.yaml follows schema
- [ ] invariants.md covers L0-L4 layers
- [ ] acceptance.md has testable criteria
- [ ] Implementation reads PRD correctly
- [ ] Implementation creates working code
- [ ] Tests included when specified
- [ ] Cleanup deletes branches
- [ ] @claude responder works

### Quality Checks
- [ ] Generated PRDs are coherent and useful
- [ ] Implementations address acceptance criteria
- [ ] Code follows project conventions
- [ ] No manual intervention needed (except reviews)

### Integration (Phase 3 - if applicable)
- [ ] Linear webhook triggers Pipedream
- [ ] Pipedream triggers GitHub Actions
- [ ] Full pipeline completes end-to-end
- [ ] Issue lifecycle tracked correctly

---

## Next Steps

After successful testing:

1. **Set up Linear integration** (if not already done)
2. **Configure team notifications** (Slack/Discord)
3. **Add approval gates** for production deployments
4. **Create PRD templates** for consistency
5. **Monitor metrics** (execution times, success rates)
6. **Iterate on prompts** based on output quality

---

## Testing Checklist

Use this checklist to track your testing progress:

```
Phase 1: Environment Setup
  [x] GitHub repository created
  [x] Git remote configured
  [x] Code pushed
  [x] Labels created (6/6)
  [ ] OPENROUTER_API_KEY set

Phase 2: Component Testing
  [ ] Test 2.1: PRD Generation
    [ ] Workflow triggered
    [ ] Issue created
    [ ] PR with spec files created
    [ ] All 4 files present and valid

  [ ] Test 2.2: Implementation
    [ ] PRD merged
    [ ] prd-approved label added
    [ ] @claude implement triggered
    [ ] Implementation PR created
    [ ] Code addresses acceptance criteria

  [ ] Test 2.3: Cleanup
    [ ] Implementation merged
    [ ] Cleanup workflow ran
    [ ] Branch deleted
    [ ] Issue closed

  [ ] Test 2.4: Responder
    [ ] Issue with @claude created
    [ ] Workflow triggered
    [ ] Claude responded

Phase 3: Integration (Optional)
  [ ] Pipedream configured
  [ ] Linear configured
  [ ] End-to-end test successful

Documentation
  [ ] Team onboarded on pipeline
  [ ] Troubleshooting documented
  [ ] Metrics tracking set up
```

---

## Reference

- **Repository**: https://github.com/Awannaphasch2016/ss-automation
- **Setup Guide**: `docs/guides/linear-github-claude-pipeline-setup.md`
- **Plan Document**: `/tmp/linear-github-claude-pipeline-test-plan.md`
- **Linear**: https://linear.app/ss-automation
- **Workflows**: `.github/workflows/`

---

## Support

For issues or questions:
1. Check the troubleshooting section above
2. View workflow logs: `gh run view {RUN-ID} --log`
3. Create issue in GitHub: `gh issue create --title "Pipeline: [problem]"`
4. Review Claude Code Action output in workflow logs
