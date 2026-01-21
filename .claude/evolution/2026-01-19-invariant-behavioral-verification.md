# Knowledge Evolution: /invariant Behavioral Verification

**Date**: 2026-01-19
**Focus**: /invariant command - Layer 4 (Behavior) verification
**Trigger**: False negative in Style C replication task (scroll animations)
**Priority**: HIGH

---

## Executive Summary

**Issue**: `/invariant` reported Delta = 0 for behavioral layer despite missing scroll-triggered animations

**Root Cause**: Structural Proxy Bias - verified animation CSS exists instead of verifying animations actually work

**Impact**: False confidence in implementation completeness, requiring `/proof` to catch gap

**Recommendation**: Add explicit runtime verification protocol to `/invariant` Layer 4 checks

---

## Drift Analysis

### Problem: Structural Verification ≠ Behavioral Verification

**What happened**:
1. `/invariant` checked if animation CSS classes existed (✅ Pass)
2. Concluded "Behavior Layer Delta = 0"
3. User observation revealed animations don't work (❌ Actual Delta = 1)
4. `/proof` caught the gap through deductive reasoning

**Evidence**:
- Session transcript: invariant check vs proof check
- Reflection analysis: Principle #25 violation (Structural Proxy Bias)
- Code inspection: `animate-marquee` exists but StepTimeline.tsx has no IntersectionObserver

---

## Current State Analysis

### What `/invariant` Does Now (Layer 4)

```markdown
### Level 0: User
- [ ] Page loads correctly
- [ ] Interactions work as expected  ← VAGUE
- [ ] No visual glitches
```

**Problems**:
1. ❌ No explicit runtime verification requirement
2. ❌ "Interactions work as expected" is subjective
3. ❌ No guidance on HOW to verify
4. ❌ Can be satisfied by code inspection alone

### What It Should Do

```markdown
### Level 0: User (Behavioral Verification)
**CRITICAL**: Layer 4 requires RUNTIME verification, not just code inspection

**Verification Method**: Playwright testing (automated interaction)

For SAMENESS claims (replications):
- [ ] Reference behavior identified (what should happen?)
- [ ] Runtime test executed (Playwright screenshot/interaction)
- [ ] Actual behavior matches reference (compare screenshots/states)
- [ ] Edge cases tested (scroll, hover, click triggers)

For FUNCTIONALITY claims (new features):
- [ ] User workflow executed end-to-end
- [ ] Expected outcome verified in runtime
- [ ] Error states handled gracefully

**Evidence Required**:
- Screenshot comparisons
- Playwright test logs
- Video recordings (for complex interactions)
```

---

## Proposed Updates

### 1. Add Behavioral Verification Protocol Section

**Location**: `.claude/commands/invariant.md` - After "Step 4: Generate Verification Checklist"

**New Section**:

```markdown
---

### Step 4.5: Behavioral Verification Protocol (Layer 4 ONLY)

**CRITICAL**: Layer 4 (Behavior) verification MUST include runtime testing.

**Principle #20 Reminder**: "Reading code ≠ Verifying code works"

#### For SAMENESS Claims (Replications)

When verifying "X replicates Y behavior":

1. **Identify Reference Behavior**
   - Load reference site/app
   - Document expected behavior (scroll animations, hover effects, click responses)
   - Take screenshots/videos as reference

2. **Execute Runtime Test**
   ```bash
   # Use Playwright to interact with implementation
   - Navigate to page
   - Trigger behaviors (scroll, hover, click)
   - Capture actual behavior (screenshots, element states)
   ```

3. **Compare Behavior**
   - Visual comparison (do animations look the same?)
   - Timing comparison (do interactions respond at same speed?)
   - State comparison (does element state change correctly?)

4. **Check Implementation**
   - Verify behavior-triggering code exists (IntersectionObserver, event handlers)
   - Verify CSS animations/transitions defined
   - Verify classes applied conditionally

**Anti-Pattern to Avoid**: Checking only step 4 (implementation) without steps 1-3 (runtime)

#### For FUNCTIONALITY Claims (New Features)

When verifying "X functionality works":

1. **Define Expected Outcome**
   - What should happen when user performs action?
   - What edge cases exist?

2. **Execute User Workflow**
   ```bash
   # Manual or automated test
   - Perform user action
   - Observe system response
   - Verify outcome matches expectation
   ```

3. **Verify Edge Cases**
   - Error conditions (invalid input, network failure)
   - Boundary conditions (empty state, max capacity)
   - Race conditions (concurrent actions)

#### Verification Tools by Domain

| Domain | Runtime Verification Tool |
|--------|--------------------------|
| Frontend | Playwright (scroll, click, hover tests) |
| API | curl/Postman (actual HTTP requests) |
| Lambda | AWS Lambda test event invocation |
| Database | SQL queries on actual data |
| Infrastructure | AWS CLI commands (describe resources) |

#### Output Format

For each Layer 4 invariant, include:

```markdown
### Level 0: User - {Specific Behavior}

**Expected Behavior**: {What should happen}

**Runtime Test Executed**:
```bash
{Command or Playwright script used}
```

**Result**: ✅ Pass | ❌ Fail

**Evidence**:
- Screenshot: {path}
- Log output: {snippet}
- Video: {path} (if applicable)

**Code Verification** (secondary):
- [ ] Behavior-triggering code present ({file}:{line})
- [ ] CSS/styling defined ({file}:{line})
```

---
```

**Rationale**: Makes runtime verification explicit and mandatory, not optional

---

### 2. Update Principle #25 in CLAUDE.md

**Location**: `.claude/CLAUDE.md` - Principle #25 section

**Current Text** (lines referencing Layer 4):
```markdown
**For SAMENESS claims specifically**, decompose into FOUR layers:
```
Layer 1 (Elements): What components exist
Layer 2 (Appearance): How each element looks (styling, colors, typography)
Layer 3 (Spatial): How elements relate spatially (above, below, inside, adjacent, overlapping)
Layer 4 (Behavior): How elements respond (scroll animations, hover effects, click interactions)
```
```

**Proposed Addition** (after Layer 4 definition):

```markdown
**Layer 4 Verification Requirements**:

⚠️ **CRITICAL**: Behavior verification REQUIRES runtime testing, not just code inspection.

**Anti-Pattern**: Structural Proxy Bias
- ❌ Checking if animation CSS exists
- ❌ Checking if event handler defined
- ❌ Assuming code existence = working behavior

**Correct Approach**: Runtime + Structural
1. ✅ Execute runtime test (Playwright, manual interaction)
2. ✅ Verify behavior works as expected
3. ✅ THEN verify implementation code (as secondary confirmation)

**Example from Session**:
- ❌ WRONG: "animate-marquee CSS exists" → Concluded animations work
- ✅ RIGHT: "Scroll page, observe steps animate" → Verified actual behavior

**Tools by Domain**:
- Frontend: Playwright (automated browser interaction)
- API: curl/Postman (actual HTTP requests)
- Lambda: AWS test event invocation
- Database: Query actual data

**Principle #20 Integration**: "Reading code ≠ Verifying code works" applies especially to Layer 4.
```

**Rationale**: Makes behavioral verification requirement explicit in principle definition

---

### 3. Create Behavioral Verification Checklist Template

**Location**: New file `.claude/checklists/behavioral-verification-layer4.md`

**Content**:

```markdown
# Behavioral Verification Checklist (Layer 4)

**Purpose**: Ensure Layer 4 (Behavior) verification includes runtime testing, not just code inspection

**When to use**: During `/invariant` execution for behavioral claims

---

## Pre-Flight Check

Before starting Layer 4 verification:

- [ ] Identified specific behaviors to verify (scroll animations, hover effects, form submissions, etc.)
- [ ] Determined verification tool (Playwright, curl, AWS CLI, SQL client)
- [ ] Have reference behavior documented (for sameness claims)

---

## Runtime Verification Steps

### For Frontend Behavior (Scroll Animations, Hover Effects, Click Interactions)

- [ ] **Reference Identified**: Documented expected behavior (screenshots/video from reference site)
- [ ] **Playwright Script**: Written or manual test plan created
- [ ] **Test Executed**: Ran Playwright test or manual interaction
- [ ] **Screenshots Captured**: Before/after states captured
- [ ] **Behavior Verified**: Actual behavior matches expected behavior
- [ ] **Edge Cases Tested**: Tested scroll boundaries, mobile responsive, etc.

**Evidence Collected**:
- [ ] Screenshot comparisons saved
- [ ] Playwright logs captured
- [ ] Video recording (if complex animation)

### For API Behavior

- [ ] **Request Crafted**: Valid request payload prepared
- [ ] **Request Sent**: Actual HTTP request executed (curl/Postman)
- [ ] **Response Captured**: Full response logged
- [ ] **Status Verified**: HTTP status code correct
- [ ] **Payload Verified**: Response body matches schema
- [ ] **Edge Cases Tested**: Invalid input, auth failures, rate limits

**Evidence Collected**:
- [ ] curl command and output
- [ ] Response body (JSON/XML)
- [ ] Error responses for edge cases

### For Lambda Behavior

- [ ] **Test Event Created**: Valid Lambda event JSON prepared
- [ ] **Invocation Executed**: Lambda invoked with test event
- [ ] **Execution Logged**: CloudWatch logs reviewed
- [ ] **Response Verified**: Return value correct
- [ ] **Side Effects Verified**: Database updates, S3 writes, etc. checked
- [ ] **Timeout Tested**: Long-running scenario verified

**Evidence Collected**:
- [ ] Lambda invocation command
- [ ] CloudWatch log snippet
- [ ] Database query results (if applicable)

---

## Code Verification (Secondary)

Only AFTER runtime verification passes:

- [ ] **Implementation Located**: Found code that produces verified behavior
- [ ] **Trigger Code**: Event handlers, IntersectionObserver, API routes identified
- [ ] **Styling/Logic**: CSS animations, state management, business logic verified
- [ ] **No Silent Fallbacks**: Confirmed no mock data or default values hiding failures

---

## Anti-Pattern Checks

Ensure you did NOT do these:

- [ ] ❌ Verified only that CSS animation class exists
- [ ] ❌ Verified only that event handler function defined
- [ ] ❌ Assumed "code looks right" = "behavior works"
- [ ] ❌ Skipped runtime testing due to "it's obvious from code"
- [ ] ❌ Used code inspection as Layer 4 evidence

---

## Completion Criteria

Layer 4 (Behavior) verification is complete when ALL of:

- ✅ Runtime test executed (automated or manual)
- ✅ Actual behavior observed and documented
- ✅ Behavior matches expected (for sameness claims)
- ✅ Evidence collected (screenshots, logs, videos)
- ✅ Code implementation verified (as secondary confirmation)
- ✅ No anti-patterns committed

**Delta Calculation**:
- Delta = 0 ONLY if all above criteria met
- Delta > 0 if runtime test fails OR evidence insufficient

---

## Example: Scroll Animation Verification

**Goal**: Verify timeline steps animate on scroll

### ✅ Correct Approach

1. **Reference**: GigRadar.io timeline animates steps on scroll (documented with screenshot)
2. **Runtime Test**:
   ```bash
   playwright test timeline-animations.spec.ts
   - Navigate to localhost:5175
   - Scroll to timeline section
   - Verify step opacity changes 0 → 1
   - Verify transform changes translateY(30px) → translateY(0)
   ```
3. **Result**: Steps animate ✅ (screenshot evidence)
4. **Code**: IntersectionObserver present in StepTimeline.tsx ✅

**Conclusion**: Delta = 0 (behavior verified via runtime + code)

### ❌ Wrong Approach (What happened in session)

1. **Code Check**: Found `animate-marquee` in tailwind.config.js ✅
2. **Conclusion**: "Animations exist, Delta = 0"
3. **Missing**: Never ran page, never scrolled, never observed actual behavior
4. **Result**: False negative - animations don't actually work on timeline

**Conclusion**: Delta = 1 (structural verification insufficient)

---

*Checklist Version: 1.0*
*Last Updated: 2026-01-19*
*Related: Principle #25, Principle #20, /invariant command*
```

**Rationale**: Provides actionable checklist to prevent future false negatives

---

### 4. Update Agent Kernel Documentation

**Location**: `.claude/AGENT-KERNEL.md`

**Section to Update**: Command Definitions (find `/invariant` entry)

**Current Entry** (approximate):
```markdown
- `/invariant` - Identify behavioral invariants for a goal
```

**Proposed Update**:
```markdown
- `/invariant` - Identify and verify behavioral invariants for a goal
  - **Layer 4 Requirement**: MUST include runtime verification (Playwright, curl, etc.)
  - **Anti-Pattern**: Structural Proxy Bias (checking code exists ≠ checking code works)
  - **Integration**: Use with `/reconcile` for feedback loop (detect → fix → verify)
```

**Rationale**: High-level documentation reflects new runtime verification requirement

---

## Action Items (Prioritized)

### High Priority (Implement Now)

- [x] **Analysis Complete**: Identified gap in `/invariant` Layer 4 verification
- [ ] **Update** `.claude/commands/invariant.md`: Add Step 4.5 (Behavioral Verification Protocol)
- [ ] **Update** `.claude/CLAUDE.md`: Add Layer 4 verification requirements to Principle #25
- [ ] **Create** `.claude/checklists/behavioral-verification-layer4.md`: New checklist
- [ ] **Update** `.claude/AGENT-KERNEL.md`: Update `/invariant` entry

### Medium Priority (Reinforce)

- [ ] **Test**: Run `/invariant` on a new sameness claim and verify protocol followed
- [ ] **Validate**: `/validate "New behavioral verification protocol prevents false negatives"`
- [ ] **Journal**: `/journal meta "Evolved /invariant to require runtime verification"`

### Low Priority (Monitor)

- [ ] **Observe**: Track next 3 `/invariant` uses to ensure runtime verification included
- [ ] **Measure**: Count false negatives before and after change (target: 0)

---

## Metrics

**Problem Frequency**:
- False negatives from `/invariant`: 1 confirmed case (scroll animations)
- Principle #25 violations: 1 confirmed (Structural Proxy Bias)

**Expected Impact**:
- Reduce false negatives to 0 (runtime verification catches gaps)
- Increase confidence in "/invariant → Delta = 0" claims
- Improve alignment between `/invariant` and `/proof` outcomes

---

## Abstraction Level Correctness

### File Hierarchy

| File | Abstraction Level | Content |
|------|------------------|---------|
| `.claude/AGENT-KERNEL.md` | **Highest** | One-line command summary, system architecture |
| `.claude/CLAUDE.md` | **High** | Principle definitions, when to apply |
| `.claude/commands/invariant.md` | **Medium** | Command usage, execution flow, examples |
| `.claude/checklists/behavioral-verification-layer4.md` | **Low** | Step-by-step tactical checklist |

**Correctness**:
- ✅ AGENT-KERNEL: System-level summary (one line)
- ✅ CLAUDE.md: Principle-level guidance (what/why)
- ✅ invariant.md: Command-level procedure (how)
- ✅ checklist: Tactical execution steps (do this, then this)

No leakage across abstraction levels.

---

## Conclusion

**Root Cause**: `/invariant` allowed structural verification (CSS exists) to satisfy behavioral layer (animations work)

**Solution**: Add explicit runtime verification protocol to Layer 4, preventing Structural Proxy Bias

**Validation**: Next `/invariant` execution should include Playwright testing for behavioral claims

**Success Metric**: Zero false negatives (Delta = 0 claims are always correct)

---

*Evolution completed: 2026-01-19*
*Next review: After 3 `/invariant` executions with new protocol*
