# Linear MCP Setup Guide

This project uses Linear MCP to enable Claude to manage tasks that the team can inspect in real-time.

## Quick Start: Making Claude Use Linear

Claude is configured (via CLAUDE.md Principle #0) to automatically use Linear for:
- Multi-step tasks (3+ steps)
- Long-running sessions
- Work that needs team visibility

**To trigger Linear usage**, simply ask Claude to work on something substantial:
```
"Implement the user authentication feature"
"Refactor the API module"
"Investigate and fix the timeout bug"
```

Claude will create a Linear issue, add progress comments, and update status as it works.

## Overview

When Claude runs long tasks, it can create/update issues in Linear so you can:
- See what Claude is working on
- Monitor progress in real-time
- Comment to provide guidance
- Review completed work

## Prerequisites

1. **Linear Account**: Team access to Linear workspace
2. **Doppler Access**: Access to `ss-automation` project secrets
3. **Node.js**: npx available in PATH

## Configuration Files

### `.mcp.json` (Project Root)

```json
{
  "mcpServers": {
    "linear": {
      "command": "npx",
      "args": ["-y", "@tacticlaunch/mcp-linear"],
      "env": {
        "LINEAR_API_TOKEN": "${LINEAR_API_KEY}"
      }
    }
  }
}
```

### Doppler Secret

The `LINEAR_API_KEY` secret is stored in Doppler:
- Project: `ss-automation`
- Config: `dev`

## Available Tools

Claude can use these Linear tools:

| Tool | Description |
|------|-------------|
| `linear_createIssue` | Create new issues/tasks |
| `linear_updateIssue` | Update existing issues |
| `linear_getIssues` | List recent issues |
| `linear_searchIssues` | Search with filters |
| `linear_assignIssue` | Assign to team members |
| `linear_setIssuePriority` | Set priority (1-4) |
| `linear_createComment` | Add comments to issues |
| `linear_addIssueLabel` | Add labels |
| `linear_getProjects` | List projects |
| `linear_addIssueToProject` | Add issue to project |
| `linear_getCycles` | List sprints/cycles |
| `linear_addIssueToCycle` | Add to sprint |

## Team Setup

### For New Team Members

1. **Get Linear API Token**:
   - Go to https://linear.app/settings/api
   - Create a new API key
   - Name it `claude-code-mcp`

2. **Add to Doppler** (if you have access):
   ```bash
   doppler secrets set LINEAR_API_KEY="lin_api_xxxxx" -p ss-automation -c dev
   ```

3. **Enable in Claude Code**:
   - The `.mcp.json` config is already in the repo
   - Claude Code will prompt for approval on first use
   - Run `/mcp` to see available servers

### Viewing Claude's Work

1. Open Linear web app or mobile app
2. Look for issues labeled `ai-generated` or assigned to the AI agent
3. Filter by project/team as needed

## Recommended Workflow

### Creating a Dedicated Project

Create a Linear project for AI-managed work:
- Name: "AI Automation Tasks" or "Claude Work Queue"
- Labels: `ai-generated`, `needs-review`, `auto-completed`
- Workflow: Todo → In Progress → Review → Done

### Example Claude Usage

```
User: Create a task to implement the new feature

Claude: I'll create an issue in Linear to track this work.
[Uses linear_createIssue]

Created issue: ABC-123 "Implement new feature"
URL: https://linear.app/your-workspace/issue/ABC-123
```

## Troubleshooting

### MCP Server Not Starting

```bash
# Test manually
LINEAR_API_TOKEN=$(doppler secrets get LINEAR_API_KEY -p ss-automation -c dev --plain) \
  npx -y @tacticlaunch/mcp-linear
```

### Token Issues

```bash
# Verify token exists
doppler secrets -p ss-automation -c dev | grep LINEAR
```

### Permission Errors

Ensure your Linear API token has:
- Read/write access to issues
- Access to the target team/project

## References

- [Linear MCP GitHub](https://github.com/tacticlaunch/mcp-linear)
- [Linear API Docs](https://developers.linear.app/docs)
- [Claude Code MCP Docs](https://code.claude.com/docs/en/mcp)
