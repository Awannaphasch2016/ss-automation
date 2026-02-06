# Speculative Pruning Guide

**Purpose**: Safely identify and remove dead code, stale files, and unused dependencies through multi-signal detection and controlled experimentation.

**Command**: `/prune`

**Related Skill**: `.claude/skills/speculative-pruning/`

---

## Overview

Speculative pruning combines multiple detection signals with chaos engineering principles to safely clean up codebases. The methodology:

1. **Multi-Signal Detection**: Combines static analysis, git history, coverage, and ownership data
2. **Progressive Evidence**: Builds confidence through multiple verification layers
3. **Reversible Operations**: Tombstone pattern before hard deletion
4. **Controlled Rollout**: Staging → canary → production

---

## The Problem

Codebases accumulate dead code over time:

- **Legacy modules** from deprecated features
- **Orphaned code** from departed team members
- **Unreachable code** after refactoring
- **Unused dependencies** that bloat bundles

**Why it's hard to clean up**:
- Fear of breaking something
- No single reliable detection method
- Dynamic imports/reflection hide dependencies
- Tests may not cover all code paths

---

## The Solution: Multi-Signal Detection

No single signal is reliable. Combine signals for confidence:

| Signal | Tool | Confidence | Limitation |
|--------|------|------------|------------|
| **Static analysis** | Knip, Vulture | Medium | Misses dynamic imports |
| **Git staleness** | git log | Low | Stable code appears dead |
| **Test coverage** | pytest-cov, nyc | Medium | Untested ≠ unused |
| **Ownership** | git blame | Medium | Team changes ≠ dead code |
| **Runtime** | Tombstones | High | Requires production access |

### Priority Scoring Formula

```python
priority = (
    0.30 * static_confidence +      # Tool confidence (0-1)
    0.25 * staleness_score +        # Months since touched / 12
    0.20 * ownership_score +        # 1 if original authors left
    0.15 * (1 - test_coverage) +    # Low coverage = higher priority
    0.10 * (1 - complexity)         # Simple files = safer to remove
)
```

| Priority | Confidence | Action |
|----------|------------|--------|
| > 0.8 | High | Safe after tombstone period |
| 0.5-0.8 | Medium | Needs verification |
| < 0.5 | Low | Needs investigation |

---

## The 4-Phase Workflow

### Phase 1: Discovery (Low Risk)

**Goal**: Generate candidate list without making changes.

```bash
/prune src/ discovery
```

**What happens**:
1. Run static analysis (Vulture/Knip)
2. Analyze git history (6+ months stale)
3. Check test coverage (0% coverage files)
4. Calculate priority scores

**Output**: `candidates.yaml`

---

### Phase 2: Verification (Medium Risk)

**Goal**: Validate candidates through experimentation.

```bash
/prune src/ verify
```

**Tombstone Pattern**:
```python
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

# Comment out suspected imports
# Run test suite
pytest -v

# Tests pass? → File likely unused
# Tests fail? → File needed
```

---

### Phase 3: Deletion (Higher Risk)

**Goal**: Remove confirmed dead code safely.

```bash
/prune src/ delete
```

**Process**:
1. Delete in small batches (5-10 files)
2. Run full CI/CD
3. Deploy to staging
4. Canary to 1-5% traffic
5. Full rollout

---

### Phase 4: Maintenance (Ongoing)

**Goal**: Prevent future accumulation.

```yaml
# .github/workflows/dead-code-check.yml
name: Dead Code Check
on: [pull_request]
jobs:
  check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npx knip --reporter markdown >> $GITHUB_STEP_SUMMARY
```

---

## Tool Reference

### Python

```bash
# Static analysis
pip install vulture
vulture . --min-confidence 80

# Coverage
pytest --cov=. --cov-report=json

# Complexity
pip install radon
radon cc . -a -s
```

### TypeScript/JavaScript

```bash
# Static analysis (recommended)
npm install -D knip
npx knip

# Unused dependencies
npm install -g depcheck
depcheck

# Coverage
npx nyc report --reporter=json
```

### Git Analysis

```bash
# Files not touched in 6 months
git log --all --pretty=format: --name-only --since="6 months ago" | sort -u > active.txt
find . -name "*.py" | sort > all.txt
comm -23 all.txt active.txt > stale.txt

# Files from specific author
git log --author="departed@example.com" --name-only --pretty=format: | sort -u
```

---

## Industry Examples

### Meta SCARF

**Result**: 104M+ lines deleted

**Approach**:
- Multi-signal detection
- Automated cleanup PRs
- Garbage collection of circular dead code

**Key Learning**: Handle interconnected dead code (A→B→C→A cycles)

### Uber Piranha

**Result**: 250K+ lines, 5K stale feature flags

**Approach**:
- Automated feature flag cleanup
- Weekly cadence
- PRs assigned to flag authors

**Key Learning**: Assign cleanup to code owners for accountability

### Google

**Approach**:
- Visibility whitelists prevent new dependencies
- Build system enforcement
- @deprecated annotations surface at review time

**Key Learning**: Prevention beats cure

---

## Integration with Agent Kernel

### With Thinking Tuple

```yaml
Tuple:
  Constraints:
    - Static analysis results (Vulture/Knip output)
    - Git history data (staleness, ownership)
    - Coverage reports (0% files)
  Invariant:
    - No tests fail after deletion
    - No runtime errors in staging
    - All deletions reversible
  Strategy:
    - Phase 1: Discovery
    - Phase 2: Verification
    - Phase 3: Deletion
  Check:
    - Layer 2: Tests pass
    - Layer 3: Staging healthy
    - Layer 4: Production monitoring clear
```

### With `/run`

```bash
/run "/prune src/ all"

# Executes full workflow with gradient termination:
# - Discovery phase
# - Verification (may pause for tombstone period)
# - Deletion phase
# - Validation
```

---

## Best Practices

### Do

- **Combine signals**: Never trust single detection method
- **Start small**: Delete 5-10 files per PR
- **Test first**: Run full suite before and after
- **Monitor**: Watch error rates after deployment
- **Document**: Record why files were deleted

### Don't

- **Trust static analysis alone**: Dynamic imports hide dependencies
- **Delete config files**: Understand external references first
- **Rush**: Allow tombstone period for runtime verification
- **Skip staging**: Always test in lower environment first

---

## Troubleshooting

### "Static analysis found nothing but I know there's dead code"

Dynamic imports, reflection, or framework magic may hide dependencies. Try:
1. Runtime instrumentation (tombstones)
2. Coverage analysis
3. Manual code review

### "Tests pass but production breaks"

Tests don't cover all paths. Next time:
1. Deploy to staging first
2. Use canary deployment
3. Monitor error rates

### "Can't determine if file is used"

When in doubt:
1. Add tombstone, monitor for 2-4 weeks
2. Ask original author (if available)
3. Trace imports manually
4. Keep file (better safe than sorry)

---

## References

- [Meta SCARF](https://engineering.fb.com/2023/10/24/data-infrastructure/automating-dead-code-cleanup/)
- [Uber Piranha](https://www.uber.com/blog/piranha/)
- [Knip](https://knip.dev) - TypeScript/JavaScript
- [Vulture](https://github.com/jendrikseipp/vulture) - Python
- [PHP Tombstone](https://github.com/scheb/tombstone) - Tombstone pattern
- [Code Lifetime Research](https://github.com/dspinellis/code-lifetime)

---

## See Also

- `/prune` command: `.claude/commands/prune.md`
- Speculative pruning skill: `.claude/skills/speculative-pruning/`
- Refactoring skill: `.claude/skills/refacter/`
- Code complexity analysis: `/restructure`
