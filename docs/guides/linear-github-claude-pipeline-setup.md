# Linear → GitHub → Claude Pipeline Setup Guide

This guide walks you through setting up the automated pipeline that converts Linear ideas into PRDs and implementations.

## Overview

```
Linear (Idea) → Pipedream (Bridge) → GitHub (PRD) → Human Review → Claude (Implementation) → PR Merge
```

## Prerequisites

- [ ] GitHub repository admin access
- [ ] Linear workspace admin access
- [ ] Anthropic API key
- [ ] Pipedream account (free tier works)

---

## Step 1: GitHub Setup

### 1.1 Add Repository Secrets

Go to **Settings → Secrets and variables → Actions → New repository secret**

**Option A: Use OpenRouter (Recommended)**

| Secret Name | Value | Purpose |
|-------------|-------|---------|
| `OPENROUTER_API_KEY` | Your OpenRouter API key | Claude API via OpenRouter |

Benefits of OpenRouter:
- Access 400+ models (Claude, GPT, open-source LLMs)
- Pay-as-you-go billing
- No Anthropic subscription needed
- Flexible model switching

**Option B: Use Anthropic Direct**

| Secret Name | Value | Purpose |
|-------------|-------|---------|
| `ANTHROPIC_API_KEY` | Your Anthropic API key | Direct Claude API access |

**Note**: The workflows automatically detect which key is available and configure accordingly. If `OPENROUTER_API_KEY` is set, it will use OpenRouter's endpoint.

### 1.2 Create GitHub Personal Access Token (PAT)

For Pipedream to trigger GitHub workflows:

1. Go to **GitHub Settings → Developer settings → Personal access tokens → Fine-grained tokens**
2. Click **Generate new token**
3. Configure:
   - **Token name**: `linear-github-bridge`
   - **Expiration**: 90 days (or longer)
   - **Repository access**: Only select repositories → Select your repo
   - **Permissions**:
     - **Contents**: Read and write
     - **Metadata**: Read-only
4. Click **Generate token**
5. **Copy and save the token** - you'll need it for Pipedream

### 1.3 Create Issue Labels

Create these labels in your repository (**Issues → Labels → New label**):

| Label | Color | Description |
|-------|-------|-------------|
| `prd-draft` | `#FEF2C0` | PRD is being generated |
| `prd-ready-for-review` | `#FBCA04` | PRD ready for team review |
| `prd-approved` | `#0E8A16` | PRD approved, ready for implementation |
| `from-linear` | `#1D76DB` | Issue originated from Linear |
| `awaiting-claude` | `#D4C5F9` | Waiting for Claude to respond |
| `implementation-in-progress` | `#BFD4F2` | Claude is implementing |

### 1.4 Install Claude GitHub App (Optional but Recommended)

For better integration, install the official Claude GitHub app:

```bash
claude
/install-github-app
```

This provides a nicer `@claude` experience with a dedicated bot user.

---

## Step 2: Pipedream Setup

Pipedream bridges Linear webhooks to GitHub Actions.

### 2.1 Create Pipedream Account

1. Go to [pipedream.com](https://pipedream.com) and sign up (free)
2. Create a new project for your automation

### 2.2 Create the Workflow

1. Click **New Workflow**
2. Name it: `Linear to GitHub Bridge`

### 2.3 Add Linear Webhook Trigger

1. Search for **Linear** in triggers
2. Select **New Issue Created (Instant)**
3. Connect your Linear account
4. Configure:
   - **Team**: Select your team (e.g., "Ss-automation")
   - **Filter by label** (optional): `idea` - only trigger for ideas

### 2.4 Add Filter Step (Optional)

Add a **Node.js Code** step to filter:

```javascript
export default defineComponent({
  async run({ steps, $ }) {
    const event = steps.trigger.event;

    // Only process issues with specific labels
    const labels = event.labels?.nodes || [];
    const hasIdeaLabel = labels.some(l => l.name.toLowerCase() === 'idea');

    // Skip if no "idea" label (adjust as needed)
    if (!hasIdeaLabel) {
      $.flow.exit("Not an idea issue, skipping");
    }

    // Skip if already synced (prevent loops)
    if (event.description?.includes('[github-synced]')) {
      $.flow.exit("Already synced to GitHub");
    }

    return {
      linear_id: event.identifier,  // e.g., "SS-42"
      title: event.title,
      description: event.description || '',
      linear_url: event.url,
      team_key: event.team?.key || 'SS',
      labels: labels.map(l => l.name)
    };
  }
});
```

### 2.5 Add GitHub Dispatch Step

Add another **Node.js Code** step:

```javascript
export default defineComponent({
  props: {
    github_token: {
      type: "string",
      label: "GitHub PAT",
      secret: true
    },
    github_repo: {
      type: "string",
      label: "GitHub Repo",
      description: "Format: owner/repo",
      default: "your-username/ss-automation"
    }
  },
  async run({ steps, $ }) {
    const data = steps.filter_step?.$return_value || steps.trigger.event;

    const response = await fetch(
      `https://api.github.com/repos/${this.github_repo}/dispatches`,
      {
        method: 'POST',
        headers: {
          'Authorization': `token ${this.github_token}`,
          'Accept': 'application/vnd.github.v3+json',
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          event_type: 'linear-idea-created',
          client_payload: {
            linear_id: data.linear_id || data.identifier,
            title: data.title,
            description: data.description,
            linear_url: data.linear_url || data.url,
            team_key: data.team_key || data.team?.key || 'SS'
          }
        })
      }
    );

    if (response.status === 204) {
      console.log('Successfully triggered GitHub workflow');
      return { success: true };
    } else {
      const error = await response.text();
      throw new Error(`GitHub API error: ${response.status} - ${error}`);
    }
  }
});
```

### 2.6 Configure Secrets in Pipedream

1. Click on the GitHub dispatch step
2. Enter your **GitHub PAT** in the secret field
3. Enter your **GitHub repo** (e.g., `your-username/ss-automation`)

### 2.7 Deploy the Workflow

1. Click **Deploy** in the top right
2. Your workflow is now active!

---

## Step 3: Linear Setup

### 3.1 Create "Idea" Label

1. Go to Linear **Settings → Labels**
2. Create a new label: `idea`
3. This label will trigger the pipeline

### 3.2 Configure Workflow States (Optional)

Add custom states to track the pipeline:

| State | Type | Description |
|-------|------|-------------|
| `PRD Review` | Started | PRD is being reviewed |
| `Ready for Dev` | Started | PRD approved, ready for implementation |
| `In Review` | Started | Implementation PR is being reviewed |

### 3.3 Test the Webhook

1. Create a new issue in Linear
2. Title: "Test: Add dark mode toggle"
3. Description: "Users should be able to toggle between light and dark mode"
4. Add the `idea` label

Check Pipedream to see if the webhook fired, then check GitHub Actions.

---

## Step 4: Test the Pipeline

### 4.1 Create a Test Idea

In Linear, create an issue:

```
Title: Add user preference settings page
Description:
Users need a way to configure their preferences including:
- Notification settings
- Theme (light/dark)
- Language
- Timezone

This should be accessible from the user menu.
```

Add the `idea` label.

### 4.2 Verify Each Step

1. **Pipedream**: Check workflow execution logs
2. **GitHub Actions**: Check the "Linear Idea to PRD" workflow
3. **GitHub Issues**: New issue should be created
4. **Pull Request**: Claude should create a PR with PRD files

### 4.3 Approve and Implement

1. Review the PRD PR
2. Merge when satisfied
3. Add `prd-approved` label to the issue
4. Comment: `@claude implement this`
5. Watch Claude create an implementation PR!

---

## Troubleshooting

### Webhook Not Firing

1. Check Pipedream workflow is deployed
2. Verify Linear webhook is active (Settings → API → Webhooks)
3. Check the filter step isn't blocking all events

### GitHub Workflow Not Triggering

1. Verify the PAT has correct permissions
2. Check repository name is correct in Pipedream
3. Look at GitHub Actions tab for failed runs

### Claude Not Responding

1. Verify `ANTHROPIC_API_KEY` is set in GitHub Secrets
2. Check the Claude Code Action logs in GitHub Actions
3. Ensure the workflow file syntax is correct

### PRD Not Generated Correctly

1. Check the prompt in the workflow file
2. Verify the slug generation is working
3. Look at Claude's output in the action logs

---

## Customization

### Change the Trigger Label

Edit the Pipedream filter step to use a different label:

```javascript
const hasIdeaLabel = labels.some(l => l.name.toLowerCase() === 'feature-request');
```

### Add Slack Notifications

Add a Slack step in Pipedream after the GitHub dispatch:

```javascript
await fetch(process.env.SLACK_WEBHOOK_URL, {
  method: 'POST',
  body: JSON.stringify({
    text: `New idea submitted: ${data.title}\nLinear: ${data.linear_url}`
  })
});
```

### Require Specific Approvers

Edit `.github/workflows/claude-implement.yml` to check for specific approvers before implementation.

---

## Security Considerations

1. **Never commit secrets** - Use GitHub Secrets and Pipedream environment variables
2. **Limit PAT scope** - Only grant necessary permissions
3. **Review Claude's output** - Always review PRs before merging
4. **Audit webhook logs** - Periodically check Pipedream logs for anomalies

---

## Next Steps

After the MVP is working:

1. Add human approval gates with `trstringer/manual-approval`
2. Integrate Linear state updates via API
3. Add Slack/Discord notifications
4. Create PRD templates for consistent output
5. Add metrics and monitoring
