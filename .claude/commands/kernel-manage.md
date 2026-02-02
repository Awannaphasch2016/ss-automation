---
name: kernel-manage
description: Manage Agent Kernel components (principles, skills, commands) with Protocol compliance enforcement
accepts_args: true
arg_schema:
  - name: operation
    required: true
    description: "Operation: add, validate, fix, list"
  - name: component_type
    required: false
    description: "For add/validate: principle, skill, command, dslp"
  - name: target
    required: false
    description: "For add: component name. For validate/fix: file path or 'all'"

# Agent Kernel Protocol Compliance (Principle #29)
domain: agent_kernel
tuple_binding:
  slot: Strategy
  effect: plan
local_check: "Component created/fixed with valid Protocol signature"
entities:
  - principle
  - skill
  - command
  - dslp
  - protocol_signature
  - file
relations:
  - component_has_signature
  - file_contains_component
  - operation_modifies_component

composition:
  - skill: agent-kernel-management
---

# /kernel-manage - Agent Kernel Component Management

**Purpose**: Create, validate, and fix Agent Kernel components with Protocol compliance enforcement.

**Core Principle**: All components must have a valid Protocol signature per Principle #29 (Unified Ontological Framework).

---

## Quick Reference

```bash
# Add new components (with Protocol compliance)
/kernel-manage add principle "N26: New Principle Name"
/kernel-manage add skill "my-new-skill"
/kernel-manage add command "new-command"

# Validate components
/kernel-manage validate .claude/commands/reflect.md
/kernel-manage validate .claude/skills/my-skill/SKILL.md
/kernel-manage validate all                              # All components

# Fix non-compliant components
/kernel-manage fix .claude/commands/reflect.md
/kernel-manage fix all                                   # Fix all

# List components and compliance status
/kernel-manage list principles
/kernel-manage list skills
/kernel-manage list commands
/kernel-manage list all --status                         # With compliance status
```

---

## Operations

### `add` - Create New Component

Creates a new component with Protocol-compliant structure.

**Usage**:
```bash
/kernel-manage add {type} "{name}"
```

**Types**: `principle`, `skill`, `command`, `dslp`

**Process**:
1. Load template from agent-kernel-management skill
2. Extract entities and relations from name/description
3. Infer tuple_binding based on component type
4. Generate local_check from description
5. Create file with Protocol-compliant frontmatter
6. Validate created file

**Example**:
```bash
/kernel-manage add principle "N26: External API Resilience"
```

Creates `.claude/principles/external-api-resilience.md`:
```yaml
---
name: N26-external-api-resilience
description: "External API calls must have timeout and fallback for resilience"

# Agent Kernel Protocol (Principle #29)
domain: null
tuple_binding:
  slot: Aspects
  effect: extend
local_check: "API calls have timeout and fallback configured"
entities:
  - api_call
  - timeout
  - fallback
relations:
  - api_has_timeout
  - api_has_fallback
---

# N26: External API Resilience

**Core Insight**: External API calls are unreliable. Without timeout and fallback, a slow API can cascade into system-wide failure.

**Rule**: Every external API call MUST have:
1. Explicit timeout (default: 5 seconds)
2. Fallback behavior (cached data, default value, or graceful error)

**Derived from**: Core Principle #1 (Defensive Programming)

**See**: [error-investigation skill](../skills/error-investigation/) for timeout patterns.
```

---

### `validate` - Check Protocol Compliance

Validates component(s) against Protocol requirements.

**Usage**:
```bash
/kernel-manage validate {path|all}
```

**Checks**:
- [ ] Has `domain` field
- [ ] Has `tuple_binding.slot` (valid slot)
- [ ] Has `tuple_binding.effect` (valid effect)
- [ ] Has `local_check` (non-empty)
- [ ] Has `entities` (non-empty array)
- [ ] Has `relations` (non-empty array)
- [ ] Size within layer limits

**Output**:
```
Validating: .claude/commands/reflect.md

Protocol Compliance:
  [x] domain: null
  [ ] tuple_binding: MISSING
  [ ] local_check: MISSING
  [ ] entities: MISSING
  [ ] relations: MISSING

Status: NON_COMPLIANT (4 missing fields)

Run: /kernel-manage fix .claude/commands/reflect.md
```

**Bulk Validation**:
```bash
/kernel-manage validate all
```

```
Protocol Compliance Report
==========================

Commands: 65 total
  Compliant: 45 (69%)
  Non-compliant: 20 (31%)

Skills: 25 total
  Compliant: 18 (72%)
  Non-compliant: 7 (28%)

Principles: 35 total
  Compliant: 35 (100%)
  Non-compliant: 0 (0%)

Non-compliant files:
  - .claude/commands/reflect.md (missing: tuple_binding, local_check)
  - .claude/commands/journal.md (missing: entities, relations)
  - .claude/skills/my-skill/SKILL.md (missing: domain)
  ...

Run: /kernel-manage fix all
```

---

### `fix` - Remediate Non-Compliance

Fixes component(s) by adding missing Protocol fields.

**Usage**:
```bash
/kernel-manage fix {path|all}
```

**Process**:
1. Read current frontmatter
2. Identify missing fields
3. Infer values using agent-kernel-management methodology:
   - `domain`: From content or `null`
   - `tuple_binding`: From component type and description
   - `local_check`: From description verbs
   - `entities`: From description nouns
   - `relations`: From description verb-noun pairs
4. Update frontmatter (preserve existing fields)
5. Validate after fix

**Example**:
```bash
/kernel-manage fix .claude/commands/reflect.md
```

```
Fixing: .claude/commands/reflect.md

Current state:
  name: reflect
  description: "Analyze what happened and why..."
  (missing: domain, tuple_binding, local_check, entities, relations)

Inferred values:
  domain: null (domain-agnostic)
  tuple_binding:
    slot: Check (metacognitive command)
    effect: verify
  local_check: "Reflection insights documented"
  entities: [action, decision, pattern, insight]
  relations: [action_produces_outcome, decision_leads_to_pattern]

Updating frontmatter...

Validation after fix:
  [x] domain: null
  [x] tuple_binding: {slot: Check, effect: verify}
  [x] local_check: "Reflection insights documented"
  [x] entities: [action, decision, pattern, insight]
  [x] relations: [action_produces_outcome, decision_leads_to_pattern]

Status: COMPLIANT
```

**Bulk Fix**:
```bash
/kernel-manage fix all
```

```
Fixing all non-compliant components...

Fixed: .claude/commands/reflect.md
Fixed: .claude/commands/journal.md
Fixed: .claude/skills/my-skill/SKILL.md
...

Summary:
  Total fixed: 27
  Failed: 0

All components now Protocol-compliant.
```

---

### `list` - Show Components

Lists components with optional compliance status.

**Usage**:
```bash
/kernel-manage list {type} [--status]
```

**Example**:
```bash
/kernel-manage list commands --status
```

```
Commands (65 total)
===================

Compliant (45):
  /explore         Constraints/expand
  /validate        Check/verify
  /step            All/orchestrate
  ...

Non-compliant (20):
  /reflect         [missing: tuple_binding]
  /journal         [missing: entities, relations]
  ...
```

---

## Integration with /evolve

`/evolve --fix` routes to `/kernel-manage` for automated remediation:

```
/evolve protocol --fix
  ↓ detects issues:
    1. NEW_PATTERN: needs principle
    2. STRUCTURAL_MISMATCH: missing Protocol
    3. NEW_PATTERN: needs skill
  ↓ routes to:
    /kernel-manage add principle "N26: ..."
    /kernel-manage fix .claude/commands/reflect.md
    /kernel-manage add skill "new-pattern"
```

---

## Slot/Effect Reference

### By Component Type

| Type | Default Slot | Default Effect |
|------|--------------|----------------|
| Principle | Aspects | extend |
| Skill | Aspects | methodology |
| Command (explore, observe) | Constraints | expand |
| Command (understand, decompose) | Invariant | define |
| Command (what-if, design) | Strategy | plan |
| Command (validate, proof) | Check | verify |
| Command (step, run) | All | orchestrate |

### Valid Effects by Slot

| Slot | Valid Effects |
|------|---------------|
| Constraints | expand, filter |
| Invariant | define, refine |
| Aspects | extend, replace, methodology |
| Strategy | plan, compose |
| Check | verify, validate, metacognitive |
| All | orchestrate |

---

## Error Handling

### Unknown Component Type
```
Error: Unknown component type "widget"
Valid types: principle, skill, command, dslp
```

### File Not Found
```
Error: File not found: .claude/commands/nonexistent.md
```

### Already Compliant
```
.claude/commands/explore.md is already Protocol-compliant.
No changes needed.
```

### Inference Failure
```
Warning: Could not infer tuple_binding for .claude/commands/custom.md
Using default: {slot: Strategy, effect: plan}
Review and adjust manually if needed.
```

---

## Related

- **Skill**: [agent-kernel-management](../skills/agent-kernel-management/) - Methodology
- **Command**: [/evolve](evolve.md) - Drift detection that routes here
- **Schema**: `.claude/kernel/schema.yaml` - Type definitions
- **Principle #29**: Unified Ontological Framework (CLAUDE.md)
