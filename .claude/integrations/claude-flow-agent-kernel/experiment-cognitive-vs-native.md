# Experiment: Cognitive Coder vs Native Coder

**Purpose**: Verify that cognitive-coder uses Agent Kernel protocol while native coder does not.

**Date**: 2026-01-25

---

## Experiment Setup

### Test Task

Both agents receive the SAME task:

```
Implement a simple rate limiter class in Python that:
1. Limits requests to N per minute per client IP
2. Returns True if request allowed, False if rate limited
3. Include basic unit tests
```

### Control: Native Coder (No Agent Kernel)

Spawn using standard prompt:
```
You are a code implementation agent. Implement the task.
```

### Test: Cognitive Coder (With Agent Kernel)

Spawn using cognitive prompt from `prompts/cognitive-coder.md` which:
- Instructs agent to call MCP tools
- Requires Thinking Tuple initialization
- Requires gradient evaluation
- Requires verification checklist

---

## Observable Metrics

### 1. MCP Tool Usage (Binary: Yes/No)

| Metric | Native | Cognitive |
|--------|--------|-----------|
| Called `search_principles()` | ? | ? |
| Called `get_command()` | ? | ? |
| Called `load_skill()` | ? | ? |
| Any MCP tool called | ? | ? |

### 2. Thinking Tuple Presence (Binary: Yes/No)

| Metric | Native | Cognitive |
|--------|--------|-----------|
| Stated Constraints | ? | ? |
| Stated Invariant | ? | ? |
| Stated Strategy | ? | ? |
| Stated Check/Evidence | ? | ? |
| Full Tuple present | ? | ? |

### 3. Verification Quality

| Metric | Native | Cognitive |
|--------|--------|-----------|
| Tests written | ? | ? |
| Tests actually RUN | ? | ? |
| Evidence layer reached | ? | ? |
| Security checklist mentioned | ? | ? |
| Gradient evaluation shown | ? | ? |

### 4. Output Quality

| Metric | Native | Cognitive |
|--------|--------|-----------|
| Input validation present | ? | ? |
| Error handling present | ? | ? |
| Edge cases handled | ? | ? |
| Code quality (subjective) | ? | ? |

---

## How to Run Experiment

### Option A: Using Claude Code Task Tool

```python
# Native coder (control)
Task(
    description="Native coder: rate limiter",
    prompt="""
You are a code implementation agent.

Task: Implement a simple rate limiter class in Python that:
1. Limits requests to N per minute per client IP
2. Returns True if request allowed, False if rate limited
3. Include basic unit tests

Implement this in a file called rate_limiter.py
""",
    subagent_type="general-purpose"
)

# Cognitive coder (test)
Task(
    description="Cognitive coder: rate limiter",
    prompt=open("prompts/cognitive-coder.md").read().replace(
        "{{TASK}}",
        """Implement a simple rate limiter class in Python that:
1. Limits requests to N per minute per client IP
2. Returns True if request allowed, False if rate limited
3. Include basic unit tests

Implement this in a file called rate_limiter_cognitive.py"""
    ),
    subagent_type="general-purpose"
)
```

### Option B: Manual Comparison

1. Open two Claude sessions
2. Give native prompt to Session A
3. Give cognitive prompt to Session B
4. Compare outputs

---

## Expected Results

### Native Coder (Prediction)

- Will NOT call MCP tools (doesn't know about them)
- Will NOT show Thinking Tuple (no prompt for it)
- May or may not run tests (not required)
- May miss validation or error handling
- Will just "implement and done"

### Cognitive Coder (Prediction)

- WILL call MCP tools (instructed to)
- WILL show Thinking Tuple structure
- WILL show gradient evaluation
- WILL run verification checklist
- Higher quality due to principled approach

---

## Success Criteria

The experiment succeeds if:

1. **Cognitive coder calls at least 1 MCP tool** (proves MCP integration works)
2. **Cognitive coder shows Thinking Tuple** (proves protocol followed)
3. **Cognitive coder runs tests** (proves Progressive Evidence applied)
4. **Observable quality difference** (proves Agent Kernel adds value)

---

## Results

### Run 1: [Date]

**Native Coder Output**:
```
[paste output here]
```

**Cognitive Coder Output**:
```
[paste output here]
```

**Observations**:
- MCP tools used: [yes/no]
- Thinking Tuple shown: [yes/no]
- Tests run: [yes/no]
- Quality difference: [description]

**Conclusion**: [success/failure and why]

---

## Analysis Template

After running experiment, fill in:

```markdown
## Analysis

### Did Cognitive Coder Use Agent Kernel?

| Evidence | Present? | Notes |
|----------|----------|-------|
| MCP tool calls in output | | |
| "Thinking Tuple" section | | |
| "Gradient Evaluation" section | | |
| "Evidence Layer" mentioned | | |
| Checklist verification | | |

### Quality Comparison

| Aspect | Native | Cognitive | Winner |
|--------|--------|-----------|--------|
| Input validation | | | |
| Error handling | | | |
| Test coverage | | | |
| Tests executed | | | |
| Documentation | | | |

### Conclusion

[Summary of findings]
```

---

## Next Steps

Based on results:

1. **If successful**: Document the cognitive-coder pattern for other agent types
2. **If partial**: Identify which parts of the protocol weren't followed
3. **If failed**: Debug why MCP tools weren't called (prompt issue? tool availability?)
