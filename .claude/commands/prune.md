---
name: speculative-pruning
description: Detect and remove stale, unused, and legacy files through speculative chaos engineering techniques
accepts_args: true
arg_schema:
  - name: target
    required: false
    description: "Path to analyze (file, directory, or 'all' for entire codebase)"
  - name: phase
    required: false
    description: "Phase to run: discovery, verify, delete, or all (default: discovery)"
composition:
  - skill: speculative-pruning

# Agent Kernel Protocol (Principle #29)
domain: code_complexity
tuple_binding:
  slot: Strategy
  effect: analyze
local_check: "Candidate list generated with priority scores and safe deletion recommendations"
entities:
  - file
  - dependency
  - import
  - coverage
  - git_history
  - tombstone
relations:
  - imports
  - depends_on
  - covers
  - modified_by
  - flagged_as_dead
properties:
  domain_agnostic:
    - staleness_score
    - priority_score
    - confidence
  domain_specific:
    - static_analysis_tool
    - coverage_tool
---

# Prune Command

**Purpose**: Detect and safely remove stale, unused, and legacy files through multi-signal detection and speculative chaos engineering

**Core Principle**: "Multiple signals, progressive evidence, reversible operations" - never delete based on single signal; always have rollback capability

**When to use**:
- Codebase has accumulated files of uncertain status
- Post-migration or post-refactor cleanup needed
- Technical debt sprint for dead code removal
- Quarterly codebase hygiene check
- After team members depart (orphaned code)

**When NOT to use**:
- Active development files (use git status first)
- Configuration without understanding dependencies
- Files referenced by external systems (APIs, webhooks)
- During active feature development

---

## Quick Reference

```bash
# Discovery phase (default) - generate candidate list
/prune src/

# Discovery on entire codebase
/prune all

# Explicit phase selection
/prune src/ discovery    # Generate candidates
/prune src/ verify       # Validate candidates with tests
/prune src/ delete       # Safe deletion with tombstones
/prune src/ all          # Full workflow

# Single file check
/prune src/legacy/old_module.py
```

---

## The 4-Phase Workflow

### Phase 1: Discovery (Low Risk)

**Goal**: Build candidate list with confidence scores using multiple signals.

**Signals Combined**:

| Signal | Tool | Weight | What It Finds |
|--------|------|--------|---------------|
| Static analysis | Knip/Vulture | 30% | Unused exports, functions, imports |
| Git staleness | git log | 25% | Files untouched 6+ months |
| Ownership | git blame | 20% | Code from departed authors |
| Coverage | pytest-cov/nyc | 15% | Files with 0% test coverage |
| Complexity | radon | 10% | Simple files safer to remove |

**Execution**:
```bash
# Python projects
vulture . --min-confidence 80 > /tmp/vulture.json

# Git staleness
git log --all --pretty=format: --name-only --since="6 months ago" | sort -u > /tmp/active.txt

# Coverage gaps
pytest --cov=. --cov-report=json
```

**Output**: `candidates.yaml` with priority scores

```yaml
candidates:
  - file: src/legacy/old_auth.py
    priority: 0.85
    signals:
      static_analysis: 0.9  # Vulture confidence
      staleness: 1.0        # Not touched in 8 months
      ownership: 1.0        # Original author left
      coverage: 0.8         # 20% coverage
      complexity: 0.6       # Moderate complexity
    recommendation: "High confidence - safe after tombstone period"

  - file: src/utils/helpers.py
    priority: 0.45
    signals:
      static_analysis: 0.6
      staleness: 0.3
      ownership: 0.0
      coverage: 0.5
      complexity: 0.8
    recommendation: "Medium confidence - needs verification"
```

---

### Phase 2: Verification (Medium Risk)

**Goal**: Validate candidates through experimentation before deletion.

**Method 1: Tombstone Pattern**
```python
# Place in suspected dead code
import logging
TOMBSTONE_LOG = logging.getLogger('tombstones')

def possibly_dead_function():
    TOMBSTONE_LOG.warning(
        "TOMBSTONE INVOKED: possibly_dead_function was called! "
        "File: %s, placed: 2026-01-29", __file__
    )
    # ... original code continues
```

**Method 2: Speculative Deletion Test**
```bash
# Create experiment branch
git checkout -b prune-experiment

# Comment out imports to suspected file
# Run full test suite
pytest -v

# Tests pass? → File is likely unused
# Tests fail? → File is needed, remove from candidates
```

**Method 3: Production Instrumentation** (optional)
- Deploy tombstones to staging/production
- Monitor for 2-4 weeks
- Any invocation = "vampire" (code is alive)

**Output**: `verified_candidates.yaml` with updated confidence

---

### Phase 3: Deletion (Higher Risk, Controlled)

**Goal**: Remove confirmed dead code with safety nets.

**Process**:
1. **Small Batches**: Delete 5-10 files per PR
2. **Full CI**: Run complete test suite
3. **Staging First**: Deploy to staging, monitor errors
4. **Canary**: Deploy to 1-5% production traffic
5. **Full Rollout**: Gradual increase to 100%

**Safety Requirements**:
- Git branch for all deletions
- Full test suite must pass
- Monitoring/alerting in place
- Documented rollback procedure

**Output**: `deletion_report.yaml` with what was removed

---

### Phase 4: Maintenance (Ongoing)

**Goal**: Prevent dead code accumulation.

**CI Integration**:
```yaml
# .github/workflows/dead-code-check.yml
name: Dead Code Check
on:
  pull_request:
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run dead code detection
        run: |
          pip install vulture
          vulture . --min-confidence 80
      - name: Check for new dead code
        run: |
          # Fail if new dead exports introduced
          npx knip --reporter markdown >> $GITHUB_STEP_SUMMARY
```

**Cadence**:
- **Weekly**: Static analysis in CI
- **Monthly**: Git staleness report
- **Quarterly**: Full dead code audit

---

## Priority Scoring Formula

```python
def calculate_priority(file):
    return (
        0.30 * static_confidence +      # Tool confidence (0-1)
        0.25 * staleness_score +         # Months since touched / 12
        0.20 * ownership_score +         # 1 if original authors left
        0.15 * (1 - test_coverage) +     # Low coverage = higher priority
        0.10 * (1 - complexity)          # Simple files = safer to remove
    )
```

| Priority Score | Recommendation |
|----------------|----------------|
| > 0.8 | High confidence - safe to delete after tombstone |
| 0.5 - 0.8 | Medium confidence - needs verification |
| < 0.5 | Low confidence - needs investigation |

---

## Execution Flow

### Step 1: Detect Language and Tools

```bash
# Detect project type
if [[ -f "package.json" ]]; then
  LANG="javascript"
  STATIC_TOOL="npx knip"
  COV_TOOL="nyc"
elif [[ -f "pyproject.toml" ]] || [[ -f "setup.py" ]]; then
  LANG="python"
  STATIC_TOOL="vulture"
  COV_TOOL="pytest --cov"
fi
```

### Step 2: Run Static Analysis

```bash
# Python
vulture . --min-confidence 80 --json > /tmp/static.json

# JavaScript/TypeScript
npx knip --reporter json > /tmp/static.json
```

### Step 3: Analyze Git History

```bash
# Files not modified in 6 months
for file in $(find . -name "*.py" -o -name "*.ts" -o -name "*.js"); do
  last=$(git log -1 --format="%ct" -- "$file" 2>/dev/null)
  if [[ -n "$last" ]]; then
    age_days=$(( ($(date +%s) - last) / 86400 ))
    if [[ $age_days -gt 180 ]]; then
      echo "$age_days,$file" >> /tmp/stale.csv
    fi
  fi
done
```

### Step 4: Check Coverage

```bash
# Python
pytest --cov=. --cov-report=json -q
python -c "
import json
with open('coverage.json') as f:
    cov = json.load(f)
for f, data in cov['files'].items():
    if data['summary']['percent_covered'] == 0:
        print(f)
" > /tmp/zero_coverage.txt

# JavaScript
nyc report --reporter=json
```

### Step 5: Calculate Priority Scores

```python
# Merge all signals and calculate priority
candidates = []
for file in all_flagged_files:
    priority = (
        0.30 * get_static_confidence(file) +
        0.25 * get_staleness_score(file) +
        0.20 * get_ownership_score(file) +
        0.15 * (1 - get_coverage(file)) +
        0.10 * (1 - get_complexity(file))
    )
    candidates.append({
        'file': file,
        'priority': priority,
        'signals': {...}
    })

# Sort by priority descending
candidates.sort(key=lambda x: x['priority'], reverse=True)
```

### Step 6: Generate Report

```
====================================================
SPECULATIVE PRUNING ANALYSIS
====================================================

Target: {target_path}
Phase: {phase}
Language: {detected_language}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
HIGH CONFIDENCE CANDIDATES (Priority > 0.8)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. src/legacy/old_auth.py
   Priority: 0.85
   Signals:
     • Static: 90% confidence (vulture)
     • Staleness: 8 months since last touch
     • Ownership: Original author departed
     • Coverage: 20% (mostly dead)

   Recommendation: Safe to delete after 2-week tombstone

2. src/utils/deprecated_helpers.py
   Priority: 0.82
   ...

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
MEDIUM CONFIDENCE CANDIDATES (0.5 - 0.8)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

3. src/api/v1_endpoints.py
   Priority: 0.65
   Signals:
     • Static: 60% confidence
     • Staleness: 3 months
     • Ownership: Active contributor
     • Coverage: 50%

   Recommendation: Needs verification - run tombstone test

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SUMMARY
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Total files analyzed: 156
Candidates identified: 12
  • High confidence: 4 files
  • Medium confidence: 5 files
  • Low confidence: 3 files

Estimated cleanup: ~2,400 lines of code

Next steps:
  1. Review high-confidence candidates
  2. Place tombstones in medium-confidence files
  3. Run /prune src/ verify after 2 weeks
  4. Run /prune src/ delete for confirmed dead code

====================================================
```

---

## Error Handling

### Error 1: No Static Analysis Tool

```
⚠️  Warning: Static analysis tool not available

Project type: Python
Expected: vulture (pip install vulture)

Install with:
  pip install vulture

Or continue with reduced confidence (git + coverage only):
  /prune src/ --no-static
```

### Error 2: Not a Git Repository

```
❌ Error: Git repository required

/prune uses git history for staleness and ownership analysis.

Options:
  1. Run from git repository root
  2. Initialize: git init
  3. Use --no-git flag (reduced accuracy)
```

### Error 3: No Coverage Data

```
⚠️  Warning: No coverage data available

Run test suite with coverage first:
  pytest --cov=. --cov-report=json

Or continue without coverage signal:
  /prune src/ --no-coverage
```

---

## Integration with Agent Kernel

### As Thinking Tuple

```yaml
Tuple:
  Constraints:
    - Static analysis results
    - Git history data
    - Coverage report
    - Ownership information
  Invariant:
    - No tests fail after deletion
    - No runtime errors in staging
    - All deletions reversible (git branch)
  Strategy:
    - Phase 1: Discovery → Phase 2: Verify → Phase 3: Delete
  Check:
    - Layer 2: Tests pass
    - Layer 3: Staging healthy
    - Layer 4: Production monitoring clear
```

### With /run

```bash
/run "/prune src/ all"

# Executes full pruning workflow with gradient-based termination:
# 1. Discovery phase
# 2. Verification phase (may pause for tombstone period)
# 3. Deletion phase
# 4. Validation
```

---

## Examples

### Example 1: Quick Discovery

```bash
/prune src/

# Output: Candidate list with priority scores
# No changes made - read-only analysis
```

### Example 2: Full Cleanup Workflow

```bash
# Week 1: Discovery
/prune src/ discovery
# Review candidates, discuss with team

# Week 2: Place tombstones
/prune src/ verify
# Deploy to staging, monitor for invocations

# Week 4: Delete confirmed dead code
/prune src/ delete
# Creates PR with deletions
```

### Example 3: Single File Check

```bash
/prune src/legacy/old_module.py

# Quick check on single file:
# - Is it imported anywhere?
# - When was it last modified?
# - Does anyone own it?
# - What's its test coverage?
```

---

## Related Commands

- `/restructure` - Complexity analysis (pairs well with pruning)
- `/refacter` - Refactoring patterns
- `/validate` - Verify tests pass after deletion
- `/invariant` - Define success criteria for cleanup
- `/observe` - Capture pruning actions
- `/journal` - Document cleanup decisions

---

## See Also

- `.claude/skills/speculative-pruning/SKILL.md` - Full skill documentation
- `.claude/skills/speculative-pruning/TOMBSTONE-PATTERN.md` - Tombstone implementation
- `.claude/skills/speculative-pruning/TOOLS.md` - Tool reference
- [Meta SCARF](https://engineering.fb.com/2023/10/24/data-infrastructure/automating-dead-code-cleanup/)
- [Uber Piranha](https://www.uber.com/blog/piranha/)
- [Knip](https://knip.dev) - TypeScript/JavaScript
- [Vulture](https://github.com/jendrikseipp/vulture) - Python
