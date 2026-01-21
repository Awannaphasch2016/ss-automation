# Knowledge Substrate: Specifications

**Purpose**: Spec-driven knowledge substrate for long-running agents with checkpoint and error recovery.

Each specification defines a complete contract for one objective, enabling:
- **Specification-driven development**: Query spec before implementing
- **Fixed-point convergence**: Verify invariants until delta = 0
- **Checkpoint/recovery**: Resume at verified state
- **Environment awareness**: Different constraints per environment
- **Composition via refs**: Reference shared invariants and other specs

---

## Two-Layer Model (v2.0)

The Agent Kernel uses a **Two-Layer Model** for PRDs and Invariants:

```
┌─────────────────────────────────────────────────────────────────────┐
│  Layer 1: Feature Specs (.claude/specs/)                             │
│  ────────────────────────────────────────                            │
│  Feature-specific PRDs with full context                             │
│  • spec.yaml - metadata + refs to shared invariants                  │
│  • invariants.md - feature-specific invariants                       │
│  • constraints.md, acceptance.md                                     │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              │ refs.invariants: [deployment, langfuse]
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Layer 2: Shared Invariants (.claude/invariants/)                    │
│  ────────────────────────────────────────────────                    │
│  Cross-feature concerns (deployment, observability, security)        │
│  • Domain-organized, not feature-organized                           │
│  • Referenced by multiple feature specs                              │
└─────────────────────────────────────────────────────────────────────┘
```

**Benefits**:
- **DRY**: Define deployment invariants once, reference from all features
- **Discoverability**: `/invariant` loads spec + all referenced invariants
- **Composition**: Features can depend on other features via `refs.specs`

---

## Directory Structure

```
.claude/specs/
├── README.md                    # This file
├── schema.yaml                  # feature_contract DSL schema (v2.0)
│
├── [FEATURE_1]/                 # Feature Specification
│   ├── spec.yaml               # Metadata, refs, dependencies
│   ├── invariants.md           # Feature-specific invariants (5 levels)
│   ├── constraints.md          # Learned restrictions
│   └── acceptance.md           # "Done" criteria
│
├── [FEATURE_2]/                 # Another Feature
│   ├── spec.yaml
│   ├── invariants.md
│   ├── constraints.md
│   └── acceptance.md
│
└── environments/                # Environment-Specific Constraints
    ├── local.yaml              # Local dev (mocks allowed)
    ├── dev.yaml                # AWS dev (real APIs, relaxed SLAs)
    ├── stg.yaml                # AWS staging (real APIs, monitored)
    └── prd.yaml                # AWS production (real APIs + SLAs enforced)

.claude/invariants/              # Layer 2: Shared Invariants
├── README.md                    # Invariants documentation
├── TEMPLATE.md                  # Template for new invariants
├── deployment-invariants.md     # Cross-feature deployment concerns
├── langfuse-invariants.md       # Cross-feature observability
└── {domain}-invariants.md       # Other shared concerns
```

---

## Core Concepts

### Specification
A complete contract for one objective containing:
- **Invariants**: What MUST hold (behavioral contracts)
- **Constraints**: What we've LEARNED (restrictions from experience)
- **Acceptance Criteria**: How to verify "done"

### Invariant Levels
| Level | Type | What to Verify |
|-------|------|----------------|
| 4 | Configuration | Env vars, constants |
| 3 | Infrastructure | Connectivity, permissions |
| 2 | Data | Schema, freshness |
| 1 | Service | API contracts, responses |
| 0 | User | End-to-end experience |

### Environment Overlays
Same specification, different constraints:
- **local**: Mocks allowed, no SLAs (development machine)
- **dev**: Real APIs, relaxed SLAs (AWS dev)
- **stg**: Real APIs, monitored SLAs (AWS staging)
- **prd**: Real APIs + enforced SLAs (AWS production)

---

## Usage

### Create/Update Feature Specification
```bash
/feature "[FEATURE_NAME]"           # Create new feature spec
/feature "[OBJECTIVE]" invariants   # Update specific section
/feature "[OBJECTIVE]" constraints  # Add learned constraints
```

### Load Specification
```bash
/spec [OBJECTIVE]           # View specification
/spec [OBJECTIVE] dev       # View spec with dev constraints
/spec status                # Show convergence status for all specs
```

### Verify Invariants
```bash
/invariant [OBJECTIVE] stg  # Check invariants in staging
/reconcile [OBJECTIVE]      # Generate fixes for violations
```

### Track Convergence
```bash
/spec check [OBJECTIVE]     # Run invariant check, update convergence
/spec history               # Show convergence history
```

---

## Fixed-Point Convergence

The goal is reaching a **fixed-point** where all invariants are satisfied:

```
START: δ > 0 (violations exist)
    │
    ├── /invariant → detect violations
    │
    ├── /reconcile → generate fixes
    │
    ├── Apply fixes
    │
    ├── /invariant → verify fixes
    │
    └── IF δ = 0: FIXED-POINT REACHED ✅
        ELSE: Loop back
```

**Error bound**: With spec verification, error ∝ check frequency, not steps × drift.

---

## Checkpoint & Recovery

For long-running agents, specs enable safe restart:

1. **Checkpoint**: Save progress + convergence state
2. **Failure**: Agent can fail at any point
3. **Recovery**: Resume from last checkpoint
4. **Verification**: Re-verify invariants before continuing

See `.claude/state/checkpoints/` for checkpoint storage.

---

## Relationship to Existing Files (Two-Layer Model)

| Directory | Layer | Purpose | Relationship |
|-----------|-------|---------|--------------|
| `.claude/specs/` | Layer 1 | Feature PRDs | Feature-specific contracts |
| `.claude/invariants/` | Layer 2 | Shared Invariants | Cross-feature concerns, referenced via `refs.invariants` |
| `.claude/specifications/` | Legacy | Old exploratory specs | Deprecated - use `/specify` (ephemeral) or `/feature` |
| `.claude/principles/` | Orthogonal | Decision rules | Principles guide HOW, specs define WHAT |
| `CLAUDE.md` | Core | Tier-0 principles | Principle #25 defines Two-Layer Model |
| `.claude/state/` | Runtime | Convergence tracking | Tracks verification status |

**Migration from v1.0**:
- Existing `.claude/specifications/` files remain for reference
- New exploratory work uses `/specify` (ephemeral, no files)
- Committed features use `/feature` (creates `.claude/specs/{name}/`)

---

## Creating New Specifications

1. Create directory: `.claude/specs/{objective}/`
2. Copy templates from existing specs
3. Define invariants (5 levels)
4. Document known constraints
5. Write acceptance criteria
6. Register in this README

---

## Template Files

### spec.yaml Template (v2.0)
```yaml
dslp: feature_contract
version: "2.0"

name: "[FEATURE_NAME]"
description: "[Brief description]"
owner: "[Team/Person]"
created: "[YYYY-MM-DD]"
status: "proposed | approved | implementing | verifying | complete | deprecated"

# External dependencies (APIs, services)
dependencies:
  - "[DEPENDENCY_1]"
  - "[DEPENDENCY_2]"

# NEW in v2.0: References to shared invariants and other specs
refs:
  invariants:
    - deployment      # → .claude/invariants/deployment-invariants.md
    - langfuse        # → .claude/invariants/langfuse-invariants.md
  specs: []           # → Other feature specs this depends on

environments:
  - local
  - dev
  - stg
  - prd
```

### invariants.md Template
See `.claude/invariants/TEMPLATE.md`

### constraints.md Template
```markdown
# Constraints: [OBJECTIVE_NAME]

## Learned Constraints

### [CONSTRAINT_1]
- **Source**: [How we learned this]
- **Impact**: [What happens if violated]
- **Workaround**: [How to handle]

## Environment-Specific

### Local
- [Local-only constraints]

### Production
- [Production-only constraints]
```

### acceptance.md Template
```markdown
# Acceptance Criteria: [OBJECTIVE_NAME]

## Definition of Done

### Functional
- [ ] [Functional requirement 1]
- [ ] [Functional requirement 2]

### Non-Functional
- [ ] [Performance requirement]
- [ ] [Security requirement]

### Verification
- [ ] All invariants pass (delta = 0)
- [ ] Smoke test in target environment
- [ ] User acceptance verified
```

---

*Status: Active - Spec-driven development substrate*
