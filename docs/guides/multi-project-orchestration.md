# Multi-Project Orchestration Guide

**Managing multiple automation workflows across repositories.**

---

## Overview

When automation workflows require different external services (Vercel for websites, AWS Lambda for APIs, etc.), you may need multiple repositories. This guide explains how to orchestrate them while sharing the Agent Kernel.

---

## Hub-Spoke Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         HUB                                  │
│                    (ss-automation)                          │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Agent     │  │   Shared    │  │  Internal   │        │
│  │   Kernel    │  │   Docs      │  │  Workflows  │        │
│  │  .claude/   │  │   docs/     │  │  Python     │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│         │                                                   │
│         │ sync                                              │
│         ▼                                                   │
└─────────────────────────────────────────────────────────────┘
          │
          │ Agent Kernel synced to spokes
          │
          ▼
┌─────────────────────────────────────────────────────────────┐
│                        SPOKES                                │
│                                                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │  Website    │  │  API        │  │  Mobile     │        │
│  │  Vercel     │  │  Lambda     │  │  Expo       │        │
│  │  jousef-    │  │  api-       │  │  app-       │        │
│  │  landing    │  │  backend    │  │  client     │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│                                                             │
│  Each spoke has its own repo, linked to its service         │
└─────────────────────────────────────────────────────────────┘
```

---

## When to Use Hub-Spoke

### Use Hub-Spoke When:

1. **Multiple services with repo root requirements**
   - Vercel, Netlify, GitHub Pages (all need repo root)
   - Each needs its own repo

2. **Different deployment targets**
   - Website → Vercel
   - API → AWS Lambda
   - Mobile → App Store

3. **Shared patterns across projects**
   - Same coding standards
   - Same Agent Kernel commands/skills
   - Centralized documentation

### Don't Use Hub-Spoke When:

1. **Single project with one service**
   - Just use one repo

2. **All services support monorepo**
   - GitHub Actions, Docker, AWS Lambda
   - Can use subdirectories with path filters

3. **Independent teams with no shared patterns**
   - Each team has their own standards

---

## Setting Up Hub-Spoke

### Step 1: Initialize Hub

The hub is your central orchestration repo (e.g., `ss-automation`).

```bash
# Hub structure
ss-automation/
├── .claude/                    # Agent Kernel (source of truth)
│   ├── AGENT-KERNEL.md
│   ├── CLAUDE.md
│   ├── commands/
│   ├── skills/
│   └── principles/
├── docs/                       # Shared documentation
├── scripts/
│   └── sync-kernel.sh          # Sync script
├── workflows/                  # Internal workflows (optional)
│   └── meta-to-sheets/
└── WORKFLOWS.md                # Index of all workflows
```

### Step 2: Create Spoke Repos

For each service that needs its own repo:

```bash
# Create spoke repo
gh repo create jousef-landing --public
cd jousef-landing

# Initialize with minimal structure
mkdir -p .claude src
echo "# Jousef Landing Page" > README.md

# Link to service
npx vercel link
```

### Step 3: Create Sync Script

In hub, create `scripts/sync-kernel.sh`:

```bash
#!/bin/bash
# sync-kernel.sh - Sync Agent Kernel components to spoke repos
#
# Usage: ./scripts/sync-kernel.sh [spoke-name]
#        ./scripts/sync-kernel.sh           # Sync all spokes
#        ./scripts/sync-kernel.sh jousef    # Sync specific spoke

set -e

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HUB_DIR="$(dirname "$SCRIPT_DIR")"

# Define spokes (relative to hub parent directory)
declare -A SPOKES=(
  ["jousef"]="../jousef-landing"
  # Add more spokes here:
  # ["api"]="../api-backend"
  # ["mobile"]="../app-client"
)

# Components to sync
KERNEL_COMPONENTS=(
  ".claude/skills"
  ".claude/commands"
  ".claude/principles"
  ".claude/AGENT-KERNEL.md"
)

# Optional: Also sync these (uncomment if needed)
# KERNEL_COMPONENTS+=(
#   "docs/guides"
# )

sync_spoke() {
  local name="$1"
  local path="$2"

  if [[ ! -d "$path" ]]; then
    echo "⚠️  Spoke '$name' not found at $path"
    return 1
  fi

  echo "📦 Syncing to $name ($path)..."

  for component in "${KERNEL_COMPONENTS[@]}"; do
    local src="$HUB_DIR/$component"
    local dst="$path/$component"

    if [[ -d "$src" ]]; then
      # Directory: sync with rsync
      mkdir -p "$(dirname "$dst")"
      rsync -av --delete "$src/" "$dst/"
    elif [[ -f "$src" ]]; then
      # File: copy directly
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
    else
      echo "  ⚠️  Component not found: $component"
    fi
  done

  echo "✅ $name synced"
}

# Main logic
if [[ -n "$1" ]]; then
  # Sync specific spoke
  if [[ -n "${SPOKES[$1]}" ]]; then
    sync_spoke "$1" "${SPOKES[$1]}"
  else
    echo "❌ Unknown spoke: $1"
    echo "Available spokes: ${!SPOKES[*]}"
    exit 1
  fi
else
  # Sync all spokes
  echo "🔄 Syncing Agent Kernel to all spokes..."
  echo ""

  for name in "${!SPOKES[@]}"; do
    sync_spoke "$name" "${SPOKES[$name]}"
    echo ""
  done

  echo "🎉 All spokes synced!"
fi
```

Make executable:

```bash
chmod +x scripts/sync-kernel.sh
```

### Step 4: Create WORKFLOWS.md

Track all workflows in hub:

```markdown
# Workflows Index

**All automation workflows in the ss-automation ecosystem.**

## Active Workflows

| Workflow | Repository | Service | Status |
|----------|------------|---------|--------|
| Meta → Sheets | ss-automation (hub) | Python/cron | Active |
| Landing Page | [jousef-landing](../jousef-landing) | Vercel | Active |

## Adding a New Workflow

1. Determine if workflow needs separate repo (see service-integration-principles)
2. If separate repo: Create spoke, sync Agent Kernel
3. If same repo: Create subdirectory in `workflows/`
4. Update this file with new workflow entry
```

---

## Workflow: Adding a New Spoke

### 1. Create the Repository

```bash
# From hub parent directory
gh repo create new-spoke --public
cd new-spoke

# Initialize
git init
echo "# New Spoke" > README.md
```

### 2. Sync Agent Kernel

```bash
# Add to SPOKES in sync-kernel.sh
# Then run:
cd ../ss-automation
./scripts/sync-kernel.sh new-spoke
```

### 3. Link to Service

```bash
cd ../new-spoke

# For Vercel:
npx vercel link

# For Netlify:
npx netlify link

# For other services:
# Follow service-specific setup
```

### 4. Update WORKFLOWS.md

Add entry to `ss-automation/WORKFLOWS.md`.

### 5. Initial Commit

```bash
git add .
git commit -m "Initial setup with Agent Kernel

Synced from ss-automation hub:
- .claude/skills/
- .claude/commands/
- .claude/principles/
- .claude/AGENT-KERNEL.md
"
git push -u origin main
```

---

## Keeping Spokes in Sync

### Manual Sync (Recommended)

Run before starting significant work on a spoke:

```bash
cd ss-automation
./scripts/sync-kernel.sh jousef
```

### Automated Sync (Optional)

Use GitHub Actions to sync on hub changes:

```yaml
# .github/workflows/sync-spokes.yml
name: Sync Agent Kernel to Spokes
on:
  push:
    branches: [main]
    paths:
      - '.claude/**'
jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Sync to spokes
        run: |
          # Clone spoke repos
          gh repo clone your-org/jousef-landing ../jousef-landing

          # Run sync
          ./scripts/sync-kernel.sh

          # Push changes to spokes
          cd ../jousef-landing
          git add .claude/
          git commit -m "Sync Agent Kernel from hub" || true
          git push
```

---

## Spoke-Specific Customization

Spokes can extend the Agent Kernel with local additions:

```
jousef-landing/.claude/
├── skills/           # Synced from hub
├── commands/         # Synced from hub
├── principles/       # Synced from hub
├── AGENT-KERNEL.md   # Synced from hub
└── local/            # Spoke-specific (not synced)
    └── deployment-notes.md
```

**Important**: Don't modify synced files in spokes. Changes will be overwritten on next sync. Use `local/` for spoke-specific additions.

---

## Troubleshooting

### Spoke Out of Sync

**Symptom**: Spoke has outdated Agent Kernel.

**Solution**:
```bash
cd ss-automation
./scripts/sync-kernel.sh spoke-name
```

### Conflicting Changes

**Symptom**: Local changes in spoke conflict with sync.

**Solution**:
1. Move local changes to `local/` directory
2. Run sync
3. Merge changes if needed

### Missing Spoke Directory

**Symptom**: Sync script can't find spoke.

**Solution**:
1. Clone spoke repo to expected location
2. Or update `SPOKES` array in sync script

---

## Best Practices

1. **Sync before major work**: Always sync Agent Kernel before starting significant work on a spoke.

2. **Don't modify synced files**: Put spoke-specific content in `local/` directory.

3. **Update WORKFLOWS.md**: Keep the workflow index current.

4. **Document service requirements**: Note why each spoke needs a separate repo.

5. **Use consistent naming**: `prefix-descriptive-name` (e.g., `jousef-landing`, `api-backend`).

---

## See Also

- **Service Integration Principles**: `.claude/principles/service-integration-principles.md`
- **Agent Kernel**: `.claude/AGENT-KERNEL.md`
- **Template Cloning Skill**: `.claude/skills/template-cloning/`
