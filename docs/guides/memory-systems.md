# Memory Systems Guide

This guide maps cognitive psychology's memory taxonomy to the Agent Kernel tooling stack. Understanding these mappings helps you choose the right storage mechanism for different types of information.

---

## Memory Taxonomy Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        AGENT MEMORY ARCHITECTURE                         │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  DECLARATIVE (Explicit retrieval - "I remember that...")                │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  EPISODIC              │  SEMANTIC            │  SOURCE          │   │
│  │  Blackboard MCP        │  Graphiti MCP        │  Git + Provenance│   │
│  │  "What happened"       │  "What is true"      │  "Where from"    │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  NON-DECLARATIVE (Implicit activation - "I just know how...")           │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  PROCEDURAL            │  PRIMING             │  HABIT           │   │
│  │  Agent Kernel MCP      │  Context Window      │  Hooks/Actions   │   │
│  │  "How to think"        │  "What's active"     │  "Auto-triggers" │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  META-MEMORY (Knowing about knowing)                                    │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  CONFIDENCE            │  PROSPECTIVE         │  FLASHBULB       │   │
│  │  Gradient/Uncertainty  │  Linear MCP          │  Critical Events │   │
│  │  "How sure am I"       │  "What to do later"  │  "Never forget"  │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
│  WORKING MEMORY (Active processing)                                     │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  Thinking Tuple                                                  │   │
│  │  "What I'm holding in mind right now"                           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Complete Memory → Tooling Map

| Memory Type | Human Function | Tool Mapping | MCP? | Contents |
|-------------|----------------|--------------|------|----------|
| **Episodic** | "What happened to me" | Blackboard | Yes (to build) | ADRs, journals, run logs |
| **Semantic** | "Facts about the world" | Graphiti | Yes (exists) | Entities, relations |
| **Procedural** | "How to do things" | Agent Kernel | Yes (built) | Principles, commands |
| **Working** | "Current thoughts" | Thinking Tuple | In-context | Constraints, invariant |
| **Priming** | "What's active" | Context Window | Native | Recent conversation |
| **Prospective** | "What to do later" | Linear | Yes (exists) | Tasks, reminders |
| **Source** | "Where I learned it" | Git + Provenance | Partial | Blame, citations |
| **Metamemory** | "What I know/don't know" | Confidence tracking | To add | Certainty levels |
| **Flashbulb** | "Critical events" | Blackboard (special) | To add | Post-mortems |
| **Habit** | "Automatic behaviors" | Hooks/Actions | Native | Pre-commit, watchers |

---

## Detailed Memory Types

### 1. Episodic Memory → Blackboard MCP

**Human**: "I remember trying to deploy on Friday and it failed because of the VPC endpoint..."

**Agent**: Path-dependent records with temporal and causal context.

```yaml
# Example Blackboard entry
type: episode
timestamp: 2026-01-27T14:30:00Z
event: deployment_failure
context:
  what_happened: "Lambda timeout connecting to RDS"
  why: "VPC endpoint missing for Secrets Manager"
  decision: "Added VPC endpoint, documented in ADR-007"
  outcome: "Deployment succeeded after fix"
causality:
  caused_by: [SS-15]  # The task that triggered this
  led_to: [ADR-007, SS-16]  # Downstream effects
```

**Key Properties**:
- **Temporal ordering**: Events have timestamps
- **Causal links**: Events connect to causes and effects
- **Narrative structure**: Answers "why did we decide X?"

**Storage**: `.claude/state/blackboard/`

---

### 2. Semantic Memory → Graphiti / Knowledge Graph

**Human**: "Lambda functions have a 15-minute timeout limit"

**Agent**: Facts, entities, and relationships (context-free).

```yaml
# Example Graphiti entries
entities:
  - id: aws_lambda
    type: Service
    properties:
      max_timeout: 900s
      memory_range: [128MB, 10GB]

  - id: ss_automation_project
    type: Project
    properties:
      language: Python
      cloud: AWS

relations:
  - subject: ss_automation_project
    predicate: uses
    object: aws_lambda
```

**Key Properties**:
- **Context-free**: Facts don't need narrative
- **Compositional**: Facts combine to infer new facts
- **Queryable**: Can ask arbitrary questions

**Storage**: Graphiti MCP (external service)

---

### 3. Procedural Memory → Agent Kernel MCP

**Human**: "I know how to ride a bike" (can do it but can't easily explain)

**Agent**: Internalized patterns for HOW to think and act.

```yaml
# Example procedural knowledge
principles:
  defensive_programming:
    trigger: "writing code"
    pattern: "validate inputs, fail fast, explicit errors"

  progressive_evidence:
    trigger: "verifying claims"
    pattern: "Layer 1 → 2 → 3 → 4, never stop at weak evidence"

commands:
  explore:
    trigger: "need options"
    pattern: "enumerate alternatives, assess tradeoffs, don't commit"
```

**Key Properties**:
- **Skill-based**: Knowing HOW, not WHAT
- **Automatic**: Activates without conscious retrieval
- **Chunked**: Complex procedures as single units

**Storage**: Agent Kernel MCP (shared across projects)

---

### 4. Working Memory → Thinking Tuple

**Human**: Holding a phone number in mind while dialing.

**Agent**: Active problem state during reasoning.

```yaml
# Example Thinking Tuple
Tuple:
  Constraints: ["Python project", "Meta Ads API", "need caching"]
  Invariant: "Response time < 100ms"
  Principles: [defensive_programming, progressive_evidence]
  Strategy: [explore, what_if, validate]
  Check: pending
```

**Key Properties**:
- **Limited capacity**: Can only hold so much
- **Actively maintained**: Requires attention
- **Transient**: Clears when task completes

**Storage**: In-context (conversation + tuple state)

---

### 5. Priming → Context Window

**Human**: Seeing "doctor" makes "nurse" come to mind faster.

**Agent**: Recently activated context influences processing.

**Contents**:
- CLAUDE.md (self/preferences primed)
- Recent conversation (topics primed)
- Last tool results (patterns primed)
- System reminders (constraints primed)

**Key Properties**:
- **Automatic**: You don't choose what's primed
- **Implicit**: Affects processing without awareness
- **Recency-weighted**: Recent > distant

**Storage**: Native (Claude Code context window)

---

### 6. Prospective Memory → Linear MCP

**Human**: "Remember to buy milk on the way home"

**Agent**: Future intentions and scheduled actions.

```yaml
# Example prospective entries
intentions:
  - id: SS-25
    what: "Add rate limiting to API"
    when: "after SS-24 is done"
    trigger: "SS-24 completion"

  - id: SS-30
    what: "Review deployment logs"
    when: "Monday morning"
    trigger: "scheduled"
```

**Key Properties**:
- **Trigger-based**: Activates when conditions met
- **Monitored**: System watches for triggers
- **Team-visible**: Others can see intentions

**Storage**: Linear MCP (existing integration)

---

### 7. Source Memory → Git + Provenance

**Human**: "I know this fact, but where did I learn it?"

**Agent**: Tracking WHERE knowledge came from.

```yaml
# Example source tracking
fact: "Use Redis for caching"
sources:
  - type: adr
    ref: ADR-012
    date: 2026-01-15
  - type: conversation
    ref: session-abc123
    date: 2026-01-20
  - type: web
    ref: https://redis.io/docs/...
    date: 2026-01-22
```

**Key Properties**:
- **Enables trust**: Can verify claims
- **Enables updates**: Know what to update when source changes
- **Enables debugging**: Trace incorrect beliefs

**Storage**: Git blame + explicit provenance fields

---

### 8. Metamemory → Confidence Tracking

**Human**: "I'm pretty sure about X, but uncertain about Y"

**Agent**: Knowing what you know (and don't know).

```yaml
# Example metamemory
beliefs:
  - claim: "Lambda timeout is 15 min"
    confidence: 0.99
    source: aws_docs

  - claim: "Redis is best for this use case"
    confidence: 0.7
    source: exploration_session
    needs_validation: true
```

**Key Properties**:
- **Second-order knowledge**: Knowledge about knowledge
- **Guides behavior**: Uncertain beliefs need validation
- **Prevents overconfidence**: Explicit uncertainty

**Storage**: Confidence fields in Blackboard + Graphiti

---

### 9. Flashbulb Memory → Critical Incident Records

**Human**: "I remember exactly where I was on 9/11"

**Agent**: Highly salient events that deserve special preservation.

```yaml
# Example flashbulb entry
type: critical_incident
salience: high
timestamp: 2026-01-20T03:45:00Z
event: production_outage
details:
  impact: "4 hours downtime"
  root_cause: "Database connection exhaustion"
  resolution: "Connection pooling added"
  lessons:
    - "Always set connection limits"
    - "Monitor connection count"
preserve_forever: true
```

**Key Properties**:
- **High salience**: Emotionally/operationally significant
- **Rich detail**: Preserves context
- **Long retention**: Never garbage-collected

**Storage**: Special Blackboard category with retention policy

---

### 10. Habit Memory → Hooks / Automation

**Human**: Automatically locking the door when leaving (no conscious thought).

**Agent**: Automatic behaviors triggered by context.

```yaml
# Example hooks (habit memory)
hooks:
  - trigger: pre_commit
    action: run_linter
    conscious: false  # Runs automatically

  - trigger: file_saved
    pattern: "*.py"
    action: format_black
    conscious: false
```

**Key Properties**:
- **Automatic**: No deliberation required
- **Context-triggered**: Activates on cues
- **Efficient**: Frees cognitive resources

**Storage**: Claude Code hooks, GitHub Actions, file watchers

---

## Design Principles

### Episodic vs Semantic: Don't Mix!

| Episodic (Blackboard) | Semantic (Graphiti) |
|-----------------------|---------------------|
| "We chose Redis because of X on date Y" | "Redis supports clustering" |
| "The deployment failed at 3pm" | "Lambda has 15-min timeout" |
| "I explored three options" | "Option A costs $X/month" |

**Rule**: If it has a timestamp or causality → Episodic. If it's a standalone fact → Semantic.

### Procedural Is Implicit

Don't store "how to validate" as a document to read. Store it as a principle that activates automatically when validation is needed.

**Anti-pattern**: "Read the validation guide before validating"
**Correct**: Principle #2 (Progressive Evidence) activates when verification intent detected

### Working Memory Is Limited

Don't try to hold everything in the Thinking Tuple. Offload to episodic/semantic memory.

**Anti-pattern**: Tuple.Constraints = [everything discovered in 10 iterations]
**Correct**: Tuple.Constraints = [current relevant subset]; rest in Blackboard

### Source Memory Enables Trust

Always track where facts came from. Without source memory, you can't:
- Update beliefs when sources change
- Resolve conflicting information
- Debug incorrect assumptions

---

## Implementation Status

| Memory Type | Tool | Status |
|-------------|------|--------|
| Episodic | Blackboard MCP | To build |
| Semantic | Graphiti MCP | Available (external) |
| Procedural | Agent Kernel MCP | Built |
| Working | Thinking Tuple | Built (in Protocol) |
| Priming | Context Window | Native |
| Prospective | Linear MCP | Available |
| Source | Git + Provenance | Partial |
| Metamemory | Confidence tracking | To add |
| Flashbulb | Critical incidents | To add |
| Habit | Hooks | Native |

---

## See Also

- [Consciousness Architecture Guide](consciousness-architecture.md) - Overall system architecture (base layer)
- [Thinking Tuple Protocol](thinking-tuple-protocol.md) - Working memory details
- [Agent Kernel Schema](.claude/kernel/schema.yaml) - Formal type definitions
