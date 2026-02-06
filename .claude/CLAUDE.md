# ss-automation - Development Guide

**Meta Ads → Google Sheets Automation**

**CLAUDE.md is the ground truth contract for how we work.**

This document is part of the **Agent Kernel** - the cognitive operating system for AI-assisted development. See [AGENT-KERNEL.md](AGENT-KERNEL.md) for full architecture.

---

## About This Document

Principles are organized by **applicability tier**:
- **Tier-0 (Core)**: Apply to EVERY task - documented here
- **Tier-1/2/3 (Context-specific)**: Apply by task/domain - documented in `.claude/principles/`

This reduces token usage by ~60% while maintaining full principle coverage.

---

## Project Context

**Project Type:** Python script automation (no CLI, no database)

**Data Flow:** Meta Ads API → Python processing → Google Sheets

**Key Files:**
- `meta_to_sheets.py` - Main entry point
- `meta_ads_parser.py` - Meta Ads data parsing
- `src/config.py` - Configuration management

**Execution:** `python meta_to_sheets.py`

**Branch Strategy:** `dev` → dev environment | `main` → staging environment | Tags `v*.*.*` → production

For complete component inventory, technology stack, and directory structure, see [Documentation Index](docs/README.md) and [Project Conventions](docs/PROJECT_CONVENTIONS.md).

---

## Tier-0: Core Principles (ALWAYS Apply)

These 16 principles guide EVERY task. They are non-negotiable.

### 0. Linear Task Management (Team Visibility)
For multi-step tasks or long-running sessions, use Linear MCP to create and track issues so the team can monitor progress in real-time.

**When to use Linear**:
- Tasks with 3+ steps that take significant time
- Work that teammates need to review or follow
- Planning sessions where task breakdown helps clarity
- Any work where "what is Claude doing?" matters

**Primary Interface**: Use `/task-manager` command for natural language task management:
```bash
/task-manager "remember: need to add rate limiting"     # Create issue
/task-manager "what's in progress?"                      # Query tasks
/task-manager "done with SS-6"                           # Complete task
/task-manager "blocked on SS-7, waiting for credentials" # Add blocker
/task-manager load                                       # Load active tasks
```

**Direct Linear MCP Tools** (for fine-grained control):
- `linear_createIssue` - Create tasks (team: Ss-automation)
- `linear_updateIssue` - Update status, priority, assignee
- `linear_createComment` - Add progress notes
- `linear_searchIssues` - Find related issues
- `linear_addIssueToCycle` - Add to current sprint

**Workflow**:
1. **Start of task**: `/task-manager add "title"` or `linear_createIssue`
2. **Progress updates**: `linear_createComment` at milestones
3. **Subtasks discovered**: Create child issues or update description
4. **Completion**: `/task-manager done "SS-X"` or update issue state

**Team**: Ss-automation (SS) | **View**: https://linear.app/ss-automation

**Note**: Use Linear (via `/task-manager` or MCP tools) for team-visible work tracking. Use local `TodoWrite` for quick internal checklists that don't need team visibility.

See [/task-manager command](.claude/commands/task-manager.md) for full documentation.

### 1. Defensive Programming
Fail fast and visibly when something is wrong. Silent failures hide bugs. Validate configuration at startup, not on first use. Explicitly detect operation failures (rowcount, status codes). No silent fallbacks or default values that hide error recovery. **Never assume data exists** without validating first. See [code-review skill](.claude/skills/code-review/).

### 2. Progressive Evidence Strengthening
Execution completion ≠ Operational success. Verify through increasingly strong evidence:
- **Layer 1 (Surface)**: Status codes, exit codes (weakest)
- **Layer 2 (Content)**: Payloads, data structures
- **Layer 3 (Observability)**: Traces, logs
- **Layer 4 (Ground truth)**: Actual state changes (strongest)

Never stop at weak evidence—progress until ground truth verified. See [error-investigation skill](.claude/skills/error-investigation/).

### 18. Logging Discipline (Storytelling Pattern)
Log for narrative reconstruction: ERROR (what failed), WARNING (unexpected), INFO (what happened), DEBUG (how). Logs are Layer 3 evidence.

**Narrative**: Beginning (context) → Middle (milestones) → End (✅/❌).

**Boundary logging**: WHERE you log determines WHAT survives Lambda failures. Log at handler boundaries.

See [Logging Discipline Guide](docs/guides/logging-discipline.md) if available.

### 20. Execution Boundary Discipline
**Reading code ≠ Verifying code works.** Before concluding "correct", verify:
- WHERE does code run?
- WHAT environment required?
- WHAT systems called?
- WHAT entity properties?
- HOW verify contract?

See [Execution Boundary Discipline Guide](docs/guides/execution-boundary-discipline.md).

### 23. Configuration Variation Axis
Choose config mechanism by WHAT varies:
- **Secret** → Doppler (or secret manager)
- **Environment-specific** → Doppler (or env vars)
- **Complex structure** → JSON file
- **Static** → Python constant

Read env vars ONCE at startup. See [Configuration Variation Guide](docs/guides/configuration-variation.md) if available.

### 25. Universal Property Verification (Generalized Invariant)

**Core insight**: Many claims are **universal quantifiers** (∀) requiring exhaustive verification, not **existential** (∃) requiring only one example. Derives from A2, A5, A8.

**Claim types**: correctness ("works"), sameness ("matches"), completeness ("all X have Y").

**Protocol**: IDENTIFY claim type → DECOMPOSE into units → ENUMERATE all → VERIFY each → REPORT coverage ("X of Y verified").

**Anti-patterns**:
- **Prominent Sample Bias**: Testing only visible parts, stopping at first success
- **Structural Proxy Bias**: Verifying "exists" instead of "looks/behaves right"
- **Spatial Relationship Blindness**: Missing element arrangement (above/below/inside)

**For sameness**: Decompose into 4 layers (elements, appearance, spatial, behavior). Layer 4 (behavior) REQUIRES runtime testing—see Principle #20.

**Commands**: `/invariant`, `/reconcile`, `/sameness`, `/extract-{structure,style,layout,behavior}`

See [Universal Property Verification Guide](docs/guides/universal-property-verification.md) for full methodology, [sameness-testing skill](.claude/skills/sameness-testing/), and [principles.yaml](.claude/kernel/principles.yaml) for derivation chain.

### 26. Thinking Tuple Protocol (Universal Kernel)

**Meta-Invariant**: Every reasoning episode runs through a Thinking Tuple. The tuple is the OS; commands are apps running on it.

```
Tuple = (Constraints, Invariant, Aspects, Strategy, Check)
```

| Slot | Question | Provides |
|------|----------|----------|
| **Constraints** | What do we have/know? | Facts, limits, context |
| **Invariant** | What must be true at end? | Termination condition |
| **Aspects** | What concerns are active? | Principles + Skills + Strategy bias |
| **Strategy** | What modes to execute? | Pipeline of command-modes |
| **Check** | Did we satisfy invariant? | Verification status (Layers 1-4) |

**Aspects**: Populated via Frame detection → bundles {principles, skills, strategy_bias}. See [aspects.yaml](.claude/kernel/aspects.yaml).

**Strategy**: Pipeline of modes. `/run` wraps `/step` in gradient-based loop that terminates when learning stops.

**Linear Integration**: `/run SS-19` seeds from Linear issue → executes → updates Linear. 5 checkpoint types: User (blocking), Journal, Commit, Evolve, Terminal.

**Error bound**: Without tuples, error ∝ steps × drift. With tuples, error bounded by check frequency.

See [Thinking Tuple Guide](docs/guides/thinking-tuple-protocol.md), [/run command](.claude/commands/run.md), [Frame Registry](.claude/kernel/frames.yaml), [Aspect Registry](.claude/kernel/aspects.yaml).

### 27. Commands as Strategy Modes

Commands are not independent—they are **modes within Strategy**. The complete command ontology is defined in [.claude/commands/metadata.yaml](.claude/commands/metadata.yaml).

**Command Types**:
- **Primitive**: Irreducible operations (~17 commands) - cannot be decomposed further
- **Process**: Ordered sequences of primitives with implied execution order (e.g., `/analysis` = explore→what-if→validate→consolidate)
- **Alias**: Different name for a primitive (e.g., `/compare` = `/what-if`)
- **Meta**: Controls execution of other commands (e.g., `/run` = `/step` in gradient loop)
- **Domain-specialized**: Primitive bound to domain (e.g., `/animate` = DSLP + web_motion)
- **Output mode**: Produces artifacts, not Tuple operations (e.g., `/journal`, `/report`)
- **Utility**: Operational helpers (e.g., `/wt-spin-off`, `/task-manager`)

**Primitive Commands by Tuple Slot**:

| Slot | Commands | Mode |
|------|----------|------|
| **Constraints** | `/explore`, `/observe`, `/context`, `/hypothesis`, `/consolidate`, `/trace` | Expand what we know |
| **Invariant** | `/understand`, `/decompose`, `/specify`, `/feature` | Define what must be true |
| **Strategy** | `/what-if`, `/design` | Plan execution |
| **Check** | `/validate`, `/proof`, `/reflect`, `/invariant`, `/reconcile` | Verify invariant |
| **All** | `/step` | Full tuple orchestration (single pass) |
| **All** | `/run` | Full tuple orchestration (gradient loop) |

**Process Definitions** (ordered step sequences for `/step` routing):
```yaml
/analysis:    [explore → what-if → validate → consolidate]
/bug-hunt:    [observe → trace → hypothesis → validate]
/reproduce:   [observe → decompose → document]
/abstract:    [observe → consolidate → extract_pattern]
/evolve:      [observe → validate → propose_updates → sync_protocol]  # Recursive self-evolution
```

**Alias Resolution** (for `/step` routing):
```yaml
/compare:  → /what-if (multi_way mode)
/summary:  → /consolidate (communication focus)
/explain:  → /understand (communication focus)
/research: → /explore (thorough mode)
/impact:   → /trace (forward mode)
```

**Domain-Specialized Commands**:
| Command | Base | Domain |
|---------|------|--------|
| `/animate` | dslp_pipeline | web_motion |
| `/architect` | design | aws_architecture |
| `/refacter` | design | code_refactoring |
| `/prune` | analyze | dead_code_detection |
| `/sameness` | validate | ui_comparison |
| `/squeeze` | explore | behavioral_fuzzing |
| `/locate` | explore | code_navigation |
| `/deploy` | reconcile | deployment |

**Chaining**: Strategy can chain modes. Each mode updates tuple state before next mode executes.

**Internal Modes**: Beyond slash commands, internal modes exist for micro-operations:
- `summarize`, `rewrite_simple`, `extract_criteria`, `compare_two`, `extract_pattern`
- `sync_protocol` (Protocol compliance sync for `/evolve protocol`)
- `check_coherence` (System coherence check for `/evolve kernel`)

**Recursive Self-Evolution** (`/evolve`):

The Agent Kernel has a special meta-property: `/evolve` can detect when IT ITSELF is out of sync with the system it's meant to evolve. This closure property enables meta-system integrity.

```
/evolve protocol  → Sync command files with metadata.yaml Protocol
/evolve kernel    → Check coherence of entire Agent Kernel system

Key insight: /evolve protocol includes /evolve itself in scope.
When Principle #29 was added, /evolve needed Protocol fields.
/evolve kernel detects this and proposes self-update.
```

This recursive property ensures the Agent Kernel can maintain its own consistency as it evolves.

See [Command Metadata](.claude/commands/metadata.yaml) for complete ontology and [Command Mode Specifications](.claude/commands/README.md) for individual command docs.

### 28. DSLP Framework Integration (Pattern-Based Reasoning)

**Core Insight**: DSLP (DSL-driven Semantic Layer Protocol) is a **meta-layer** that defines vocabulary/grammar for specifications in a domain. Specs are instances of DSLPs; commands operate on specs.

**Architecture**: Commands → Specs → DSLPs (each layer more abstract)

**Pipeline**: L0 (intent) → L1 (semantic spec) → L2 (pattern plan) → L3 (implementation plan) → L4 (artifacts)

**Registered DSLPs**: `feature_contract`, `behavioral_invariant`, `web_motion`, `api_contract`, `aws_architecture`, `code_complexity`. See [registry.yaml](.claude/domain_packs/registry.yaml).

**Delta acceptance**: Δ ≤ 0.03 (97% match). Formula weights: 10% elements + 30% appearance + 20% spatial + 40% behavior.

**Commands**: `/animate`, `/feature`, `/invariant` each operate on domain-specific DSLPs.

See [DSLP Architecture Guide](docs/dslp-architecture.md), [Domain Packs](.claude/domain_packs/), and [/animate command](.claude/commands/animate.md).

### 29. Unified Ontological Framework (Agent Protocol)

**Problem**: Agent Kernel components have heterogeneous formats, making parallel orchestration difficult.

**Solution**: All components share a **universal formal structure** built on **11 irreducible metaphysical primitives** enabling typed message passing between agents.

**The 11 Primitives** (atoms of the ontology):
- **Static** (what exists): Entity, Property, Relation, Constraint
- **Dynamic** (what happens): State, Event, Process, Context
- **Computational** (how to reason): Function, Identity, Modality

**Universal Component Signature**: Every component declares `{domain, entities, relations, properties, constraints, tuple_binding}`. Properties are domain-agnostic (`null`) or domain-specific (`X`).

**Domain Polymorphism**: Commands like `/invariant` detect domain from task and bind to appropriate investigative process (e.g., `website` → `sameness_verification` with 4-layer methods).

**Agent Protocol Benefits**: Typed messages + formal routing + parallel execution. Agents run in parallel, results merge via protocol to Tuple slots.

See [Kernel Schema](.claude/kernel/schema.yaml) and [Agent Kernel Architecture](AGENT-KERNEL.md).

### 30. Semantic Inheritance (Agent-Native Composability)

**Problem**: How do Agent Kernel components compose? Traditional OOP uses runtime method dispatch, but Claude is a reasoning engine that processes prompts.

**Solution**: **Semantic Inheritance** - children have a "voice" to explain HOW they want to inherit from parents. Templates are agent-native abstract classes; children fill slots with prompts.

**Key Concepts**: Template (abstract structure) → Slot (placeholder) → Voice (inheritance intent) → MergeStrategy (multi-parent resolution).

**Voice Directives**: `before`, `after`, `instead`, `wrap`, `filter`, `transform`, `interleave`, `extend` - each expresses different inheritance intent.

**Base Templates**: `investigator`, `synthesizer`, `validator`, `explorer`, `deployer` - each with slots for systematic workflows.

**Why Voice Matters**: Traditional inheritance offers only `accept`/`override`/`super()`. Semantic inheritance enables context adaptation, self-documentation, and flexible merge strategies via natural language intent.

See [Template Registry](.claude/templates/registry.yaml) and [Kernel Schema](.claude/kernel/schema.yaml).

### 31. Execution Modes (Chat vs Agent Kernel)

**Problem**: When should Claude use the full Agent Kernel protocol vs respond conversationally? Automatic detection creates fuzzy boundaries and prevents benchmarking.

**Solution**: Two explicit execution modes with clean separation:

| Mode | Prompt Processing | State | Termination | Best For |
|------|-------------------|-------|-------------|----------|
| **Chat** (default) | Direct response | Conversation only | User-controlled | Quick questions, simple edits |
| **Agent Kernel** | `/run` → `/step` → primitives | RuntimeState + Tuple | Gradient-based | Complex implementations |

**Mode Commands**:
```bash
/kernel                  # Enter Agent Kernel mode
/kernel "implement X"    # Enter and start task immediately
/kernel SS-19            # Enter and seed from Linear issue

/chat                    # Return to chat mode

/mode                    # Check current mode
/mode kernel             # Switch to kernel mode
/mode chat               # Switch to chat mode
```

**Agent Kernel Mode Behavior**:
When in Agent Kernel mode, ALL prompts route through the full protocol:
```
User: "implement rate limiting"
  ↓ (automatic routing)
/run "implement rate limiting"
  ↓
/step → primitives → gradient evaluation → ...
```

**Chat Mode Behavior**:
Normal conversational Claude. Commands available when explicitly invoked.

**Why Two Modes?**

1. **Right-sized execution**: Not every task needs tuple machinery
2. **Benchmark value**: Chat mode = baseline, Kernel mode = enhanced
   ```
   Δ = Performance(Kernel) - Performance(Chat) = Agent Kernel value add
   ```
3. **User agency**: Explicit choice over execution context
4. **Mental clarity**: Always know which mode you're in

**When to Use Each**:

| Task Type | Recommended Mode |
|-----------|------------------|
| Quick questions | Chat |
| Simple edits | Chat |
| Exploration | Chat |
| Complex implementations | Kernel |
| Spec-driven development | Kernel |
| Team-visible work | Kernel |
| Long-running sessions | Kernel |

**State Preservation**:
Exiting Kernel mode saves RuntimeState to `.claude/state/runs/` for resumption.

See [/kernel command](.claude/commands/kernel.md), [/chat command](.claude/commands/chat.md), and [/mode command](.claude/commands/mode.md).

### 32. Cognitive Architecture (Unified Backend)

**Problem**: Static "mode" layer (focused/divergent/deliberative) was redundant—primitives already specify HOW to think via prompts.

**Solution**: **Unified execution backend** where `/step` dynamically decides agent count based on `execution_hints` and task context.

**Architecture Layers**:
- `/run`: WHEN to stop (gradient-based termination)
- `/step`: WHAT + HOW (selects primitive, decides agent count)
- Claude-Flow Backend: EXECUTE (agents=1 or swarm coordination)
- Activation Patterns: Agents as "how-to" patterns (coder, researcher, reviewer)
- Neural Substrate: Token prediction = pattern completion

**Dynamic Decision**: `/step` reads `primitive.execution_hints` (parallelizable, max_agents, model_preference) and context to decide agent count. Results route to Tuple slots via Message protocol.

**Key Insight**: Layers don't "command"—they **enable**. Metacognition monitors, Cognition coordinates, Patterns emerge from Substrate.

**Cognitive Mapping**: Working memory = Tuple, Cognitive strategies = Principles, Feeling of knowing = Gradient, Parallel processing = Swarm, Long-term memory = HNSW.

See [Executor Registry](.claude/kernel/executors.yaml) and [ExecutorSpec in Schema](.claude/kernel/schema.yaml).

### 33. Consciousness Architecture

**Problem**: Without a coherent mental model, CLAUDE.md/Blackboard/Agent Kernel/Claude Code get misused.

**Solution**: **Consciousness Architecture** maps to functional consciousness from cognitive science.

**Key Insight**: The **Self layer** (CLAUDE.md) is the breakthrough—explicit identity/preferences/values that shape ALL processing. This makes it *consciousness* architecture, not merely cognitive.

**Four-Layer Model**:
- **Self** (CLAUDE.md): Identity, always present, shapes all cognition
- **Memory**: Episodic (Blackboard, "what happened"), Semantic (Graphiti, "what's true"), Procedural (Agent Kernel, "how to think")
- **Working Memory** (Tuple): Active problem state
- **Cognition + Execution** (Claude Code): Think and act

**Key Rules**: Self layer is small/persistent. Don't mix episodic ("chose X on date Z") with semantic ("X has property Y"). Procedural activates automatically. Don't overload Tuple—offload to memory.

**Dual Process Mapping** (Kahneman): System 1 (fast) = Chat mode. System 2 (slow) = Kernel mode.

See [Consciousness Architecture Guide](docs/guides/consciousness-architecture.md) and [Memory Systems Guide](docs/guides/memory-systems.md).

### 35. Principle Instantiation Discipline

**Problem**: Abstract principles exist but fail in new domains. Claude knows "#1: Validate before use" but doesn't translate to "Read n8n MCP docs before calling."

**Solution**: Before acting in ANY unfamiliar domain, explicitly instantiate abstract principles into domain-specific checks.

**The Abstraction Gap**: `Abstract Principle → GAP → Domain-Specific Check`

**Instantiation Protocol** (run BEFORE acting in unfamiliar domain):
1. **DETECT**: What domain/system? (n8n, Lambda, API, database)
2. **MAP**: Which Tier-0 principles apply? (#1, #2, #20)
3. **INSTANTIATE**: What does each mean HERE? (#1 in n8n = "read schema docs")
4. **CHECKLIST**: Create domain-specific pre-flight checks
5. **EXECUTE**: Run checklist before EVERY operation

**Anti-Pattern: Principle Amnesia** - knowing a principle abstractly but forgetting to apply it in new domains. The principle existed; the instantiation did not.

**Skill Crystallization**: When instantiation patterns stabilize → crystallize into domain skill → automatic loading.

See [n8n-workflow-development skill](.claude/skills/n8n-workflow-development/) and [principles.yaml](.claude/kernel/principles.yaml) for P35 derivation.

---

## Principle Routing Index

**Load additional principles based on current task:**

| If doing... | Load cluster | Principles |
|-------------|--------------|------------|
| **Deploying** | [deployment-principles](.claude/principles/deployment-principles.md) | #6, #11, #15, #19, #21 |
| **Writing tests** | [testing-principles](.claude/principles/testing-principles.md) | #10, #19 |
| **Database/data work** | [data-principles](.claude/principles/data-principles.md) | #3, #5, #14, #16 |
| **Secrets/config** | [configuration-principles](.claude/principles/configuration-principles.md) | #13, #24 |
| **API/error handling** | [integration-principles](.claude/principles/integration-principles.md) | #4, #7, #8, #22 |
| **Debugging/analysis** | [meta-principles](.claude/principles/meta-principles.md) | #9, #12, #17 |
| **MCP / Occam's Razor** | [mcp-adoption-principles](.claude/principles/mcp-adoption-principles.md) | #34 |

See [Principles Index](.claude/principles/index.md) for keyword triggers and multi-cluster scenarios.

---

## Quick Principle Reference

| # | Principle | Tier | Cluster | Applicable |
|---|-----------|------|---------|------------|
| 1 | Defensive Programming | 0 | Core | Yes |
| 2 | Progressive Evidence | 0 | Core | Yes |
| 3 | Database-First Data | 1 | Data | No (no DB) |
| 4 | Type System Integration | 2 | Integration | Yes |
| 5 | Database Migrations | 2 | Data | No (no DB) |
| 6 | Deployment Monitoring | 2 | Deployment | Future |
| 7 | Loud Mock Pattern | 2 | Integration | Yes |
| 8 | Error Handling Duality | 2 | Integration | Yes |
| 9 | Feedback Loop Awareness | 3 | Meta | Yes |
| 10 | Testing Anti-Patterns | 2 | Testing | Yes |
| 11 | Artifact Promotion | 2 | Deployment | Future |
| 12 | OWL Relationship Analysis | 3 | Meta | Yes |
| 13 | Secret Management | 2 | Configuration | Yes |
| 14 | Database Resource Naming | 1 | Data | No (no DB) |
| 15 | Infrastructure-App Contract | 2 | Deployment | Future |
| 16 | Timezone Discipline | 1 | Data | Yes |
| 17 | Shared Virtual Environment | 3 | Meta | No |
| 18 | Logging Discipline | 0 | Core | Yes |
| 19 | Cross-Boundary Testing | 2 | Testing/Deployment | Yes |
| 20 | Execution Boundary | 0 | Core | Yes |
| 21 | Deployment Blocker | 2 | Deployment | Future |
| 22 | LLM Observability | 2 | Integration | No (no LLM) |
| 23 | Configuration Variation | 0 | Core | Yes |
| 24 | External Service Credentials | 2 | Configuration | Yes |
| 25 | Universal Property Verification | 0 | Core | Yes |
| 26 | Thinking Tuple Protocol | 0 | Core | Yes |
| 27 | Commands as Strategy Modes | 0 | Core | Yes |
| 28 | DSLP Framework Integration | 0 | Core | Yes |
| 29 | Unified Ontological Framework | 0 | Core | Yes |
| 30 | Semantic Inheritance | 0 | Core | Yes |
| 31 | Execution Modes | 0 | Core | Yes |
| 32 | Cognitive Architecture | 0 | Core | Yes |
| 33 | Consciousness Architecture | 0 | Core | Yes |
| 34 | Occam's Razor Implementation | 0 | Core | Yes |
| 35 | Principle Instantiation Discipline | 0 | Core | Yes |

**Legend**: Yes = applies now | Future = when deployment added | No = not applicable

---

## Extension Points

1. **Adding Business Logic**: Create modules in `src/` → integrate into main script (`meta_to_sheets.py`).

2. **Adding Data Sources**: Create parser module (like `meta_ads_parser.py`) → integrate into processing pipeline.

3. **Adding Output Targets**: Extend Google Sheets integration or add new output formats.

4. **Adding Scheduling**: Integrate with cron, AWS Lambda, or GitHub Actions for automated execution.

---

## Automated Pipeline: Linear → GitHub → Claude

This project uses an automated pipeline where team ideas in Linear trigger PRD generation and implementation.

### Pipeline Flow

```
Linear (idea) → Pipedream → GitHub Issue → Claude (PRD) → Human Review → Claude (Implementation) → PR Merge
```

### PRD Generation Guidelines

When generating PRDs via GitHub Actions, create files in `.claude/specs/{slug}/`:

**spec.yaml** - Feature contract:
```yaml
dslp: feature_contract
version: "1.0"
objective: {slug}
description: |
  What this feature does
owner: TBD
created: {date}
environments: [dev, prd]
dependencies: []
refs:
  invariants: []
  specs: []
```

**invariants.md** - What must be true (5-layer verification):
- L0 (User): User-facing behavior
- L1 (Service): API/service behavior
- L2 (Data): Data requirements
- L3 (Infra): Infrastructure requirements
- L4 (Config): Configuration requirements

**constraints.md** - Limitations and boundaries

**acceptance.md** - Testable acceptance criteria

### Implementation Guidelines

When implementing from PRD:
1. **Read the full PRD** before starting
2. **Follow existing patterns** in the codebase
3. **Write tests** that verify acceptance criteria
4. **Create focused PRs** - one feature per PR
5. **Reference the issue** - include `Closes #N` in PR description

### Workflow Files

- `.github/workflows/linear-idea-to-prd.yml` - Triggered by Linear ideas
- `.github/workflows/claude-respond.yml` - Responds to @claude mentions
- `.github/workflows/claude-implement.yml` - Implements approved PRDs
- `.github/workflows/cleanup-claude-branches.yml` - Cleans up after merge

See [Pipeline Setup Guide](docs/guides/linear-github-claude-pipeline-setup.md) for configuration.

---

## References

### Agent Kernel Components

- **Agent Kernel Architecture**: [AGENT-KERNEL.md](AGENT-KERNEL.md) - Complete system overview and glossary
- **Commands**: [.claude/commands/README.md](.claude/commands/README.md) - Slash command definitions
- **Skills**: [.claude/skills/README.md](.claude/skills/README.md) - Executable workflows and checklists
- **Principles**: [.claude/principles/](.claude/principles/) - Context-specific principles by task/domain
- **Specifications**: [.claude/specs/](.claude/specs/) - Spec-driven development by objective
- **Convergence State**: [.claude/state/](.claude/state/) - Runtime verification and checkpoint tracking
- **Invariants**: [.claude/invariants/](.claude/invariants/) - System invariant checklists

### Project Documentation

- **Project Conventions**: [docs/PROJECT_CONVENTIONS.md](docs/PROJECT_CONVENTIONS.md) - Directory structure, naming patterns, CLI commands
- **Implementation Guides**: [docs/guides/README.md](docs/guides/README.md) - Comprehensive how-to guides
- **Documentation Index**: [docs/README.md](docs/README.md) - Complete documentation index
- **Architecture Decisions**: [docs/adr/README.md](docs/adr/README.md) - ADRs for major technology choices
- **Deployment**: [docs/deployment/](docs/deployment/) - Complete deployment guides and runbooks
- **Code Style**: [docs/CODE_STYLE.md](docs/CODE_STYLE.md) - Detailed coding patterns and conventions
