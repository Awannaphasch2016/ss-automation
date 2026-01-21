# Behavioral Verification Checklist (Layer 4)

**Purpose**: Ensure Layer 4 (Behavior) verification includes runtime testing, not just code inspection

**When to use**: During `/invariant` execution for behavioral claims (sameness or functionality)

**Related Principles**: #20 (Execution Boundary), #25 (Universal Property Verification - Structural Proxy Bias)

---

## Pre-Flight Check

Before starting Layer 4 verification:

- [ ] Identified specific behaviors to verify (scroll animations, hover effects, form submissions, API responses, etc.)
- [ ] Determined verification tool (Playwright, curl, AWS CLI, SQL client, manual test)
- [ ] Have reference behavior documented (for sameness claims) or requirements defined (for functionality claims)

---

## Runtime Verification Steps

### For Frontend Behavior (Scroll Animations, Hover Effects, Click Interactions)

**Use Case**: Verifying scroll-triggered animations, interactive elements, form submissions

- [ ] **Reference Identified**: Documented expected behavior (screenshots/video from reference site or mockup)
- [ ] **Playwright Script**: Written automated test OR manual test plan created
- [ ] **Test Executed**: Ran Playwright test or performed manual interaction
- [ ] **Screenshots Captured**: Before/after states captured showing behavior change
- [ ] **Behavior Verified**: Actual behavior matches expected behavior (visual/state comparison)
- [ ] **Edge Cases Tested**: Tested scroll boundaries, mobile responsive, different viewport sizes, etc.

**Evidence Collected**:
- [ ] Screenshot comparisons saved (initial state vs animated state)
- [ ] Playwright logs captured (element state changes, class toggles, etc.)
- [ ] Video recording (if complex animation or multi-step interaction)

**Example**:
```bash
# Playwright test for scroll animations
- Navigate to localhost:5175
- Scroll to timeline section
- Verify step element opacity changes: 0 → 1
- Verify transform changes: translateY(30px) → translateY(0)
- Verify class added: "timeline-step" → "timeline-step is-visible"
```

---

### For API Behavior

**Use Case**: Verifying API endpoints return correct responses

- [ ] **Request Crafted**: Valid request payload prepared (JSON/XML/form-data)
- [ ] **Request Sent**: Actual HTTP request executed (curl/Postman/httpie)
- [ ] **Response Captured**: Full response logged (headers + body)
- [ ] **Status Verified**: HTTP status code correct (200, 201, 404, etc.)
- [ ] **Payload Verified**: Response body matches schema (JSON structure, field types)
- [ ] **Edge Cases Tested**: Invalid input, auth failures, rate limits, timeout scenarios

**Evidence Collected**:
- [ ] curl command and full output
- [ ] Response body (pretty-printed JSON/XML)
- [ ] Error responses for edge cases

**Example**:
```bash
curl -X POST https://api.example.com/v1/report \
  -H "Content-Type: application/json" \
  -d '{"ticker": "ADVANC", "date": "2026-01-19"}' \
  -v
```

---

### For Lambda Behavior

**Use Case**: Verifying Lambda functions execute correctly

- [ ] **Test Event Created**: Valid Lambda event JSON prepared
- [ ] **Invocation Executed**: Lambda invoked with test event (AWS CLI or console)
- [ ] **Execution Logged**: CloudWatch logs reviewed for execution trace
- [ ] **Response Verified**: Return value correct (status, payload, error handling)
- [ ] **Side Effects Verified**: Database updates, S3 writes, SQS messages sent, etc. checked
- [ ] **Timeout Tested**: Long-running scenario verified (doesn't hit timeout)

**Evidence Collected**:
- [ ] Lambda invocation command
- [ ] CloudWatch log snippet (showing execution flow)
- [ ] Database query results (if data modified)
- [ ] S3 object metadata (if files written)

**Example**:
```bash
aws lambda invoke \
  --function-name project-function-dev \
  --payload '{"ticker": "ADVANC"}' \
  --log-type Tail \
  output.json

# Check CloudWatch logs
aws logs tail /aws/lambda/project-function-dev --since 5m
```

---

### For Database Behavior

**Use Case**: Verifying queries return correct data

- [ ] **Query Prepared**: SQL query written
- [ ] **Query Executed**: Ran against actual database (not just tested in IDE)
- [ ] **Results Verified**: Data returned matches expected (row count, column values)
- [ ] **Constraints Verified**: Foreign keys valid, unique constraints hold, etc.
- [ ] **Edge Cases Tested**: Empty result set, NULL handling, large result sets

**Evidence Collected**:
- [ ] SQL query text
- [ ] Query result (sample rows)
- [ ] Row count (if large result set)

**Example**:
```sql
SELECT * FROM ticker_fundamentals
WHERE symbol = 'ADVANC'
  AND date = '2026-01-19';

-- Verify row count
SELECT COUNT(*) FROM ticker_fundamentals WHERE symbol = 'ADVANC';
```

---

## Code Verification (Secondary)

⚠️ **Only AFTER runtime verification passes**:

- [ ] **Implementation Located**: Found code that produces verified behavior
- [ ] **Trigger Code**: Event handlers, IntersectionObserver, API routes, Lambda handlers identified
- [ ] **Styling/Logic**: CSS animations, state management, business logic verified
- [ ] **No Silent Fallbacks**: Confirmed no mock data, default values, or error suppression hiding failures

**Example Code Checks**:
- [ ] IntersectionObserver setup present (for scroll animations)
- [ ] Event listeners attached (for click/hover interactions)
- [ ] API route defined and handler implemented
- [ ] Database query executed (not mocked)

---

## Anti-Pattern Checks

⚠️ Ensure you did NOT do these:

- [ ] ❌ Verified only that CSS animation class exists
- [ ] ❌ Verified only that event handler function defined
- [ ] ❌ Verified only that API route registered
- [ ] ❌ Assumed "code looks right" = "behavior works"
- [ ] ❌ Skipped runtime testing due to "it's obvious from code"
- [ ] ❌ Used code inspection as Layer 4 evidence (code is secondary, not primary)

**If ANY anti-pattern checked**: Stop and execute runtime test first.

---

## Completion Criteria

Layer 4 (Behavior) verification is complete when ALL of:

- ✅ Runtime test executed (automated or manual)
- ✅ Actual behavior observed and documented
- ✅ Behavior matches expected (for sameness claims) OR works correctly (for functionality claims)
- ✅ Evidence collected (screenshots, logs, videos, query results)
- ✅ Code implementation verified (as secondary confirmation)
- ✅ No anti-patterns committed (structural proxy bias avoided)

**Delta Calculation**:
- **Delta = 0** ONLY if all above criteria met
- **Delta > 0** if runtime test fails OR evidence insufficient OR anti-pattern committed

---

## Real-World Example: Scroll Animation Verification

**Goal**: Verify timeline steps animate when scrolled into view

### ✅ Correct Approach

**1. Reference Identified**:
- GigRadar.io timeline animates steps on scroll
- Expected: Steps fade in (opacity 0→1) and slide up (translateY 30px→0)
- Screenshot captured from reference site

**2. Runtime Test Executed**:
```bash
# Playwright test
- Navigate to localhost:5175
- Initial state check: step opacity = 0, transform = translateY(30px)
- Scroll to timeline section
- Post-scroll check: step opacity = 1, transform = translateY(0)
- Class check: "timeline-step" → "timeline-step is-visible"
```

**3. Evidence Collected**:
- Screenshot: /tmp/style-c-timeline-with-animation.png (showing animated state)
- Playwright log: Element state changes documented
- Result: Steps DO animate ✅

**4. Code Verification** (secondary):
- IntersectionObserver setup: `src/components/StepTimeline.tsx:56-83` ✅
- CSS animations: `src/index.css:120-168` ✅
- State management: `useState` + `useRef` for tracking visible steps ✅

**Conclusion**: Delta = 0 (behavior verified via runtime + code)

---

### ❌ Wrong Approach (What NOT to do)

**What happened in actual session (2026-01-19)**:

**1. Code Check Only**:
- Found `animate-marquee` in tailwind.config.js ✅
- Found `animate-float` in index.css ✅

**2. Conclusion** (WRONG):
- "Animations exist, Delta = 0"

**3. What Was Missing**:
- Never ran the page
- Never scrolled to timeline section
- Never observed actual behavior
- Assumed CSS existence = working animations

**4. Result**:
- False negative - animations don't actually work on timeline
- User observation caught the gap: "when I scroll gigradar.io, there is animation for each of the timestep"
- Required `/proof` to identify missing IntersectionObserver

**Lesson**: Structural verification (CSS exists) ≠ Behavioral verification (animations work)

---

## Integration with Commands

### Use with `/invariant`

```bash
/invariant "replicate Style C from GigRadar.io"

# During execution, for Layer 4 (Behavior):
# 1. Use this checklist
# 2. Execute runtime tests (Playwright)
# 3. Collect evidence
# 4. Only claim Delta = 0 if all criteria met
```

### Use with `/reconcile`

```bash
# If /invariant finds Delta > 0 on Layer 4:
/reconcile "replicate Style C behavior"

# Reconcile will generate fixes
# Then re-verify using this checklist
```

### Use with `/proof`

```bash
# For deductive reasoning about behavior:
/proof "Timeline steps animate when scrolled into view"

# Proof requires:
# - Axiom: IntersectionObserver required for scroll animations
# - Verification: Check if IntersectionObserver present
# - Conclusion: Can animations work?
```

---

## Checklist Metadata

**Version**: 1.0
**Created**: 2026-01-19
**Last Updated**: 2026-01-19
**Author**: Evolved from session reflection on `/invariant` false negative
**Related**:
- Principle #25 (Universal Property Verification)
- Principle #20 (Execution Boundary Discipline)
- `.claude/commands/invariant.md` (Step 4.5)
- `.claude/evolution/2026-01-19-invariant-behavioral-verification.md`

---

*Use this checklist every time you verify Layer 4 (Behavior) to prevent false negatives.*
