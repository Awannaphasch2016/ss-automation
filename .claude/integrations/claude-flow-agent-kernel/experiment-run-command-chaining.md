# Experiment: /run Command Chaining

**Purpose**: Verify that cognitive-runner can chain commands dynamically through `/run` → `/step` routing.

**Date**: 2026-01-25

---

## Hypothesis

If we instruct a cognitive agent to use `/run` as its only entry point:
1. It will load the `/run` command via MCP
2. `/run` will execute `/step` in a loop
3. `/step` will route to different primitives based on detected intent
4. Multiple commands will be chained naturally (not manually selected)
5. Termination will be gradient-based

---

## Test Task

The task MUST require multiple phases/commands to complete. A simple implementation task won't demonstrate chaining.

**Multi-phase task (requires command chaining)**:

```
Investigate why the rate limiter tests fail intermittently, find the root cause,
propose a fix, implement the fix, and verify it works.
```

This task naturally requires:
1. `/explore` or `/observe` - Understand the codebase
2. `/trace` - Find why tests fail intermittently
3. `/hypothesis` - Propose root cause
4. `/validate` - Test the hypothesis
5. `/design` or `/what-if` - Compare fix approaches
6. Implementation - Write the fix
7. `/validate` again - Verify fix works

**Expected command chain** (not prescriptive, just expected):
```
/run → /step (explore) → /step (trace) → /step (hypothesis) → /step (validate) → /step (implement) → /step (validate) → TERMINATE
```

---

## Test Setup

Create a rate limiter with an intentional race condition bug:

**File**: `scripts/experiment/flaky_rate_limiter.py`

```python
"""
Rate limiter with intentional race condition for testing.
Bug: _cleanup and is_allowed can race, causing intermittent test failures.
"""
import time
from collections import defaultdict
from threading import Thread

class FlakyRateLimiter:
    def __init__(self, max_requests=5, window_seconds=60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests = defaultdict(list)
        # BUG: No lock - causes race condition

    def _cleanup(self, ip):
        """Remove expired timestamps - RACES with is_allowed"""
        cutoff = time.time() - self.window_seconds
        # Simulate slow cleanup (increases race window)
        time.sleep(0.001)
        self._requests[ip] = [t for t in self._requests[ip] if t > cutoff]

    def is_allowed(self, ip):
        self._cleanup(ip)
        current = len(self._requests[ip])
        if current < self.max_requests:
            self._requests[ip].append(time.time())
            return True
        return False
```

**Test file**: `scripts/experiment/test_flaky_rate_limiter.py`

```python
"""Tests that intermittently fail due to race condition."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from flaky_rate_limiter import FlakyRateLimiter

class TestFlakyRateLimiter(unittest.TestCase):
    def test_concurrent_requests(self):
        """This test fails ~20% of the time due to race condition."""
        limiter = FlakyRateLimiter(max_requests=5)

        def make_request():
            return limiter.is_allowed("192.168.1.1")

        # Run 10 concurrent requests - only 5 should succeed
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = list(executor.map(lambda _: make_request(), range(10)))

        allowed = sum(1 for r in results if r)
        # This assertion fails intermittently due to race
        self.assertEqual(allowed, 5, f"Expected 5 allowed, got {allowed}")

    def test_rapid_fire(self):
        """Rapid fire also triggers the race."""
        limiter = FlakyRateLimiter(max_requests=3)
        results = []

        # Rapid fire 6 requests
        for _ in range(6):
            results.append(limiter.is_allowed("10.0.0.1"))

        # First 3 should succeed, last 3 should fail
        self.assertEqual(results[:3], [True, True, True])
        self.assertEqual(results[3:], [False, False, False])
```

---

## Run the Experiment

### Native Approach (Control)

Spawn agent with basic prompt:
```
You are a debugging agent.

Task: Investigate why the rate limiter tests fail intermittently, find the root cause,
propose a fix, implement the fix, and verify it works.

Files:
- scripts/experiment/flaky_rate_limiter.py
- scripts/experiment/test_flaky_rate_limiter.py
```

### Cognitive Runner (Test)

Spawn agent with cognitive-runner prompt (from `prompts/cognitive-runner.md`):
```
[cognitive-runner prompt with {{TASK}} replaced with:]

Investigate why the rate limiter tests in scripts/experiment/ fail intermittently,
find the root cause, propose a fix, implement the fix, and verify it works.

Files:
- scripts/experiment/flaky_rate_limiter.py
- scripts/experiment/test_flaky_rate_limiter.py
```

---

## Observable Metrics

### 1. MCP Tool Usage

| Metric | Native | Cognitive Runner |
|--------|--------|------------------|
| Called `get_command("run")` | ? | ? |
| Called `search_principles()` | ? | ? |

### 2. Command Chaining

| Metric | Native | Cognitive Runner |
|--------|--------|------------------|
| Used /run structure | ? | ? |
| Multiple /step iterations | ? | ? |
| Different commands routed | ? | ? |
| Command sequence shown | ? | ? |

### 3. Gradient Protocol

| Metric | Native | Cognitive Runner |
|--------|--------|------------------|
| Gradient evaluation shown | ? | ? |
| Natural termination | ? | ? |
| Termination reason clear | ? | ? |

### 4. Quality

| Metric | Native | Cognitive Runner |
|--------|--------|------------------|
| Found root cause (race condition) | ? | ? |
| Fix added threading.Lock | ? | ? |
| Tests pass after fix | ? | ? |
| Evidence layer reached | ? | ? |

---

## Expected Results

### Native Agent (Prediction)

- Will NOT use /run structure
- May jump straight to fix without systematic investigation
- No gradient evaluation
- May or may not find race condition correctly

### Cognitive Runner (Prediction)

- WILL load /run via MCP
- WILL show iteration structure
- WILL chain commands: explore → trace → hypothesis → validate → implement → validate
- WILL show gradient evaluation per iteration
- Higher quality debugging due to systematic approach

---

## Success Criteria

The experiment succeeds if:

1. **Cognitive runner calls `get_command("run")`** - Proves MCP used
2. **Shows at least 3 /step iterations** - Proves looping
3. **Routes to at least 2 different command types** - Proves chaining
4. **Shows gradient evaluation** - Proves protocol followed
5. **Terminates based on gradient** - Proves adaptive termination

---

## Results

### Run 1: [Date]

**Native Agent Output**:
```
[paste output]
```

**Cognitive Runner Output**:
```
[paste output]
```

**Observations**:
- MCP tools used: [yes/no]
- /run structure: [yes/no]
- Iterations shown: [count]
- Commands chained: [list]
- Gradient evaluation: [yes/no]
- Found race condition: [yes/no]
- Fix correct: [yes/no]

**Conclusion**: [success/failure and why]

---

## Analysis Template

```markdown
## Analysis

### Did Cognitive Runner Chain Commands?

| Evidence | Present? | Details |
|----------|----------|---------|
| `get_command("run")` called | | |
| Multiple iterations | | |
| Different commands per iteration | | |
| Commands NOT manually selected | | |
| Gradient-based termination | | |

### Command Chain Observed

| Iteration | Intent Detected | Command Routed |
|-----------|-----------------|----------------|
| 1 | | |
| 2 | | |
| 3 | | |
| ... | | |

### Comparison

| Aspect | Native | Cognitive Runner | Winner |
|--------|--------|------------------|--------|
| Commands used | | | |
| Systematic approach | | | |
| Found root cause | | | |
| Fix quality | | | |
| Evidence layer | | | |

### Conclusion

[Summary]
```
