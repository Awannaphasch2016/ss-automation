---
name: "Agent Kernel Management"
description: "Manage Agent Kernel components (principles, skills, commands) with Protocol compliance. Use when creating, validating, or fixing kernel components to ensure they follow the unified ontological framework (Principle #29)."

# Agent Kernel Protocol Compliance (Principle #29)
domain: agent_kernel
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "Component has valid Protocol signature with domain, tuple_binding, local_check, entities, relations"
entities:
  - principle
  - skill
  - command
  - dslp
  - protocol_signature
  - tuple_binding
relations:
  - component_has_signature
  - component_binds_to_tuple
  - skill_used_by_command
  - command_chains_command
---

# Agent Kernel Management

## What This Skill Does

Provides methodology for creating, validating, and fixing Agent Kernel components with Protocol compliance. Ensures all components follow the unified ontological framework (Principle #29) with proper:

- Protocol signature (domain, entities, relations, tuple_binding)
- 5-Layer Model placement
- Entity and relation extraction
- Validation against schema.yaml

## When to Use

- Creating new principles, skills, or commands
- Validating existing components for Protocol compliance
- Fixing components missing required fields
- Called by `/kernel-manage` command
- Called by `/evolve --fix` for automated remediation

---

## Protocol Signature Requirements

Every Agent Kernel component MUST have this structure in its YAML frontmatter:

```yaml
---
name: "component-name"
description: "What it does and when to use it"

# Agent Kernel Protocol (Principle #29)
domain: null | "specific_domain"
tuple_binding:
  slot: Constraints | Invariant | Aspects | Strategy | Check | All
  effect: expand | define | extend | plan | verify | orchestrate
local_check: "Verification criteria for this component"
entities:
  - entity_type_1
  - entity_type_2
relations:
  - relation_type_1
  - relation_type_2
---
```

### Field Definitions

| Field | Required | Description |
|-------|----------|-------------|
| `domain` | Yes | `null` for domain-agnostic, or specific domain name |
| `tuple_binding.slot` | Yes | Which Thinking Tuple slot this affects |
| `tuple_binding.effect` | Yes | How it modifies the slot |
| `local_check` | Yes | Verification criteria (what must be true after) |
| `entities` | Yes | Entity types this component works with |
| `relations` | Yes | Relationship types between entities |

### Tuple Binding Effects by Slot

| Slot | Valid Effects | Description |
|------|---------------|-------------|
| **Constraints** | expand, filter | Add or narrow what we know |
| **Invariant** | define, refine | Establish or clarify success criteria |
| **Aspects** | extend, replace | Add principles/skills to active aspects |
| **Strategy** | plan, compose | Define execution modes |
| **Check** | verify, validate | Test if invariant satisfied |
| **All** | orchestrate | Full tuple management (e.g., /step, /run) |

---

## Component Templates

### Principle Template

```yaml
---
name: principle-name
description: "One-line summary of the principle"

# Agent Kernel Protocol (Principle #29)
domain: null  # Principles are usually domain-agnostic
tuple_binding:
  slot: Aspects
  effect: extend
local_check: "Principle is applied in implementation"
entities:
  - {primary_concept}
  - {secondary_concept}
relations:
  - {how_concepts_relate}
---

# Principle Name

**Core Insight**: {1-3 sentences explaining WHY this matters}

**Rule**: {Actionable statement of what to do}

**Derived from**: {Parent principle or axiom if applicable}

**See**: {Links to L2/L3 content}
```

### Skill Template

```yaml
---
name: "Skill Name"
description: "What this skill does and when Claude should use it. Maximum 1024 characters."

# Agent Kernel Protocol (Principle #29)
domain: {domain_name} | null
tuple_binding:
  slot: Aspects
  effect: methodology
local_check: "{What must be true when skill is properly applied}"
entities:
  - {domain_entity_1}
  - {domain_entity_2}
relations:
  - {entity_relation_1}
---

# Skill Name

## What This Skill Does
{2-3 sentences describing functionality}

## Prerequisites
- {Requirement 1}
- {Requirement 2}

## Quick Start
{Basic usage}

## Methodology
{Decision trees, checklists, abstract patterns}

## Troubleshooting
{Common issues and solutions}
```

### Command Template

```yaml
---
name: command-name
description: "What this command does"
accepts_args: true | false
arg_schema:
  - name: arg_name
    required: true | false
    description: "Argument description"

# Agent Kernel Protocol (Principle #29)
domain: null | "specific_domain"
tuple_binding:
  slot: {appropriate_slot}
  effect: {appropriate_effect}
local_check: "{Verification criteria}"
entities:
  - {entity_1}
  - {entity_2}
relations:
  - {relation_1}

composition:
  - skill: {skill_name}  # Skills this command uses
  - command: {other_command}  # Commands this chains to
---

# Command Name

**Purpose**: {What this command does}

## Quick Reference
```bash
/command-name arg1         # Basic usage
/command-name --flag arg1  # With options
```

## Execution Flow
{Steps the command performs}

## Output Format
{What the command produces}
```

---

## Entity Extraction Methodology

When creating a component, extract entities and relations from the description:

### Step 1: Identify Nouns (Entities)

From description, find:
- **Primary subjects** (what the component operates ON)
- **Secondary subjects** (what it produces or transforms)
- **Domain concepts** (domain-specific terminology)

### Step 2: Identify Verbs (Relations)

From description, find:
- **Actions** (creates, validates, transforms)
- **Dependencies** (requires, uses, extends)
- **Associations** (contains, references, maps_to)

### Step 3: Use 11 Primitives

Map to the 11 metaphysical primitives:

**Static** (what exists):
- Entity, Property, Relation, Constraint

**Dynamic** (what happens):
- State, Event, Process, Context

**Computational** (how to reason):
- Function, Identity, Modality

### Example Extraction

```
Description: "Validate claims and assumptions with evidence before implementing"

Entities:
- claim (primary subject)
- assumption (primary subject)
- evidence (secondary subject)
- implementation (context)

Relations:
- validates (claim ← evidence)
- supports (assumption ← evidence)
- precedes (validation → implementation)
```

---

## 5-Layer Model Placement

Components must be placed at the correct abstraction layer:

| Layer | Location | Content | Size Limit |
|-------|----------|---------|------------|
| L1 | CLAUDE.md | WHY (core insights) | 5-20 lines |
| L2 | skills/SKILL.md | HOW abstract (methodology) | 100-300 lines |
| L3 | skills/docs/, docs/guides/ | HOW concrete (examples) | Unbounded |
| L4 | commands/*.md | WHAT (step sequences) | 50-150 lines |
| L5 | Runtime | Execution | N/A |

### Placement Decision Tree

```
New content to place?
├─ Is it a core insight about WHY?
│  ├─ Can be expressed in <20 lines? → L1 (CLAUDE.md)
│  └─ Needs detailed explanation? → L1 summary + L2 details
├─ Is it a methodology (HOW abstract)?
│  └─ Decision trees, checklists → L2 (skills/SKILL.md)
├─ Is it concrete implementation?
│  └─ Code templates, configs → L3 (docs/)
└─ Is it a step-by-step workflow?
   └─ User-invocable? → L4 (commands/*.md)
```

---

## Validation Checklist

When validating a component, check:

### Protocol Compliance
- [ ] Has `domain` field (null or specific)
- [ ] Has `tuple_binding.slot` (valid slot name)
- [ ] Has `tuple_binding.effect` (valid effect for slot)
- [ ] Has `local_check` (non-empty verification string)
- [ ] Has `entities` (non-empty array)
- [ ] Has `relations` (non-empty array)

### Content Quality
- [ ] Description includes WHAT and WHEN
- [ ] Entities extracted from description
- [ ] Relations describe entity interactions
- [ ] local_check is verifiable
- [ ] Appropriate abstraction layer

### Size Limits
- [ ] L1 content: ≤20 lines per principle
- [ ] L2 content: 100-300 lines
- [ ] L4 content: 50-150 lines

---

## Fix Operations

When fixing a non-compliant component:

### Step 1: Read Current State
```python
# Load the file
content = read_file(component_path)
frontmatter = parse_yaml_frontmatter(content)
```

### Step 2: Identify Missing Fields
```python
required = ['domain', 'tuple_binding', 'local_check', 'entities', 'relations']
missing = [f for f in required if f not in frontmatter]
```

### Step 3: Infer Missing Values

**For `domain`**:
- Check if component mentions specific domain → use that
- Otherwise → `null`

**For `tuple_binding`**:
- Constraints commands (explore, observe, context) → `slot: Constraints, effect: expand`
- Invariant commands (understand, decompose, specify) → `slot: Invariant, effect: define`
- Strategy commands (what-if, design) → `slot: Strategy, effect: plan`
- Check commands (validate, proof, reflect) → `slot: Check, effect: verify`
- Skills → `slot: Aspects, effect: methodology`
- Principles → `slot: Aspects, effect: extend`

**For `local_check`**:
- Extract verification criteria from description
- Format: "X is achieved/verified/documented"

**For `entities`**:
- Extract nouns from description
- Use entity extraction methodology above

**For `relations`**:
- Extract verbs connecting entities
- Use relation extraction methodology above

### Step 4: Generate Fixed Frontmatter
```yaml
# Original fields preserved
name: {original}
description: {original}

# Added Protocol fields
domain: {inferred}
tuple_binding:
  slot: {inferred}
  effect: {inferred}
local_check: "{inferred}"
entities:
  - {extracted_1}
  - {extracted_2}
relations:
  - {extracted_1}
```

### Step 5: Write Updated File
- Preserve all existing content
- Only update frontmatter
- Validate after write

---

## Integration Points

### Used by /kernel-manage
```yaml
composition:
  - skill: agent-kernel-management
```

Operations:
- `add principle` → Uses principle template + entity extraction
- `add skill` → Uses skill template + entity extraction
- `add command` → Uses command template + entity extraction
- `validate` → Uses validation checklist
- `fix` → Uses fix operations

### Used by /evolve
```yaml
composition:
  - skill: research
  - skill: agent-kernel-management
  - command: kernel-manage  # For --fix mode
```

Operations:
- Drift classification → Uses entity/relation patterns to identify drift type
- Protocol compliance check → Uses validation checklist
- Auto-fix routing → Routes to `/kernel-manage fix` for each issue

---

## Reference

- **Schema**: `.claude/kernel/schema.yaml`
- **Abstraction Levels**: `.claude/kernel/abstraction-levels.yaml`
- **Principle #29**: Unified Ontological Framework (CLAUDE.md)
- **Principle #35**: Principle Instantiation Discipline (CLAUDE.md)
