# Evolution Report: /run Linear-Seeded Execution

**Date**: 2026-01-21
**Issue**: [SS-37](https://linear.app/ss-automation/issue/SS-37)
**Author**: Claude (via /run command)

## Summary

Evolved the `/run` command to support **Linear-seeded execution** - enabling team-visible autonomous execution where Linear issues seed the work and get updated on completion.

## Motivation

| Before | After |
|--------|-------|
| `/run` only accepts free-form task strings | `/run` accepts Linear issue IDs (`SS-X`) |
| No team visibility of Claude's autonomous work | Full team visibility via Linear |
| Manual spec creation required | Auto-creates minimal spec from issue description |
| No progress tracking | Milestone comments posted to Linear |
| Manual completion notification | Automatic Linear state updates on termination |

## Architecture

**Closed Loop Model**:
```
Linear (what to do) → Spec (how to know done) → Commands (how to think) → /run (execution) → Linear (done)
```

**4-Phase Flow**:
1. **Seed Phase**: Fetch Linear issue → seed Thinking Tuple Constraints
2. **Spec Phase**: Check/create spec → seed Invariant for termination
3. **Execute Phase**: Adaptive `/step` loop with milestone comments
4. **Complete Phase**: Update Linear state based on termination reason

## Changes

### 1. Updated `/run` command (`.claude/commands/run.md`)

**Key additions**:
- Added Linear MCP tools to composition:
  - `linear_getIssueById`
  - `linear_updateIssue`
  - `linear_createComment`
  - `linear_searchIssues`
- Added new entities: `linear_issue`, `spec`
- Added new relations: `seeds`, `completes`
- Added "Linear-Seeded Execution" section (~200 lines)
- Added Linear-seeded execution example
- Updated parameters table with new options

**New Input Modes**:

| Input | Mode | Behavior |
|-------|------|----------|
| `SS-19` | Linear-seeded | Fetch issue, execute, update Linear |
| `next` | Auto-select | Pick highest-priority Todo |
| `"task"` | Free-form | Traditional mode (unchanged) |

**New Parameters**:
- `--no-linear-update`: Skip Linear state updates (for dry runs)
- `--create-spec`: Force spec creation

### 2. Updated CLAUDE.md Principle #26

**Key additions**:
- Added "Linear-Seeded Execution" subsection
- Documented input mode table
- Documented 4-phase flow
- Linked to Principle #0 (Linear Task Management)

## Usage Examples

```bash
# Work on specific Linear issue
/run SS-19

# Auto-select highest priority Todo
/run next

# Dry run (no Linear updates)
/run SS-19 --no-linear-update

# Traditional free-form
/run "implement caching layer"
```

## Verification

### Tests Performed

1. **Documentation completeness** ✅
   - All phases documented with examples
   - Parameter table updated
   - See Also section updated

2. **CLAUDE.md integration** ✅
   - Principle #26 updated with Linear integration
   - Links to Principle #0

3. **Linear issue created** ✅
   - SS-37 created and completed

## Files Changed

| File | Change |
|------|--------|
| `.claude/commands/run.md` | Major update: Linear-seeded execution |
| `.claude/CLAUDE.md` | Principle #26: Added Linear-seeded execution |
| `.claude/evolution/2026-01-21-run-linear-seeded-execution.md` | This report |

## Integration Points

| Component | Integration |
|-----------|-------------|
| **Principle #0** | Linear Task Management provides the backlog |
| **Principle #26** | Thinking Tuple Protocol enhanced with Linear seeding |
| **`/task-manager`** | Natural language interface to Linear |
| **`/feature`** | Creates specs used in spec phase |
| **`/step`** | Single tuple execution within the loop |

## Benefits Realized

1. **Team Visibility**: Everyone can see what Claude is working on
2. **Closed Loop**: Linear → execution → Linear completion
3. **Spec-Driven**: Invariants derived from specs or issue descriptions
4. **Progress Tracking**: Milestone comments in Linear
5. **Adaptive Execution**: Commands routed based on needs
6. **Convergence**: Gradient-based termination unchanged

## Future Work

1. Add labels during execution for better categorization
2. Implement `/run next --project=X` for filtered selection
3. Add cycle assignment for sprint tracking
4. Consider issue relations (blocks/blocked-by) for dependency ordering
5. Auto-create subtasks for decomposed work

## Related Evolution

- [2026-01-21-task-manager-linear-backend.md](./2026-01-21-task-manager-linear-backend.md) - `/task-manager` Linear integration
