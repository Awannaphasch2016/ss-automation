# Consciousness Architecture Guide

This guide explains the **Consciousness Architecture**—a multi-layered system for AI agents mapped to functional consciousness from cognitive science. Each layer has a precise cognitive analogue, and the architecture can be extended via programming or prompting techniques.

---

## Why "Consciousness" Not Just "Cognitive"?

**The breakthrough is the Self layer.**

Standard cognitive architectures (ACT-R, SOAR, etc.) model perception, memory, and reasoning—but they don't explicitly model **identity**. This architecture includes a dedicated **Self layer** (CLAUDE.md) that represents:
- Who the agent is
- What it values
- What preferences shape its decisions

This is what makes it a *consciousness* architecture rather than merely *cognitive*. The Self layer is always present, shapes all processing, and can evolve through experience—mirroring how human consciousness has a persistent sense of "I" that colors all experience.

**Important Note**: We're implementing *functional consciousness* (the architecture that consciousness research has identified), not claiming *phenomenal consciousness* (subjective experience). This is a pragmatic engineering approach, not a philosophical claim.

---

## Terminology

Before diving in, let's establish clear naming:

| Term | Definition | Location |
|------|------------|----------|
| **Agent Kernel Protocol** | The specification and theory (principles, commands, schemas, patterns) | `.claude/` + `docs/` |
| **Agent Kernel MCP** | The MCP server implementation that exposes Protocol tools | `agent-kernel-mcp/` repo |
| **Agent Kernel Runtime** | The running system (Protocol + MCP + all integrations) | Deployed system |

Use these terms precisely:
- "Update the Agent Kernel Protocol" = modify `.claude/` files
- "Deploy Agent Kernel MCP" = install/run the MCP server
- "The Agent Kernel Runtime includes..." = referring to the full integrated system

---

## The Four-Layer Architecture

The Consciousness Architecture is organized into four primary layers:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     CONSCIOUSNESS ARCHITECTURE                           │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  SELF / IDENTITY                                                 │    │
│  │  CLAUDE.md                                                       │    │
│  │  "Who am I? What do I value? What are my preferences?"          │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              ↓ constrains                                │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  EPISODIC MEMORY                    SEMANTIC MEMORY              │    │
│  │  Blackboard MCP                     Graphiti / Knowledge Graph   │    │
│  │  "What happened to me?"             "What do I know?"            │    │
│  │  ADRs, journals, decision trails    Entities, facts, relations   │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              ↓ informs                                   │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  METACOGNITION                                                   │    │
│  │  Agent Kernel MCP                                                │    │
│  │  "Am I thinking well? How should I think about this?"           │    │
│  │  Principles, commands, tuple protocol, gradient evaluation       │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                              ↓ guides                                    │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  COGNITION + EXECUTION                                           │    │
│  │  Claude Code                                                     │    │
│  │  "Think and act"                                                 │    │
│  │  Reasoning, tool execution, context management                   │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Layer-by-Layer Mapping

### 1. Self Layer (CLAUDE.md)

**Human Analogue**: Sense of self, identity, preferences, values

**Function**: Defines WHO the agent is for this project. Just as humans have persistent identity that shapes all decisions, CLAUDE.md provides:

- **Identity**: "I am working on a Meta Ads → Google Sheets automation"
- **Preferences**: "I value defensive programming over silent failures"
- **Constraints**: "I never commit secrets to git"
- **Formative Context**: "This is a Python project using Doppler for secrets"

**Why CLAUDE.md is the Self Layer**:
- Loaded automatically every turn (always present in consciousness)
- Small and persistent (like core identity)
- Shapes ALL cognitive processing (preferences influence every decision)
- Can evolve slowly through experience (via `/evolve`)

**Key Insight**: All human behavior is arguably self-oriented preference (knowingly or unknowingly). CLAUDE.md makes this explicit for the agent.

### 2. Memory Layer

Memory has multiple subsystems, each with different characteristics:

#### Episodic Memory (Blackboard MCP)

**Human Analogue**: "I remember when I tried to deploy on Friday and it failed..."

**Function**: Stores path-dependent experiences with temporal and causal context.

**Contents**:
- Architecture Decision Records (ADRs): "We chose X because of Y"
- Journals: "What happened during this session"
- Run logs: "What the agent did and learned"
- Specifications: "What we committed to building"
- Convergence state: "What's verified vs uncertain"

**Key Property**: Episodes have **narrative structure**. You can trace causality: "This decision led to that outcome."

#### Semantic Memory (Graphiti / Knowledge Graph)

**Human Analogue**: "Lambda functions have a 15-minute timeout limit"

**Function**: Stores context-free facts, entities, and relationships.

**Contents**:
- Entities: Projects, services, concepts
- Relations: "X uses Y", "A requires B"
- Properties: Attributes and configurations
- Schemas: Type definitions

**Key Property**: Facts are **compositional** and can be queried without narrative context.

### 3. Metacognition Layer (Agent Kernel MCP)

**Human Analogue**: Thinking about thinking, monitoring cognitive processes

**Function**: Provides HOW to think, monitors thinking quality, enables reflection.

**Contents**:
- **Principles**: Proven patterns of reasoning (#1-32 in CLAUDE.md)
- **Commands**: Cognitive operations (explore, validate, trace...)
- **Tuple Protocol**: Working memory structure for active reasoning
- **Gradient Evaluation**: "Am I still learning or should I stop?"

**Key Insight**: Without metacognition, cognition loops endlessly. Metacognition provides:
- Monitoring: "Am I making progress?"
- Strategy selection: "Should I explore or decide?"
- Reflection: "What worked? What didn't?"

### 4. Cognition + Execution Layer (Claude Code)

**Human Analogue**: Brain processing + body acting

**Function**: The unified "doing" layer that thinks and acts.

**Contents**:
- Reasoning: Understanding, planning, problem-solving
- Tool execution: Read, Write, Bash, Task tools
- Context management: Conversation history, system reminders

**Key Property**: Cognition and execution are integrated, not separate. You don't think "how to read a file" — you just read it.

---

## The Feedback Loops

The layers form feedback loops that enable learning and adaptation:

```
                    ┌─────────────────┐
                    │   CLAUDE.md     │
                    │   (Self)        │
                    └────────┬────────┘
                             │ "Who I am constrains what I do"
                             ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Blackboard    │◄───│   Claude Code   │◄───│  Agent Kernel   │
│   (Episodic)    │    │   (Cognition)   │    │  (Metacog)      │
└────────┬────────┘    └────────┬────────┘    └────────┬────────┘
         │                      │                      │
         │ "Experience         │ "Actions           │ "Reflection
         │  shapes self"       │  create memory"    │  guides action"
         │                      │                      │
         └──────────────────────┴──────────────────────┘
                             ▲
                             │ "Memory informs metacognition"
```

**Loop 1: Self → Cognition → Memory → Self**
- CLAUDE.md preferences guide what Claude Code does
- Actions create entries in Blackboard
- Accumulated experience can update CLAUDE.md (via `/evolve`)

**Loop 2: Metacognition → Cognition → Memory → Metacognition**
- Agent Kernel principles guide HOW to think
- Thinking creates artifacts and state
- Blackboard patterns inform future metacognition (pattern extraction)

---

## Dual Process Theory (System 1 / System 2)

The architecture also maps to Kahneman's dual process theory:

| System | Characteristics | Implementation |
|--------|-----------------|----------------|
| **System 1** (Fast, Automatic) | Quick responses, pattern matching, preferences | CLAUDE.md + Claude Code (Chat mode) |
| **System 2** (Slow, Deliberate) | Careful reasoning, protocols, verification | Agent Kernel + Blackboard (Kernel mode) |

This maps directly to Execution Modes (Principle #31):
- **Chat mode** = System 1: Quick, preference-guided
- **Kernel mode** = System 2: Deliberate, protocol-driven

---

## Extensibility

Additional consciousness aspects can be implemented via programming or prompting techniques:

| Aspect | Implementation Path | How |
|--------|---------------------|-----|
| **Attention/Salience** | Tuple extension | Add `focal_object` and `salience_scores` to Thinking Tuple |
| **Agency/Volition** | Blackboard logging | Track decision chains in `volition_trace` entries |
| **Affect/Valence** | Gradient derivation | Compute emotional valence from gradient components |
| **Self-Model** | Explicit tracking | Store capabilities/limitations in Blackboard `self_model.yaml` |
| **Temporal Unity** | Session narrative | Track episode sequence in Blackboard for continuity |
| **Metamemory** | Confidence fields | Add confidence scores to Graphiti entities |
| **Reflexive Awareness** | Prompting technique | Meta-prompts that ask "what do I know about X?" |

**Design Principle**: The architecture provides structure. Extensions add functionality as needed for specific use cases.

---

## Design Implications

Understanding the consciousness architecture helps with:

### 1. Component Placement

| Content Type | Belongs In | Why |
|--------------|------------|-----|
| Identity, preferences | CLAUDE.md | Needs to be always present |
| Decision history | Blackboard | Path-dependent, narrative |
| Facts, entities | Graphiti | Context-free, queryable |
| How-to-think | Agent Kernel | Reusable across projects |
| Current reasoning | Thinking Tuple | Active working memory |

### 2. Token Budget

| Layer | Loading | Token Cost |
|-------|---------|------------|
| Self (CLAUDE.md) | Every turn | ~50-200 tokens |
| Episodic (Blackboard) | On demand | Variable |
| Semantic (Graphiti) | On demand | Variable |
| Procedural (Agent Kernel) | On demand | Variable |
| Working (Tuple) | Active context | ~100-500 tokens |

### 3. Graceful Degradation

The system works with missing layers:
- No Blackboard? Still works (no episodic memory)
- No Graphiti? Still works (no semantic memory)
- No Agent Kernel? Still works (less reflective)
- No CLAUDE.md? Works but has no project identity

---

## See Also

- [Memory Systems Guide](memory-systems.md) - Complete memory type taxonomy
- [Thinking Tuple Protocol](thinking-tuple-protocol.md) - Working memory details
- [Execution Modes](../CLAUDE.md#31-execution-modes) - Chat vs Kernel mode
- [Agent Kernel Schema](.claude/kernel/schema.yaml) - Formal type definitions
