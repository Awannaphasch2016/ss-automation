# System Invariants

**Purpose**: Define what MUST be true for the system to function correctly, organized by domain.

Invariants are behavioral contracts that must hold at all times. They enable:
- **Pre-implementation**: State what must hold before coding
- **Post-implementation**: Verify contracts were upheld
- **Debugging**: Identify which invariant was violated
- **Documentation**: Communicate system guarantees

---

## Invariant Levels

| Level | Type | What to Verify | Evidence |
|-------|------|----------------|----------|
| 4 | Configuration | Env vars, constants | Check exists + correct value |
| 3 | Infrastructure | Connectivity, permissions | Network tests, IAM validation |
| 2 | Data | Schema, freshness | Query results, timestamps |
| 1 | Service | API contracts, responses | HTTP calls, response validation |
| 0 | User | End-to-end experience | User flow verification |

**Verification order**: Always verify bottom-up (Level 4 → Level 0). Infrastructure issues at Level 3 cause symptoms at Level 0.

---

## Directory Structure

```
.claude/invariants/
├── README.md           # This file
├── TEMPLATE.md         # Template for new invariant checklists
│
├── system-invariants.md      # Cross-cutting system invariants
├── api-invariants.md         # API endpoint invariants
├── data-invariants.md        # Data layer invariants
├── deployment-invariants.md  # Deployment invariants
│
└── [domain]-invariants.md    # Domain-specific invariants
```

---

## Using Invariants

### Before Implementation
```bash
/invariant "[FEATURE_NAME]"    # Generate pre-implementation checklist
```

This creates a checklist of what must hold for the feature to work.

### After Implementation
```bash
/invariant verify              # Verify all levels
/reconcile                     # Generate fixes for violations
```

### During Debugging
1. Start at Level 0 (symptom observed)
2. Work down to find root cause level
3. Invariant violation at lower level explains higher level symptoms

---

## Invariant Checklist Format

Each invariant checklist follows this structure:

```markdown
# Invariant Checklist: [Feature/Change Name]

## Pre-Implementation

### Invariant Envelope
- What I'm changing
- What could break

### Level 4 (Configuration)
- [ ] ENV_VAR exists and is correct
- [ ] Constants are defined

### Level 3 (Infrastructure)
- [ ] Service can reach dependency
- [ ] Permissions are sufficient

### Level 2 (Data)
- [ ] Schema supports operation
- [ ] Data freshness acceptable

### Level 1 (Service)
- [ ] API returns expected response
- [ ] Error handling works

### Level 0 (User)
- [ ] User can complete flow
- [ ] Edge cases handled

## Post-Implementation

### Verification Results
- [ ] Level 4: [Check] - [Result]
- [ ] Level 3: [Check] - [Result]
- [ ] Level 2: [Check] - [Result]
- [ ] Level 1: [Check] - [Result]
- [ ] Level 0: [Check] - [Result]

### Confidence
- [ ] HIGH: All levels verified
- [ ] MEDIUM: Critical levels verified
- [ ] LOW: Partial verification
```

---

## Common Invariants by Domain

### API Invariants
- Response time < threshold
- Error rate < threshold
- Schema matches contract
- Authentication required

### Data Invariants
- Foreign keys valid
- Timestamps in correct timezone
- Required fields populated
- Data freshness within SLA

### Deployment Invariants
- All env vars set
- Migrations applied before code
- Health check passes
- Rollback possible

### Infrastructure Invariants
- Lambda can reach database
- VPC endpoints configured
- Security groups allow traffic
- IAM permissions sufficient

---

## Integration with Specs

Invariants in `.claude/invariants/` are domain-organized.
Invariants in `.claude/specs/[objective]/invariants.md` are objective-organized.

Both serve the same purpose but with different organization:
- **Domain invariants**: "All APIs must do X"
- **Spec invariants**: "Feature Y must satisfy Z"

---

## The Invariant Feedback Loop

```
/invariant → /reconcile → /invariant
  (detect)    (converge)   (verify)
```

1. **Detect**: Run `/invariant` to find violations
2. **Converge**: Run `/reconcile` to generate fixes
3. **Verify**: Run `/invariant` again to confirm delta = 0

---

*Status: Active - Behavioral contract enforcement*
