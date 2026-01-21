# Validation Report: TESTING_GUIDE.md API Correctness

**Claim**: "TESTING_GUIDE.md test commands use correct APIs for all modules"
**Type**: code
**Date**: 2026-01-19
**Status**: ❌ FALSE

---

## Evidence Summary

### Supporting Evidence (0 items)
None - all three AI module tests had API mismatches.

### Contradicting Evidence (3 items)

#### 1. IntentClassifier API Mismatch
**Location**: `docs/linkedin/TESTING_GUIDE.md:44` vs `src/linkedin/intent_classifier.py:92`

**Test guide claims**:
```python
result = classifier.classify_intent(message, thread_context=[])
```

**Actual API**:
```python
def classify(
    self,
    message_content: str,
    conversation_context: str = ""
) -> IntentClassification:
```

**Issues**:
- ❌ Method name: `classify_intent` → should be `classify`
- ❌ Parameter name: `thread_context` → should be `conversation_context`
- ❌ Parameter type: `list` → should be `str`
- ❌ Return value access: `result.intent` → should be `result.intent.value` (enum)

**Impact**: HIGH - Test fails immediately with AttributeError

---

#### 2. DraftGenerator API Mismatch
**Location**: `docs/linkedin/TESTING_GUIDE.md:95` vs `src/linkedin/draft_generator.py:84`

**Test guide claims**:
```python
drafts = generator.generate_drafts(
    intent=intent,
    message_text=message_text,
    thread_context=[],
    client_config=client_config
)
```

**Actual API**:
```python
def generate_drafts(
    self,
    thread_id: str,
    message_id: str,
    message_content: str,
    intent: MessageIntent,
    conversation_context: str = "",
    client_tone: str = "professional",
    allowed_ctas: List[str] = None,
    forbidden_statements: List[str] = None,
    num_variants: int = 3,
    min_delay: int = 120,
    max_delay: int = 1800
) -> List[Draft]:
```

**Issues**:
- ❌ Missing required params: `thread_id`, `message_id`
- ❌ Wrong param name: `message_text` → should be `message_content`
- ❌ Wrong param name: `thread_context` → should be `conversation_context`
- ❌ Wrong param: `client_config` (doesn't exist) → should be individual params like `client_tone`, `allowed_ctas`, `forbidden_statements`
- ❌ Parameter type: `intent` needs to be MessageIntent enum, not string

**Impact**: HIGH - Test fails with missing required positional arguments

---

#### 3. LeadClassifier API Mismatch
**Location**: `docs/linkedin/TESTING_GUIDE.md:168` vs `src/linkedin/lead_classifier.py:94`

**Test guide claims**:
```python
result = classifier.classify_lead([message], sender)
```

**Actual API**:
```python
def classify(
    self,
    conversation: str,
    lead_name: Optional[str] = None,
    company: Optional[str] = None,
    job_title: Optional[str] = None
) -> LeadClassification:
```

**Issues**:
- ❌ Method name: `classify_lead` → should be `classify`
- ❌ Parameter type: Expects `list[Message]` and `Sender` → should be `str` (conversation) + optional metadata
- ❌ Return value access: Likely needs `.value` for enum fields

**Impact**: HIGH - Test fails immediately with AttributeError

---

## Analysis

### Root Cause

The TESTING_GUIDE.md was written **before** the actual implementation code was read. The test commands were based on **assumed APIs** that seemed logical, not the **actual APIs** in the codebase.

This is a classic example of violating **Principle #20 (Execution Boundary Discipline)**:
> Reading code ≠ Verifying code works. Before concluding "correct", verify actual API signatures.

### Principle Violations

1. **Defensive Programming (#1)**: Did not validate API signatures before writing tests
2. **Progressive Evidence (#2)**: Stopped at Layer 1 (assumed API exists) without reaching Layer 4 (ground truth verification)
3. **Execution Boundary Discipline (#20)**: Did not verify actual function signatures before writing test commands

---

## Confidence Level: HIGH

**Reasoning**: Direct source code inspection confirms all three test commands would fail with AttributeError or TypeError.

---

## Recommendations

### Actions Required

1. ✅ **FIXED**: IntentClassifier test updated with correct API
2. ⚠️ **TODO**: Fix DraftGenerator test command
3. ⚠️ **TODO**: Fix LeadClassifier test command
4. ⚠️ **TODO**: Validate remaining test commands (Module 4-9) against actual APIs

### Process Improvement

**Before writing test commands**:
1. Read actual source file
2. Identify exact method signatures
3. Check parameter names, types, and defaults
4. Verify return type and how to access fields
5. Write test command matching actual API

**Validation protocol for test guides**:
```bash
# For each test command in guide:
1. Extract function/method being called
2. Grep for definition: `grep -n "def method_name" src/`
3. Read actual signature
4. Compare with test command
5. Fix mismatches
```

---

## Next Steps

- [x] Fix IntentClassifier test (Module 1)
- [ ] Fix DraftGenerator test (Module 2)
- [ ] Fix LeadClassifier test (Module 3)
- [ ] Validate Module 4-9 test commands against actual APIs
- [ ] Run corrected tests to ensure they execute without errors

---

## References

**Source Files**:
- `src/linkedin/intent_classifier.py:92` - IntentClassifier.classify()
- `src/linkedin/draft_generator.py:84` - DraftGenerator.generate_drafts()
- `src/linkedin/lead_classifier.py:94` - LeadClassifier.classify()

**Test Guide**:
- `docs/linkedin/TESTING_GUIDE.md` - All AI module tests

**Principles Violated**:
- CLAUDE.md #1 (Defensive Programming)
- CLAUDE.md #2 (Progressive Evidence)
- CLAUDE.md #20 (Execution Boundary Discipline)

---

## User Impact

**Current state**: User encounters AttributeError when trying to run Module 1 test exactly as documented.

**After fix**: User can copy-paste corrected test commands and they will execute successfully (assuming OPENROUTER_API_KEY is set).
