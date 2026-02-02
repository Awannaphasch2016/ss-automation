---
name: speculative-pruning
description: Detect and remove stale, unused, and legacy files through speculative chaos engineering techniques

# Agent Kernel Protocol (Principle #29)
domain: code_complexity
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Tests pass after deletion, no runtime errors in staging/production"
entities:
  - file
  - codebase
  - test_suite
  - deployment
  - tombstone
relations:
  - file_unused_by_codebase
  - test_validates_file
  - file_deployed_to_environment
  - tombstone_monitors_file
---

# Speculative Pruning

**Focus**: Safely identify and remove dead code, stale files, and unused dependencies through multi-signal detection and controlled experimentation.

**Source**: Research synthesis from Meta SCARF, Uber Piranha, Google deprecation patterns, and chaos engineering principles.

---

## When to Use This Skill

Use speculative-pruning when:
- Codebase has accumulated files you're unsure are still used
- Uncertainty about what can safely be deleted
- Legacy code from departed team members
- Post-migration cleanup needed
- Technical debt reduction sprint

**DO NOT use for:**
- Active development files (check git history first)
- Configuration files without understanding dependencies
- Files referenced by external systems (APIs, webhooks)

---

## Core Principles

### 1. Multi-Signal Detection
No single method is reliable. Combine signals:

| Signal | Confidence | False Positive Risk |
|--------|------------|---------------------|
| Static analysis (unused exports) | Medium | Dynamic imports missed |
| Git staleness (untouched 6+ months) | Low | Stable code flagged |
| 0% test coverage | Medium | Untested ≠ unused |
| Runtime instrumentation | High | Requires production access |
| Speculative deletion + tests | Highest | Time consuming |

### 2. Progressive Evidence (Principle #2)
Strengthen evidence before deletion:
- **Layer 1**: Static analysis says unused
- **Layer 2**: Git history confirms staleness
- **Layer 3**: Tests pass without it
- **Layer 4**: Production instrumentation confirms no calls

### 3. Reversible Operations First
Always have rollback capability:
- Git branch for deletion experiments
- Tombstone pattern before hard delete
- Canary deployment before full rollout

---

## Quick Decision Tree

```
Is file potentially unused?
│
├─ Run static analysis (Knip/Vulture)
│   └─ Flagged? → Continue
│   └─ Not flagged? → STOP (file is used)
│
├─ Check git history
│   └─ Touched in last 6 months? → STOP (actively maintained)
│   └─ Stale? → Continue
│
├─ Check test coverage
│   └─ Has coverage? → Investigate dependencies
│   └─ 0% coverage? → Continue
│
├─ Speculative deletion test
│   └─ Tests fail? → STOP (file is needed)
│   └─ Tests pass? → Continue
│
└─ SAFE TO DELETE (with tombstone period)
```

---

## The 4-Phase Pruning Workflow

### Phase 1: Discovery (Low Risk)

**Goal**: Build candidate list with confidence scores.

```bash
# Python projects
vulture . --min-confidence 80

# TypeScript/JavaScript projects
npx knip

# Git staleness (files untouched 6+ months)
find . -name "*.py" -exec sh -c '
  last=$(git log -1 --format="%ct" -- "$1" 2>/dev/null)
  if [ -n "$last" ]; then
    age=$(( ($(date +%s) - last) / 86400 ))
    [ $age -gt 180 ] && echo "$age days: $1"
  fi
' _ {} \;

# Test coverage gaps
pytest --cov=. --cov-report=term-missing | grep "0%"
```

**Output**: `candidates.yaml` with priority scores.

### Phase 2: Verification (Medium Risk)

**Goal**: Validate candidates through experimentation.

**Tombstone Pattern**:
```python
# Place in suspected dead code
import logging
TOMBSTONE_LOG = logging.getLogger('tombstones')

def possibly_dead_function():
    TOMBSTONE_LOG.warning(
        "TOMBSTONE: possibly_dead_function was called! "
        "File: %s, placed: 2026-01-29", __file__
    )
    # ... original code
```

**Speculative Deletion Test**:
```bash
# Create experiment branch
git checkout -b prune-experiment

# Comment out suspected file imports
# Run full test suite
pytest -v

# If tests pass, file is likely safe to delete
# If tests fail, file is needed
```

### Phase 3: Safe Deletion (Higher Risk, Controlled)

**Goal**: Remove confirmed dead code with safety nets.

1. **Small Batches**: Delete 5-10 files per PR
2. **Full CI**: Run complete test suite
3. **Staging First**: Deploy to staging, monitor
4. **Canary**: Deploy to 1-5% traffic, monitor errors
5. **Full Rollout**: Gradual increase to 100%

### Phase 4: Maintenance (Ongoing)

**Goal**: Prevent dead code accumulation.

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
      - run: npx knip --reporter markdown >> $GITHUB_STEP_SUMMARY
```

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

## Tool Reference

### Static Analysis

| Tool | Language | Install | Usage |
|------|----------|---------|-------|
| **Knip** | TS/JS | `npm i -D knip` | `npx knip` |
| **Vulture** | Python | `pip install vulture` | `vulture . --min-confidence 80` |
| **depcheck** | npm deps | `npm i -g depcheck` | `depcheck` |
| **Weeder** | Haskell | Stack | `stack exec weeder` |

### Git Analysis

```bash
# Files not touched in N days
git log --all --pretty=format: --name-only --since="6 months ago" | sort -u > active.txt
find . -name "*.py" | sort > all.txt
comm -23 all.txt active.txt > stale.txt

# Files from departed authors
git log --all --format='%ae' -- <file> | sort -u
# Cross-reference with current team
```

### Coverage Analysis

```bash
# Python
pytest --cov=. --cov-report=json
python -c "
import json
with open('coverage.json') as f:
    cov = json.load(f)
for f, data in cov['files'].items():
    if data['summary']['percent_covered'] == 0:
        print(f'0% coverage: {f}')
"

# JavaScript
nyc report --reporter=json
```

---

## Industry Examples

### Meta SCARF
- **Result**: 104M+ lines deleted
- **Approach**: Multi-signal detection, automated cleanup PRs
- **Key**: Garbage collection of circular dead code

### Uber Piranha
- **Result**: 250K+ lines, 5K stale feature flags
- **Approach**: Automated feature flag cleanup
- **Key**: Weekly cadence, assigned to flag authors

### Google
- **Approach**: Visibility whitelists prevent new deps on deprecated code
- **Key**: Build system enforcement

---

## File Organization

```
.claude/skills/speculative-pruning/
├── SKILL.md              # This file
├── TOOLS.md              # Detailed tool usage
├── TOMBSTONE-PATTERN.md  # Tombstone implementation
├── WORKFLOW.md           # Step-by-step workflow
└── scripts/
    ├── analyze_staleness.py    # Git history analyzer
    ├── priority_scorer.py      # Candidate prioritization
    └── tombstone_report.py     # Tombstone status checker
```

---

## Integration with Agent Kernel

### As `/prune` Command

```yaml
# In commands/metadata.yaml
prune:
  type: spec_command
  dslp: code_complexity  # Reuses complexity analysis
  operation: analyze
  slot: Strategy
  description: "Identify and safely remove stale/unused code"
  execution_hints:
    parallelizable: true
    benefits_from_multiple_perspectives: true
    max_agents: 4
    model_preference: haiku
    rationale: "Parallel analysis of different file categories"
```

### Workflow with Thinking Tuple

```
/prune "clean up legacy auth module"

Tuple:
  Constraints:
    - Static analysis results (Vulture output)
    - Git staleness data
    - Coverage gaps
  Invariant:
    - No tests fail after deletion
    - No runtime errors in staging
  Strategy:
    - Phase 1: Discovery → Phase 2: Verify → Phase 3: Delete
  Check:
    - Tests pass (Layer 2)
    - Staging healthy (Layer 3)
    - Production healthy (Layer 4)
```

---

## References

- [Meta SCARF](https://engineering.fb.com/2023/10/24/data-infrastructure/automating-dead-code-cleanup/)
- [Uber Piranha](https://www.uber.com/blog/piranha/)
- [Knip](https://knip.dev)
- [Vulture](https://github.com/jendrikseipp/vulture)
- [PHP Tombstone](https://github.com/scheb/tombstone)
- [Code Lifetime Research](https://github.com/dspinellis/code-lifetime)
