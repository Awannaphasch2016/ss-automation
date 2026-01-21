# Linear → GitHub → Claude Automation Pipeline

**Status**: ✅ Implemented and Ready for Testing

Turn ideas in Linear into PRDs and implementations automatically using Claude Code via GitHub Actions.

---

## Overview

This pipeline automates the entire product development workflow from idea to implementation:

```
┌─────────────┐      ┌───────────┐      ┌──────────────┐      ┌──────────────┐
│   Linear    │─────▶│ Pipedream │─────▶│   GitHub     │─────▶│    Claude    │
│   (Idea)    │      │  (Bridge) │      │   Actions    │      │  (PRD/Code)  │
└─────────────┘      └───────────┘      └──────────────┘      └──────────────┘
                                                │
                                                ▼
                                         ┌──────────────┐
                                         │ Pull Request │
                                         │  (Review)    │
                                         └──────────────┘
                                                │
                                                ▼
                                         ┌──────────────┐
                                         │    Merge     │
                                         │   (Deploy)   │
                                         └──────────────┘
```

---

## Quick Start

### 1. Prerequisites

- [x] GitHub repository (created)
- [x] GitHub CLI installed and authenticated
- [x] All pipeline labels created
- [ ] OpenRouter API key (required for testing)

### 2. Set API Key

```bash
# Option 1: Use the helper script
./scripts/setup_github_secret.sh

# Option 2: Manual via GitHub CLI
gh secret set OPENROUTER_API_KEY --repo Awannaphasch2016/ss-automation

# Option 3: Via GitHub UI
# Go to: Settings → Secrets and variables → Actions → New repository secret
```

### 3. Test the Pipeline

```bash
# Run all tests automatically
./scripts/test_pipeline.sh all

# Or test individual components
./scripts/test_pipeline.sh check      # Prerequisites
./scripts/test_pipeline.sh prd        # PRD generation
./scripts/test_pipeline.sh implement  # Implementation
./scripts/test_pipeline.sh cleanup    # Branch cleanup
./scripts/test_pipeline.sh responder  # @claude responses
```

---

## How It Works

### Workflow 1: PRD Generation

**Trigger**: Linear webhook or manual dispatch

**Process**:
1. Receives idea from Linear (or manual trigger)
2. Creates GitHub issue with `prd-draft` label
3. Claude generates PRD in `.claude/specs/{slug}/`:
   - `spec.yaml` - Feature specification
   - `invariants.md` - Verification criteria (L0-L4)
   - `constraints.md` - Limitations and dependencies
   - `acceptance.md` - Testable acceptance criteria
4. Creates PR with PRD files
5. Updates issue with `prd-ready-for-review` label

**Files**: `.github/workflows/linear-idea-to-prd.yml`

**Typical Duration**: 5-10 minutes

---

### Workflow 2: Implementation

**Trigger**: Comment `@claude implement this` on PRD-approved issue

**Process**:
1. Checks for `prd-approved` label
2. Creates feature branch: `claude/{slug}-{issue-number}`
3. Claude reads PRD and implements:
   - Feature code following project patterns
   - Tests verifying acceptance criteria
   - Documentation updates
4. Creates implementation PR
5. Updates issue with `implementation-in-progress` label

**Files**: `.github/workflows/claude-implement.yml`

**Typical Duration**: 10-30 minutes

---

### Workflow 3: Branch Cleanup

**Trigger**: PR merge to main branch

**Process**:
1. Detects merged PRs from Claude branches
2. Deletes the feature branch
3. Closes related issue (if referenced in PR)
4. Adds completion comment

**Files**: `.github/workflows/cleanup-claude-branches.yml`

**Typical Duration**: 10-30 seconds

---

### Workflow 4: @claude Responder

**Trigger**: @claude mention in issue or PR

**Process**:
1. Detects @claude mention
2. Claude analyzes context and question
3. Posts response comment

**Files**: `.github/workflows/claude-respond.yml`

**Typical Duration**: 2-5 minutes

---

## Pipeline States & Labels

Issues flow through these states tracked by labels:

```
┌─────────────┐
│  from-linear│──┐ (Issue created from Linear)
└─────────────┘  │
                 ▼
┌─────────────┐  ┌───────────────────┐
│  prd-draft  │─▶│ awaiting-claude   │ (PRD being generated)
└─────────────┘  └───────────────────┘
                         │
                         ▼
                 ┌───────────────────┐
                 │ prd-ready-for-    │ (PRD ready for review)
                 │      review        │
                 └───────────────────┘
                         │
                         ▼ (human reviews and merges PRD)
                 ┌───────────────────┐
                 │  prd-approved     │ (Ready for implementation)
                 └───────────────────┘
                         │
                         ▼ (@claude implement this)
                 ┌───────────────────┐
                 │ implementation-   │ (Being implemented)
                 │   in-progress     │
                 └───────────────────┘
                         │
                         ▼ (human reviews and merges implementation)
                 ┌───────────────────┐
                 │      CLOSED        │ (Complete)
                 └───────────────────┘
```

---

## Cost Estimates

Based on OpenRouter pricing for Claude Sonnet 4:

| Workflow | Tokens | Cost |
|----------|--------|------|
| PRD Generation | 20K-40K | $0.06-$0.12 |
| Implementation | 50K-150K | $0.15-$0.45 |
| @claude Response | 5K-20K | $0.015-$0.06 |

**Monthly estimate** (10 features):
- PRDs: 10 × $0.09 = $0.90
- Implementations: 10 × $0.30 = $3.00
- Responses: ~30 × $0.03 = $0.90
- **Total**: ~$5/month

---

## Architecture

### Directory Structure

```
.github/workflows/
├── linear-idea-to-prd.yml         # PRD generation
├── claude-implement.yml           # Feature implementation
├── cleanup-claude-branches.yml    # Post-merge cleanup
└── claude-respond.yml             # @claude responder

.claude/specs/                     # PRD storage
└── {feature-slug}/
    ├── spec.yaml                  # Feature specification
    ├── invariants.md              # Verification criteria
    ├── constraints.md             # Limitations
    └── acceptance.md              # Acceptance criteria

scripts/
├── setup_github_secret.sh         # API key setup helper
└── test_pipeline.sh               # Automated testing

docs/
├── LINEAR_GITHUB_CLAUDE_PIPELINE_TESTING.md  # Complete testing guide
└── guides/
    └── linear-github-claude-pipeline-setup.md # Full setup guide
```

### Secrets Required

| Secret | Purpose | Required |
|--------|---------|----------|
| `OPENROUTER_API_KEY` | Claude API via OpenRouter | ✅ Yes |
| `ANTHROPIC_API_KEY` | Direct Claude API (alternative) | Optional |

### Workflow Permissions

All workflows require:
- `contents: write` - Create branches, commit files
- `issues: write` - Create/update issues
- `pull-requests: write` - Create/update PRs

---

## Testing

### Automated Testing

Run comprehensive tests:

```bash
# Full test suite
./scripts/test_pipeline.sh all

# Interactive menu
./scripts/test_pipeline.sh
```

### Manual Testing

Follow the detailed testing guide:
- **Documentation**: `docs/LINEAR_GITHUB_CLAUDE_PIPELINE_TESTING.md`
- **Setup Guide**: `docs/guides/linear-github-claude-pipeline-setup.md`

### Test Coverage

- [x] Environment setup verification
- [x] PRD generation (manual trigger)
- [x] Implementation workflow
- [x] Branch cleanup
- [x] @claude responder
- [ ] Full Linear integration (requires Linear/Pipedream)

---

## Troubleshooting

### Common Issues

**Workflow doesn't start**
- Check: `OPENROUTER_API_KEY` secret is set
- Run: `gh secret list --repo Awannaphasch2016/ss-automation`

**"Label not found" error**
- Check: All 6 labels exist
- Run: `gh label list | grep -E "prd-|from-linear|awaiting-claude|implementation"`

**Claude times out**
- Increase `--max-turns` in workflow file
- Default: 15 (PRD), 30 (implementation)

**Can't find PRD**
- Check: `.claude/specs/` directory structure
- Verify: Slug matches between workflows

**Branch already exists**
- Delete manually: `git push origin --delete claude/{branch-name}`
- Or: Use cleanup workflow

### View Logs

```bash
# List recent workflow runs
gh run list --limit 10

# View specific run logs
gh run view {RUN-ID} --log

# Watch run in real-time
gh run watch {RUN-ID}

# Open run in browser
gh run view {RUN-ID} --web
```

### Debug Mode

Enable verbose logging by editing workflow files:

```yaml
claude_args: |
  --max-turns 30
  --verbose  # Add this line
```

---

## Configuration

### Adjust Max Turns

Edit workflow files to change iteration limits:

```yaml
# .github/workflows/linear-idea-to-prd.yml
claude_args: |
  --max-turns 15  # Change this (default: 15)

# .github/workflows/claude-implement.yml
claude_args: |
  --max-turns 30  # Change this (default: 30)
```

**Guidelines**:
- Simple PRDs: 10-15 turns
- Complex PRDs: 20-25 turns
- Simple features: 20-30 turns
- Complex features: 40-50 turns

### Customize PRD Template

Edit the prompt in `.github/workflows/linear-idea-to-prd.yml`:

```yaml
prompt: |
  You are creating a Product Requirements Document (PRD)...
  [Customize the prompt here]
```

### Add Allowed Tools

Restrict what Claude can do:

```yaml
claude_args: |
  --max-turns 30
  --allowedTools "Edit,Write,Read,Bash(git*),Bash(pytest*)"
```

---

## Extending the Pipeline

### Add Slack Notifications

Add to Pipedream workflow or GitHub Actions:

```yaml
- name: Notify Slack
  run: |
    curl -X POST ${{ secrets.SLACK_WEBHOOK }} \
      -d '{"text": "New PRD created: ${{ github.event.issue.html_url }}"}'
```

### Add Approval Gates

Use manual approval action:

```yaml
- name: Wait for Approval
  uses: trstringer/manual-approval@v1
  with:
    secret: ${{ secrets.GITHUB_TOKEN }}
    approvers: team-leads
```

### Add Code Quality Checks

Add linting/testing before merge:

```yaml
- name: Run Tests
  run: |
    pytest tests/
    ruff check .
```

### Integrate with Linear State

Use Linear API to update issue states:

```yaml
- name: Update Linear
  run: |
    curl -X POST https://api.linear.app/graphql \
      -H "Authorization: ${{ secrets.LINEAR_API_KEY }}" \
      -d '{"query": "mutation { issueUpdate(...) }"}'
```

---

## Security

### Best Practices

✅ **DO**:
- Use GitHub Secrets for API keys
- Use fine-grained Personal Access Tokens
- Review all PRs before merging
- Limit workflow permissions to minimum required
- Monitor workflow execution logs

❌ **DON'T**:
- Commit secrets to repository
- Use workflow_dispatch without authentication
- Auto-merge implementation PRs
- Grant admin permissions to workflows
- Skip code review for automated PRs

### Permissions

Workflows use minimal permissions:
- `contents: write` - Only for branches/commits
- `issues: write` - Only for issue updates
- `pull-requests: write` - Only for PR creation

No admin or repo-wide permissions required.

### Audit

Regularly review:
- Workflow execution history
- Secret usage
- Branch protection rules
- PR review requirements

```bash
# View recent runs
gh run list --limit 50

# Check failed runs
gh run list --json conclusion | jq '[.[] | select(.conclusion == "failure")]'
```

---

## Monitoring

### Key Metrics

Track these metrics for pipeline health:

| Metric | Command | Target |
|--------|---------|--------|
| Success rate | `gh run list --workflow=linear-idea-to-prd.yml --limit 100` | >90% |
| Average duration | Check workflow logs | <15 min (PRD), <30 min (impl) |
| API costs | OpenRouter dashboard | <$10/month |
| PR quality | Manual review | High acceptance rate |

### Alerts

Set up alerts for:
- Workflow failures (>3 consecutive)
- Unusual API costs (>$20/day)
- Long-running workflows (>1 hour)
- Branch cleanup failures

---

## References

### Documentation
- **Testing Guide**: `docs/LINEAR_GITHUB_CLAUDE_PIPELINE_TESTING.md`
- **Setup Guide**: `docs/guides/linear-github-claude-pipeline-setup.md`
- **Project Conventions**: `docs/PROJECT_CONVENTIONS.md`
- **CLAUDE.md**: `.claude/CLAUDE.md` (Agent Kernel principles)

### Tools
- **GitHub CLI**: https://cli.github.com/
- **OpenRouter**: https://openrouter.ai/
- **Pipedream**: https://pipedream.com/
- **Linear**: https://linear.app/

### Repository
- **GitHub**: https://github.com/Awannaphasch2016/ss-automation
- **Linear**: https://linear.app/ss-automation

---

## FAQ

**Q: Can I use Anthropic API directly instead of OpenRouter?**
A: Yes. Set `ANTHROPIC_API_KEY` secret instead of `OPENROUTER_API_KEY`. The workflow automatically detects which to use.

**Q: How do I skip the Linear integration and just test locally?**
A: Use manual triggers with `repository_dispatch`. See the testing guide for examples.

**Q: Can Claude access our production environment?**
A: No. Workflows only have access to the repository code, not production systems. Configure credentials carefully.

**Q: What if Claude makes mistakes in the PRD or implementation?**
A: All PRs require human review. Never auto-merge. Review, request changes, or edit manually.

**Q: How do I increase the complexity Claude can handle?**
A: Increase `--max-turns` in workflow files. 30-50 turns can handle complex features.

**Q: Can I use this with other issue trackers besides Linear?**
A: Yes. Adapt the Pipedream bridge or use manual triggers with any issue tracker.

**Q: What's the difference between PRD and implementation workflows?**
A: PRD creates specifications. Implementation reads specs and writes code. Two-phase approach ensures clear requirements before coding.

---

## Support & Feedback

- **Issues**: Create GitHub issue for bugs/features
- **Documentation**: Check `docs/` directory
- **Linear**: https://linear.app/ss-automation/issue/SS-45
- **Contact**: Via GitHub issues

---

**Status**: ✅ Ready for Testing

Last Updated: 2026-01-22
