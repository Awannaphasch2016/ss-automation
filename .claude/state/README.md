# State Tracking

**Purpose**: Runtime state for specification convergence and checkpoint/recovery.

This directory tracks the current state of specification verification, enabling:
- **Convergence tracking**: How close each spec is to fixed-point (delta = 0)
- **Checkpoint/recovery**: Resume long-running agents at verified states
- **Audit trail**: History of invariant verification

---

## Directory Structure

```
.claude/state/
├── README.md                    # This file
│
├── convergence/                 # Current verification state
│   ├── [objective_1].yaml      # Objective 1 convergence status
│   ├── [objective_2].yaml      # Objective 2 convergence status
│   └── shared.yaml             # Shared components status
│
├── checkpoints/                 # Saved states for recovery
│   ├── {timestamp}-{objective}.yaml
│   └── ...
│
└── history/                     # Verification audit trail
    ├── {date}-{objective}-{env}.md
    └── ...
```

---

## Convergence State Format

Each convergence file tracks:

```yaml
objective: [OBJECTIVE_NAME]
environment: dev
last_verified: [TIMESTAMP]
verified_by: Claude

convergence:
  delta: 0  # 0 = fixed-point, >0 = violations exist
  status: converged  # converged | diverging | unknown

levels:
  level_4_config:
    status: passed
    violations: []
    last_checked: [TIMESTAMP]

  level_3_infra:
    status: passed
    violations: []
    last_checked: [TIMESTAMP]

  level_2_data:
    status: passed
    violations: []
    last_checked: [TIMESTAMP]

  level_1_service:
    status: passed
    violations: []
    last_checked: [TIMESTAMP]

  level_0_user:
    status: passed
    violations: []
    last_checked: [TIMESTAMP]
```

---

## Checkpoint Format

Checkpoints are saved when:
- All invariants verified (delta = 0)
- Before major changes
- At stable states in long-running tasks

```yaml
checkpoint_id: "[TIMESTAMP]-[OBJECTIVE]-[ENV]"
created: [TIMESTAMP]
objective: [OBJECTIVE_NAME]
environment: dev

state:
  convergence_delta: 0
  all_invariants_passed: true

context:
  task: "[Task description]"
  commit: "[COMMIT_SHA]"
  notes: "[Any relevant notes]"

resumable: true
recovery_instructions: |
  To resume from this checkpoint:
  1. Verify environment matches ([ENV])
  2. Run /invariant [OBJECTIVE] [ENV]
  3. If delta > 0, run /reconcile
```

---

## Usage

### Check Convergence Status
```bash
/spec status            # Show all specs
/spec status [OBJECTIVE]    # Show specific objective status
```

### Update Convergence
```bash
/invariant [OBJECTIVE] dev  # Verify and update status
/reconcile [OBJECTIVE]      # Fix violations, update status
```

### Create Checkpoint
```bash
/checkpoint [OBJECTIVE]     # Save current state
```

### Recover from Checkpoint
```bash
/checkpoint list        # List available checkpoints
/checkpoint restore {id}  # Restore to checkpoint
```

---

## Automated Updates

The convergence state is updated automatically by:
- `/invariant` command (after verification)
- `/reconcile` command (after fixing violations)
- `/deploy` skill (after deployment verification)

Manual updates should not be needed.

---

## Integration with Specs

```
.claude/specs/{objective}/
├── spec.yaml           # What the spec is
├── invariants.md       # What must hold
├── constraints.md      # How to operate
└── acceptance.md       # When it's done

.claude/state/convergence/{objective}.yaml
└── Current verification state (dynamic)
```

Specs define the contract. State tracks compliance with the contract.

---

*Status: Active - Runtime state tracking*
