# Agent Kernel

**The cognitive operating system for AI-assisted development.**

The **Agent Kernel** is the complete system of prompts, skills, commands, principles, and documentation that shapes how Claude reasons about and executes tasks in this project.

---

## What is the Agent Kernel?

The Agent Kernel is analogous to an operating system kernel:
- **OS Kernel**: Manages hardware resources, provides system calls, enforces security
- **Agent Kernel**: Manages reasoning patterns, provides commands, enforces principles

Just as applications run on top of an OS kernel, your tasks run on top of the Agent Kernel.

```
┌─────────────────────────────────────────────────────────────┐
│                      YOUR TASKS                              │
│   "Deploy to production"  "Fix this bug"  "Review PR"       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    AGENT KERNEL                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │  Commands   │  │   Skills    │  │ Principles  │          │
│  │  /explore   │  │  deployment │  │ Tier-0 Core │          │
│  │  /validate  │  │  testing    │  │ Tier-1/2/3  │          │
│  │  /trace     │  │  refacter   │  │ Task-based  │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
│                                                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │
│  │    Specs    │  │   Guides    │  │   State     │          │
│  │ .claude/    │  │  docs/      │  │ convergence │          │
│  │  specs/     │  │  guides/    │  │ checkpoints │          │
│  └─────────────┘  └─────────────┘  └─────────────┘          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    CLAUDE LLM                                │
│              (Underlying reasoning engine)                   │
└─────────────────────────────────────────────────────────────┘
```

---

## Three-Layer Architecture

The Agent Kernel operates on a **three-layer abstraction**:

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 2: DSLP (Domain Languages)                           │
│  Defines vocabulary, grammar, patterns for a domain         │
│  Registry: .claude/domain_packs/registry.yaml               │
│  Examples: web_motion, behavioral_invariant, feature_contract│
└─────────────────────────────────────────────────────────────┘
                         ▲
                         │ "spec uses DSL"
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Layer 1: Specification (Instances of DSLPs)                │
│  Declarative desired state written in a DSLP                │
│  Locations: .claude/specs/, .claude/invariants/             │
│  Examples: feature spec, animation spec, invariant spec     │
└─────────────────────────────────────────────────────────────┘
                         ▲
                         │ "command operates on spec"
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Layer 0: Commands (Operations on Specs)                    │
│  Create, verify, or implement specifications                │
│  Registry: .claude/commands/metadata.yaml                   │
│  Examples: /feature, /invariant, /animate, /validate        │
└─────────────────────────────────────────────────────────────┘
```

**Key Insight**: DSLPs are a **meta-layer** that defines the vocabulary and grammar for specifications. Specs are instances of DSLPs. Commands operate on specs.

**Example Flow**:
1. **DSLP**: `feature_contract` defines required components (spec.yaml, invariants.md, etc.)
2. **Spec**: `.claude/specs/linkedin-automation/spec.yaml` declares `dslp: feature_contract`
3. **Command**: `/feature "linkedin-automation"` creates/modifies the spec

---

## Unified Ontological Framework

All Agent Kernel components share a **common formal structure** defined in `.claude/kernel/schema.yaml`. This enables agents to speak the same protocol and be orchestrated in parallel.

### Universal Component Signature

```yaml
Component = {
  domain: Domain | null,      # Domain-agnostic or domain-specific
  entities: Entity[],          # What this component works with
  relations: Relation[],       # How entities interact
  properties: {
    domain_agnostic: Property[],   # Work in any domain
    domain_specific: Property[]    # Require domain context
  },
  tuple_binding: {
    slot: TupleSlot,           # Which tuple component affected
    effect: TupleEffect        # How it affects the slot
  }
}
```

### Domain Polymorphism

Properties fall into two categories:

| Type | Domain | Example |
|------|--------|---------|
| **Domain-Agnostic** | `null` | `name`, `description`, `version`, `status` |
| **Domain-Specific** | `domain=X` | `css_properties`, `easing_function`, `endpoint_schema` |

### Investigative Processes

Each domain defines its own **investigative process**—the methods for discovering and verifying properties:

| Domain | Investigative Process | Methods |
|--------|----------------------|---------|
| `website` | `sameness_verification` | DOM diff, CSS extraction, Playwright |
| `api` | `api_verification` | Schema validation, request replay |
| `deployment` | `deployment_verification` | Health check, CloudWatch query |
| `animation` | `animation_verification` | Frame capture, timing analysis |

### Domain-Polymorphic Commands

Commands like `/invariant` are **domain-polymorphic**—they detect the domain from the task and bind to the appropriate investigative process:

```yaml
/invariant "replicate site X"
     ↓
Detect domain: "replicate" → website
     ↓
Bind investigative process: sameness_verification
     ↓
Output: Domain-specific invariants with verification methods
```

### Agent Protocol Layer

Because all components share the same structure:
- **Agents speak the same protocol**: Components are typed messages
- **Orchestration is formal routing**: Messages route by tuple binding
- **Parallel execution is trivial**: `asyncio.gather` over agents

```python
# Pseudo-code for parallel orchestration
async def orchestrate(task: str, agents: List[Agent]):
    messages = await asyncio.gather(*[
        agent.process(task) for agent in agents
    ])
    tuple_state = ThinkingTuple()
    for msg in messages:
        tuple_state[msg.tuple_binding.slot].apply(msg)
    return tuple_state.check()
```

**Schema**: `.claude/kernel/schema.yaml`

---

## Kernel Components

### 1. Commands (`.claude/commands/`)

**System calls for reasoning operations.**

Commands are slash-invokable operations that trigger specific reasoning modes. They are the "API" of the Agent Kernel.

| Command | Mode | Purpose |
|---------|------|---------|
| `/explore` | Divergent | Generate alternatives before committing |
| `/validate` | Verify | Test claims with evidence |
| `/trace` | Causal | Follow cause-effect chains |
| `/understand` | Clarify | Build mental models |
| `/consolidate` | Converge | Synthesize into decisions |
| `/step` | Execute | Goal-oriented task execution |
| `/run` | Loop | Thinking engine - `/step` with gradient termination |

**Key insight**: Commands are not independent tools—they are **modes within Strategy** (see Thinking Tuple Protocol).

**Location**: `.claude/commands/`
**Index**: `.claude/commands/README.md`

---

### 2. Skills (`.claude/skills/`)

**Specialized knowledge modules.**

Skills are auto-discovered capabilities that provide domain-specific expertise. Claude invokes skills automatically when task context matches skill description.

| Skill | Domain | Trigger |
|-------|--------|---------|
| `deployment` | Zero-downtime deployments | "deploy", "production" |
| `testing-workflow` | Test patterns | "test", "pytest" |
| `code-review` | Security, performance | "review", "PR" |
| `refacter` | Complexity analysis | "refactor", "complex" |
| `error-investigation` | AWS debugging | "debug", "logs" |
| `research` | Investigation methodology | "investigate", "root cause" |

**Key insight**: Skills use **progressive disclosure**:
1. `SKILL.md` - Quick reference, decision tree
2. Supporting docs - Detailed patterns, checklists
3. Scripts - Automation tools (optional)

**Location**: `.claude/skills/`
**Index**: `.claude/skills/README.md`

---

### 3. Domain Packs (`.claude/domain_packs/`)

**DSLP definitions for domain-specific specifications.**

Domain packs define the vocabulary, grammar, and patterns for a specific domain. They are the "language" that specifications use.

| Domain Pack | Purpose | Spec Commands |
|-------------|---------|---------------|
| `web_motion` | Animation/motion design | `/animate`, `/sameness`, `/squeeze` |
| `behavioral_invariant` | Verification criteria | `/invariant`, `/validate`, `/reconcile` |
| `feature_contract` | Feature specifications | `/feature`, `/check-principles` |
| `api_contract` | API design | `/specify` |
| `aws_architecture` | Infrastructure patterns | `/architect` |
| `code_complexity` | Refactoring analysis | `/refacter`, `/restructure` |

**Key insight**: Domain packs are **declarative** - they define WHAT, not HOW. Skills (`.claude/skills/domain-*`) provide the procedural HOW.

**Contents of a Domain Pack**:
```
.claude/domain_packs/<domain>/
├── schema.yaml      # L1 semantic structure
├── patterns.yaml    # L2 pattern library
├── backends.yaml    # L3 technology mappings
└── generators/      # L4 code generation (optional)
```

**Location**: `.claude/domain_packs/`
**Registry**: `.claude/domain_packs/registry.yaml`

---

### 4. Principles (`.claude/principles/`)

**Decision-making rules organized by applicability.**

Principles guide HOW Claude reasons about trade-offs. They are organized in tiers:

| Tier | Scope | Location |
|------|-------|----------|
| **Tier-0** | ALWAYS apply | `CLAUDE.md` (inline) |
| **Tier-1** | Domain-specific | `.claude/principles/data-principles.md` |
| **Tier-2** | Task-specific | `.claude/principles/deployment-principles.md` |
| **Tier-3** | Context-specific | `.claude/principles/meta-principles.md` |

**Key insight**: Tier-0 principles (~9) are always loaded. Higher tiers are loaded dynamically based on task type. This reduces token usage by ~60%.

**Location**: `.claude/principles/`
**Index**: `.claude/principles/index.md`

---

### 5. Specifications (Two-Layer Model)

**Feature contracts and shared invariants for spec-driven development.**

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

**Feature Spec Structure**:
```
.claude/specs/<feature>/
├── spec.yaml         # Machine-readable contract (v2.0 with refs)
├── invariants.md     # Feature-specific invariants
├── constraints.md    # What limits apply
└── acceptance.md     # How to verify
```

**spec.yaml with refs (v2.0)**:
```yaml
dslp: feature_contract
version: "2.0"
name: LinkedIn LLM Response

# NEW: References to shared invariants and other specs
refs:
  invariants:
    - deployment      # → .claude/invariants/deployment-invariants.md
    - langfuse        # → .claude/invariants/langfuse-invariants.md
  specs:
    - meta-ads        # → .claude/specs/meta-ads/ (cross-feature ref)
...
```

**Key insight**: The `refs` field enables composition:
- **DRY**: Define deployment invariants once, reference from all features
- **Discoverability**: `/invariant` loads spec + all referenced invariants
- **Composition**: Features can depend on other features

**Commands**:
- `/specify "topic"` - Ephemeral design thinking (no files)
- `/feature "name"` - Create persistent PRD with refs
- `/invariant "feature"` - Verify against spec + referenced invariants

**Location**: `.claude/specs/` (Layer 1), `.claude/invariants/` (Layer 2)
**Schema**: `.claude/specs/schema.yaml` (feature_contract DSL v2.0)

---

### 6. Guides (`docs/guides/`)

**How-to documentation for humans and Claude.**

Guides explain HOW to apply principles and skills in practice. They bridge abstract rules to concrete actions.

| Guide | Purpose |
|-------|---------|
| `thinking-tuple-protocol.md` | How to use the Thinking Tuple |
| `behavioral-invariant-verification.md` | How to verify "done" |
| `execution-boundary-discipline.md` | How to verify code works |
| `logging-discipline.md` | How to log for reconstruction |

**Key insight**: Guides are referenced by principles. When CLAUDE.md says "See guide", Claude loads the detailed how-to.

**Location**: `docs/guides/`
**Index**: `docs/guides/README.md`

---

### 7. State (`.claude/state/`)

**Runtime verification and convergence tracking.**

State tracks the progress of long-running tasks, verification status, and convergence toward goals.

```
.claude/state/
├── convergence/      # Verification status by feature
├── checkpoints/      # Session checkpoints
└── observations/     # Runtime observations
```

**Key insight**: State enables **resumable tasks**. If a session ends, Claude can resume from the last checkpoint.

**Location**: `.claude/state/`

---

### 8. Templates (`.claude/templates/`)

**Semantic Inheritance for agent-native composability.**

Templates provide the inheritance mechanism for Agent Kernel components. Unlike traditional OOP inheritance, templates use **semantic inheritance** where children have a "voice" to explain HOW they want to inherit.

```
┌─────────────────────────────────────────────────────────────────────┐
│  Template (Abstract Structure)                                       │
│  ─────────────────────────────                                       │
│  Defines slots that children fill with prompts                       │
│  Example: investigator has slots: gather → analyze → conclude        │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              │ extends + voice
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│  Template Instance (Child)                                           │
│  ────────────────────────────                                        │
│  Fills parent slots with concrete prompts                            │
│  Uses voice to explain HOW it wants to inherit                       │
│  Example: forensic-investigator wraps gather with chain-of-custody   │
└─────────────────────────────────────────────────────────────────────┘
```

**Key Concepts**:

| Concept | Definition | OOP Equivalent |
|---------|------------|----------------|
| **Template** | Abstract structure with slots | Abstract class |
| **Slot** | Placeholder children fill with prompts | Abstract method |
| **Voice** | Child's explanation of inheritance intent | (none - agent-native) |
| **MergeStrategy** | How to combine multiple parents | Method Resolution Order |

**Voice Directives**:

| Directive | Meaning |
|-----------|---------|
| `before` | Child first, then parent |
| `after` | Parent first, then child (like super()) |
| `instead` | Replace parent completely |
| `wrap` | Child provides context, parent runs inside |
| `filter` | Parent runs, child filters output |
| `transform` | Parent runs, child transforms output |
| `interleave` | Alternate parent and child steps |
| `extend` | Parent + child additions |

**Base Templates**:

| Template | Slots | Purpose |
|----------|-------|---------|
| `investigator` | gather → analyze → conclude | Systematic investigation |
| `synthesizer` | collect → organize → format → deliver | Knowledge synthesis |
| `validator` | setup → execute → evaluate → report | Verification patterns |
| `explorer` | scope → search → evaluate → select | Divergent exploration |
| `deployer` | prepare → validate → execute → verify | Deployment workflows |

**Example**:
```yaml
/forensic-investigator:
  extends: investigator
  voice:
    - slot: gather
      intent: "Parent's gathering, but with chain-of-custody for forensics"
      directive: wrap
      wrapper:
        before: "Initialize chain-of-custody log"
        after: "Seal evidence with timestamps"
```

**Key insight**: The child's **voice** enables Claude to resolve inheritance semantically based on expressed intent, not rigid method resolution order.

**Location**: `.claude/templates/`
**Registry**: `.claude/templates/registry.yaml`

---

## Kernel Protocols

### Thinking Tuple Protocol (Core)

Every reasoning episode runs through a Thinking Tuple:

```
Tuple = (Constraints, Invariant, Principles, Strategy, Check)
```

| Component | Question | Source |
|-----------|----------|--------|
| **Constraints** | What do we have/know? | Current state, specs |
| **Invariant** | What must be true at end? | Success criteria |
| **Principles** | What trade-offs guide us? | Tier-0 + task-specific |
| **Strategy** | What modes to execute? | Pipeline of commands |
| **Check** | Did we satisfy invariant? | Progressive Evidence |

**See**: `docs/guides/thinking-tuple-protocol.md`

---

### Progressive Evidence Strengthening

Verification uses increasingly strong evidence layers:

| Layer | Type | Example |
|-------|------|---------|
| 1 | Surface | Status code 200 |
| 2 | Content | Response body valid |
| 3 | Observability | Logs show success |
| 4 | Ground Truth | Data in database |

**Rule**: Never stop at Layer 1. Progress until ground truth verified.

---

### Command as Strategy Mode

Commands are modes within Strategy, not independent tools:

```
Strategy = [
  { mode: "/explore", prompt: "find alternatives" },
  { mode: "/validate", prompt: "test top choice" },
  { mode: "/consolidate", prompt: "synthesize decision" }
]
```

Each mode updates tuple state before next mode executes.

---

### Gradient-Based Termination (Thinking Engine)

The Agent Kernel uses **gradient-based termination** rather than fixed iteration counts. This enables adaptive thinking that stops when convergence is reached, not when an arbitrary counter expires.

#### The Gradient Concept

The **gradient** measures "change in knowledge/understanding" between iterations:

```
gradient = Δ(TupleState_n, TupleState_n-1)

When gradient is significant: Keep learning
When gradient is insignificant: Stop (converged)
```

#### Gradient Components

| Component | Measures | Significant If |
|-----------|----------|----------------|
| **Knowledge** | New entities, relations, insights | At least 1 new insight |
| **Invariant** | Refinement of success criteria | More precise or testable |
| **Evidence** | Strengthening of evidence layers | Moved up 1+ layer |
| **Confidence** | Change in certainty | Uncertainty meaningfully reduced |

#### Termination Rule

```
If ALL gradient components = insignificant → TERMINATE
If ANY gradient component = significant → CONTINUE
```

#### The `/run` Command (Thinking Engine)

`/run` wraps `/step` in a gradient-based loop. It's the "thinking engine" that runs until Claude stops learning:

```
┌─────────────────────────────────────────────────────────────┐
│  /run (The Thinking Engine)                                  │
│  - Loop control                                              │
│  - Gradient evaluation                                       │
│  - Termination decision                                      │
│  - RuntimeState management                                   │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ calls repeatedly until gradient → 0
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  /step (Single Tuple Execution)                              │
│  - Intent detection                                          │
│  - Command routing                                           │
│  - Slot filling                                              │
│  - Single-pass result                                        │
└─────────────────────────────────────────────────────────────┘
                         │
                         │ routes to primitives
                         ▼
┌─────────────────────────────────────────────────────────────┐
│  Primitives (/explore, /validate, /trace, etc.)              │
└─────────────────────────────────────────────────────────────┘
```

#### Termination Conditions (Priority Order)

| Condition | Priority | When | Status |
|-----------|----------|------|--------|
| **User interrupt** | 0 (highest) | User signals stop | `interrupted` |
| **Invariant satisfied** | 1 | Check slot = PASS with Layer 3+ | `success` |
| **Gradient insignificant** | 2 | All components = NO | `converged` |
| **Zero gradient** | 2 | 2+ consecutive insignificant | `stuck` |
| **Max iterations** | 3 (safety) | iteration >= 20 | `limit_reached` |

#### Zero Gradient Detection (Stuck State)

If 2+ consecutive iterations have insignificant gradient, `/run` detects a "stuck" state:

```
Iteration 5: Gradient = insignificant
Iteration 6: Gradient = insignificant

→ Zero gradient detected!
→ Status: stuck
→ Recommendation: Reframe problem or seek user input
```

#### RuntimeState Persistence

Each `/run` execution saves state to `.claude/state/runs/`:

```
.claude/state/runs/
└── 2026-01-20-implement-caching-layer.yaml
    ├── task: "implement a caching layer"
    ├── iterations: 4
    ├── status: converged
    ├── gradient_history: [...]
    └── final_tuple: {...}
```

**See**: `.claude/commands/run.md`, `.claude/kernel/schema.yaml` (GradientProtocol)

---

## File Structure

```
.claude/
├── CLAUDE.md              # Ground truth contract (Tier-0 principles)
├── AGENT-KERNEL.md        # This document (architecture overview)
├── kernel/                # Unified Ontological Framework
│   └── schema.yaml        # Universal component signature & protocol
├── commands/              # Slash command definitions (Layer 0)
│   ├── README.md          # Command index
│   ├── metadata.yaml      # Command ontology and routing (v3.0)
│   ├── step.md            # Single tuple execution
│   ├── run.md             # Thinking engine (loop with gradient)
│   ├── explore.md
│   ├── validate.md
│   └── ...
├── domain_packs/          # DSLP definitions (Layer 2)
│   ├── registry.yaml      # DSLP registry
│   ├── web-motion/        # Animation DSL
│   │   ├── schema.yaml
│   │   ├── patterns.yaml
│   │   └── backends.yaml
│   └── ...
├── specs/                 # Feature specifications (Layer 1)
│   ├── schema.yaml        # feature_contract DSL schema
│   └── <feature>/         # Individual feature specs
│       ├── spec.yaml
│       ├── invariants.md
│       ├── constraints.md
│       └── acceptance.md
├── invariants/            # Behavioral invariants (Layer 1)
│   ├── schema.yaml        # behavioral_invariant DSL schema
│   └── *.md               # Individual invariant specs
├── skills/                # Domain expertise modules
│   ├── README.md          # Skill index
│   ├── deployment/
│   ├── testing-workflow/
│   ├── dslp-core/         # DSLP processing skill
│   ├── domain-web-animation/  # Web animation skill
│   └── ...
├── principles/            # Decision-making rules (Tier-1/2/3)
│   ├── README.md          # Principle index
│   ├── index.md           # Routing index
│   ├── deployment-principles.md
│   └── ...
├── state/                 # Runtime state
│   ├── convergence/       # Verification status
│   ├── checkpoints/       # Session checkpoints
│   └── runs/              # /run execution history
├── journals/              # Decision logs
├── observations/          # Runtime observations
├── templates/             # Semantic Inheritance templates
│   └── registry.yaml      # Template registry
├── evolution/             # /evolve reports
└── diagrams/              # Architecture diagrams

docs/
├── README.md              # Documentation index
├── guides/                # How-to guides
│   ├── README.md
│   ├── thinking-tuple-protocol.md
│   └── ...
├── adr/                   # Architecture Decision Records
└── deployment/            # Deployment documentation
```

---

## Glossary

### Core Terms

| Term | Definition |
|------|------------|
| **Agent Kernel** | The complete system of prompts, skills, commands, principles, and documentation that shapes Claude's reasoning |
| **Command** | Slash-invokable operation that triggers a specific reasoning mode (e.g., `/explore`, `/validate`) |
| **Skill** | Auto-discovered knowledge module for domain-specific expertise (e.g., `deployment`, `testing-workflow`) |
| **Principle** | Decision-making rule that guides trade-off reasoning (organized in Tiers 0-3) |
| **Spec** | Feature contract that defines acceptance criteria and invariants (instance of a DSLP) |
| **DSLP** | Domain-Specific Language Protocol - defines vocabulary/grammar for specifications in a domain |
| **Domain Pack** | Collection of schema, patterns, and backends that define a DSLP |
| **Guide** | How-to documentation that bridges abstract rules to concrete actions |
| **State** | Runtime tracking of verification status and convergence progress |
| **Template** | Abstract structure with slots that children fill with prompts (agent-native class) |

### Semantic Inheritance Terms

| Term | Definition |
|------|------------|
| **Semantic Inheritance** | Agent-native inheritance where children have a "voice" to explain HOW they want to inherit |
| **Template** | Abstract structure with slots - the agent equivalent of abstract classes |
| **Slot** | Placeholder in a template that children fill with prompts - equivalent to abstract methods |
| **Voice** | Child's explanation of inheritance intent - enables semantic merge resolution |
| **MergeStrategy** | How to combine capabilities from multiple parents (sequential, parallel, interleave, etc.) |
| **Directive** | Structural hint for merge: before, after, instead, wrap, filter, transform, interleave, extend |
| **TemplateInstance** | Concrete component that extends templates with fills and voice |
| **Template Expansion** | Process of resolving inheritance at prompt construction time (not runtime dispatch) |

### Protocol Terms

| Term | Definition |
|------|------------|
| **Thinking Tuple** | 5-component reasoning structure: (Constraints, Invariant, Principles, Strategy, Check) |
| **Progressive Evidence** | 4-layer verification from surface (status codes) to ground truth (actual state) |
| **Strategy Mode** | Command as a mode within Strategy pipeline, not independent tool |
| **Invariant** | What must be true at the end of a task for it to be "done" |
| **Convergence** | Progress toward satisfying all invariants (delta = 0) |
| **Gradient** | Change in knowledge/understanding between iterations; used for termination decisions |
| **Zero Gradient** | When 2+ iterations show no meaningful progress; indicates stuck state |
| **Meta Command** | Command that controls execution of other commands (e.g., `/run` wraps `/step` in a loop) |
| **RuntimeState** | Tracks loop progress: iteration count, gradient history, status |

### Metaphysical Primitives (Ontology Atoms)

The Agent Kernel ontology is built on 11 irreducible primitives organized in three categories:

**Static Primitives** (What exists):

| Primitive | Definition | Example |
|-----------|------------|---------|
| **Entity** | A thing that exists | `Lambda`, `Component`, `Endpoint` |
| **Property** | An attribute of an entity | `timeout=30`, `status=running` |
| **Relation** | A connection between entities | `generates`, `contains`, `triggers` |
| **Constraint** | A condition that must hold | preconditions, invariants, cardinality |

**Dynamic Primitives** (What happens):

| Primitive | Definition | Example |
|-----------|------------|---------|
| **State** | A discrete configuration at a point in time | `pending`, `running`, `completed` |
| **Event** | An instantaneous occurrence | `command_invoked`, `error_occurred` |
| **Process** | An extended activity with ordered steps | `/analysis`, `/bug-hunt` sequences |
| **Context** | Framing conditions for reasoning | domain, active principles, environment |

**Computational Primitives** (How to derive and reason):

| Primitive | Definition | Example |
|-----------|------------|---------|
| **Function** | Input→output mapping evaluated at runtime | `gradient()`, `delta()`, `lerp()` |
| **Identity** | Criteria for what makes an entity THE SAME across time or mutation | element identity in sameness tests |
| **Modality** | Alternative worlds or perspectives for hypothetical reasoning | `/what-if` scenarios, counterfactuals |

### Architecture Terms

| Term | Definition |
|------|------------|
| **Three-Layer Architecture** | DSLP (Layer 2) → Specification (Layer 1) → Commands (Layer 0) |
| **Unified Ontological Framework** | Common formal structure built on 11 metaphysical primitives (static: entity, property, relation, constraint; dynamic: state, event, process, context; computational: function, identity, modality) |
| **Domain Polymorphism** | Properties can be domain-agnostic (null) or domain-specific (require domain X) |
| **Investigative Process** | Domain-specific methods for discovering and verifying properties |
| **Agent Protocol** | Typed message format for agent-to-agent communication |
| **Message** | A Component with runtime context (source_agent, timestamp, payload) |
| **Layer 2 (DSLP)** | Meta-layer defining vocabulary/grammar for a domain |
| **Layer 1 (Spec)** | Instance of a DSLP - declarative desired state |
| **Layer 0 (Command)** | Operation that creates, verifies, or implements a specification |
| **Spec Command** | Command that operates on specifications using a specific DSLP |

### Structural Terms

| Term | Definition |
|------|------------|
| **Tier-0** | Core principles that apply to EVERY task (9 principles in CLAUDE.md) |
| **Tier-1/2/3** | Context-specific principles loaded dynamically by task type |
| **Progressive Disclosure** | Skill structure: SKILL.md (quick) → Supporting docs (detailed) |
| **Hub-Spoke** | Multi-project pattern: central repo (hub) + service-specific repos (spokes) |

---

## When to Reference the Agent Kernel

Use **"Agent Kernel"** when discussing:

1. **The system as a whole**: "The Agent Kernel includes 27 principles..."
2. **Architecture decisions**: "We should add this pattern to the Agent Kernel"
3. **Cross-component interactions**: "Commands and skills work together in the Agent Kernel"
4. **Evolution**: "The /evolve command updates the Agent Kernel based on practice"

Use **specific component names** when discussing:

1. **Individual commands**: "Use /explore to find alternatives"
2. **Individual skills**: "The deployment skill covers zero-downtime"
3. **Individual principles**: "Principle #1 (Defensive Programming) requires..."

---

## Maintaining the Agent Kernel

### Evolution Cycle

```
Practice → Observe → Abstract → Document → Practice
```

1. **Practice**: Execute tasks using the Agent Kernel
2. **Observe**: Notice patterns (via `/observe`, `/journal`)
3. **Abstract**: Extract reusable patterns (via `/abstract`)
4. **Document**: Update skills, principles, commands (via `/evolve`)
5. **Practice**: Apply updated Agent Kernel to new tasks

### /evolve Command

The `/evolve` command detects drift between documented principles and actual practices:

```bash
/evolve              # Review all areas
/evolve testing      # Focus on testing patterns
/evolve deployment   # Focus on deployment practices
```

**Output**: Evolution report with proposed updates to skills, principles, commands.

---

## See Also

- **Ground Truth**: `CLAUDE.md` - The contract for how we work
- **Commands**: `.claude/commands/README.md` - Command index
- **Skills**: `.claude/skills/README.md` - Skill index
- **Principles**: `.claude/principles/index.md` - Principle routing
- **Guides**: `docs/guides/README.md` - How-to documentation
- **Architecture**: `.claude/diagrams/thinking-process-architecture.md` - Full architecture diagram
