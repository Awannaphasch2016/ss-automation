# Evolution Report: /task-manager Linear MCP Backend

**Date**: 2026-01-21
**Issue**: [SS-6](https://linear.app/ss-automation/issue/SS-6)
**Author**: Claude (via /run command)

## Summary

Evolved the `/task-manager` command to use **Linear MCP** as its backend instead of local YAML files. This enables real-time team visibility of Claude's task management.

## Motivation

| Before (YAML) | After (Linear) |
|---------------|----------------|
| Local text files | Cloud-based storage |
| No UI | Full Linear app/web UI |
| No team visibility | Real-time team visibility |
| Self-managed persistence | Production-grade reliability |
| Manual backup | Automatic backup and sync |

## Changes

### 1. Updated `/task-manager` command spec (`.claude/commands/task-manager.md`)

**Key changes**:
- Backend changed from YAML to Linear MCP
- Added Linear-specific documentation (states, priorities, team config)
- Documented tool mapping (actions → Linear MCP tools)
- Updated examples to show Linear issue IDs (SS-X format)
- Removed YAML storage schema section
- Added migration section for existing YAML tasks

### 2. Updated CLAUDE.md Principle #0

**Key changes**:
- Added `/task-manager` as the **primary interface** for Linear task management
- Added quick examples of natural language commands
- Clarified distinction between `/task-manager` (natural language) and direct MCP tools (fine-grained control)
- Added reference to `/task-manager` command documentation

## Mapping: Task Manager → Linear

### State Mapping

| Task Manager | Linear State | State ID |
|--------------|--------------|----------|
| proposed | Backlog | `585aeb63-...` |
| ready | Todo | `8329ed7c-...` |
| in_progress | In Progress | `ab2e480e-...` |
| blocked | Todo + comment | - |
| deferred | Backlog | `585aeb63-...` |
| done | Done | `f2057f94-...` |

### Priority Mapping

| Task Manager | Linear Priority |
|--------------|-----------------|
| P0 (Crisis) | 1 (Urgent) |
| P1 (Strategic) | 2 (High) |
| P2 (Tactical) | 3 (Normal) |
| P3 (Backlog) | 4 (Low) |

### Action → Tool Mapping

| Action | Linear MCP Tool |
|--------|-----------------|
| add | `linear_createIssue` |
| start | `linear_updateIssue` (state → In Progress) |
| done | `linear_updateIssue` (state → Done) |
| block | `linear_createComment` (blocker reason) |
| list | `linear_searchIssues` |
| show | `linear_getIssueById` |
| load | `linear_searchIssues` (active states) |

## Verification

### Tests Performed

1. **Search issues** ✅
   - `linear_searchIssues` with team filter and state filter
   - Returns issues with full metadata

2. **Create issue** ✅
   - `linear_createIssue` with title, description, priority
   - Returns issue ID and URL (SS-7)

3. **Add comment** ✅
   - `linear_createComment` with formatted markdown
   - Returns comment ID and URL

4. **Update state** ✅
   - `linear_updateIssue` with stateId
   - Successfully transitions issue to Done

### Evidence

- SS-6: In Progress (this implementation task)
- SS-7: Done (test issue created and completed)
- Both visible at https://linear.app/ss-automation

## Files Changed

| File | Change |
|------|--------|
| `.claude/commands/task-manager.md` | Complete rewrite for Linear backend |
| `.claude/CLAUDE.md` | Updated Principle #0 with `/task-manager` interface |
| `.claude/evolution/2026-01-21-task-manager-linear-backend.md` | This report |

## Migration Path

Existing YAML tasks (`.claude/tasks/tasks.yaml`) can be migrated via:
```bash
/task-manager migrate
```

This will:
1. Read all tasks from YAML
2. Create Linear issues for each
3. Archive the YAML file
4. Report migration results

**Note**: Going forward, all tasks stored in Linear. YAML backend is deprecated.

## Benefits Realized

1. **Team Visibility**: Everyone can see Claude's tasks in Linear
2. **No Reinvention**: Leverage Linear's mature task management
3. **Mobile Access**: Tasks visible on Linear mobile app
4. **Rich History**: Full audit trail of state changes
5. **Issue Relations**: Block/blocked-by relationships
6. **Comments**: Progress updates with markdown support
7. **Stability**: Production-grade persistence

## Future Work

1. Add labels for project tagging (e.g., `project:fulfillment-auto1`)
2. Implement cycle/sprint assignment
3. Add issue relations (blocks/blocked_by) for dependencies
4. Consider Linear webhook for event-driven updates
