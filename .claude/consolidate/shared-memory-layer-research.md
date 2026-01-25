# Shared Memory Layer for Multi-Agent Systems: Deep Research Report

**Date**: 2026-01-22
**Task**: Research implementation of shared memory layer following Blackboard Pattern for parallel multi-agent computation

---

## Executive Summary

The goal is to enable parallel Claude agents to share knowledge through a **Blackboard Pattern** - a shared memory space where agents read/write opportunistically without central coordination. This research evaluates existing solutions (Graphiti MCP, Mem0, CA-MCP, LbMAS) and proposes an implementation path that integrates with the existing Agent Kernel architecture.

**Key Recommendation**: Implement a **tiered shared memory architecture** using file-based local memory (Tier 1) with optional Graphiti MCP integration (Tier 2) for cross-session persistence and temporal knowledge graphs.

---

## Solution Landscape

### Tier 1: Production-Ready MCP Solutions

#### 1. Graphiti MCP (Recommended for Knowledge Graphs)

**What it is**: Temporal knowledge graph framework with MCP server for AI agent memory.

**Key Features**:
- **Bi-temporal model**: Tracks both "when event occurred" and "when recorded"
- **Entity extraction**: Automatic extraction of entities and relationships from text
- **Episode management**: Groups related facts into episodes
- **Neo4j/FalkorDB backend**: Graph database for relationship queries
- **MCP integration**: `add_episode`, `search`, `get_entity` tools

**Architecture**:
```
┌──────────────────────────────────────────────────────────────────┐
│                        GRAPHITI MCP                               │
├──────────────────────────────────────────────────────────────────┤
│  MCP Server (Python)                                             │
│  ├─ add_episode(content, timestamp)     → Extract & store facts  │
│  ├─ search(query, limit)                → Semantic search        │
│  ├─ get_entity(name)                    → Retrieve entity graph  │
│  └─ delete_episode(id)                  → Temporal deletion      │
├──────────────────────────────────────────────────────────────────┤
│  Graphiti Core                                                   │
│  ├─ Entity extraction (LLM-based)                                │
│  ├─ Relationship inference                                       │
│  ├─ Temporal modeling (valid_at, recorded_at)                    │
│  └─ Contradiction resolution                                     │
├──────────────────────────────────────────────────────────────────┤
│  Storage Backend                                                 │
│  ├─ Neo4j (production)                                           │
│  └─ FalkorDB (embedded, for local dev)                          │
└──────────────────────────────────────────────────────────────────┘
```

**Pros**:
- Temporal awareness (crucial for agents working across time)
- Relationship-aware queries (not just keyword search)
- MCP-native (works with Claude Code out of box)
- Open source (Zep AI maintains it)

**Cons**:
- Requires graph database (Neo4j/FalkorDB)
- LLM calls for entity extraction (adds latency/cost)
- No native multi-agent coordination protocol

**Installation**:
```bash
# Via uv
uv pip install graphiti-core[mcp]

# Configure MCP settings
# .claude/settings.json
{
  "mcpServers": {
    "graphiti": {
      "command": "uvx",
      "args": ["graphiti-mcp"],
      "env": {
        "GRAPHITI_API_URL": "http://localhost:8000"
      }
    }
  }
}
```

**Links**: [GitHub - getzep/graphiti](https://github.com/getzep/graphiti), [Graphiti MCP Docs](https://github.com/getzep/graphiti-mcp)

---

#### 2. Mem0 / OpenMemory MCP (Best for Simple Persistence)

**What it is**: Local-first persistent memory layer with MCP server.

**Key Features**:
- **Local SQLite storage**: No external database required
- **Cross-client access**: All MCP clients share same memory
- **Simple API**: `add_memory`, `get_memories`, `search`
- **User/agent namespacing**: Isolate memories by user or agent

**Architecture**:
```
┌──────────────────────────────────────────────────────────────────┐
│                     MEM0 MCP SERVER                              │
├──────────────────────────────────────────────────────────────────┤
│  Tools                                                           │
│  ├─ add_memory(content, user_id)      → Store memory             │
│  ├─ get_memories(user_id, limit)      → List memories            │
│  ├─ search_memory(query, user_id)     → Semantic search          │
│  └─ delete_memory(id)                 → Remove memory            │
├──────────────────────────────────────────────────────────────────┤
│  Storage                                                         │
│  └─ SQLite (~/.mem0/memory.db)                                   │
└──────────────────────────────────────────────────────────────────┘
```

**Pros**:
- Zero dependencies (SQLite bundled)
- Fast local access
- Simple mental model (key-value with search)
- Works offline

**Cons**:
- No temporal modeling
- No relationship graphs
- Single-node (no distributed access)

**Installation**:
```bash
npx @mem0/mcp-server
```

**Links**: [GitHub - mem0ai/mem0](https://github.com/mem0ai/mem0), [OpenMemory MCP](https://github.com/mem0ai/mem0/tree/main/mcp)

---

### Tier 2: Multi-Agent Coordination Frameworks

#### 3. LbMAS (Blackboard-Based LLM Multi-Agent System)

**What it is**: First academic implementation of Blackboard Pattern for LLM agents.

**Key Innovation**: Public/Private memory spaces with opportunistic participation.

**Architecture**:
```
┌──────────────────────────────────────────────────────────────────┐
│                        BLACKBOARD                                 │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  PUBLIC SPACE                                               │  │
│  │  ├─ shared_facts[]          # All agents can read/write    │  │
│  │  ├─ current_goal            # What we're solving           │  │
│  │  ├─ partial_solutions[]     # Work in progress             │  │
│  │  └─ conclusions[]           # Verified results             │  │
│  └────────────────────────────────────────────────────────────┘  │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  │
│  │ AGENT A PRIVATE │  │ AGENT B PRIVATE │  │ AGENT C PRIVATE │  │
│  │ - working_memory│  │ - working_memory│  │ - working_memory│  │
│  │ - hypotheses    │  │ - hypotheses    │  │ - hypotheses    │  │
│  │ - domain_context│  │ - domain_context│  │ - domain_context│  │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                              │
    ┌─────────────────────────┼─────────────────────────┐
    │                         │                         │
    ▼                         ▼                         ▼
┌─────────┐             ┌─────────┐             ┌─────────┐
│ Agent A │             │ Agent B │             │ Agent C │
│ (Expert)│             │ (Expert)│             │ (Expert)│
│         │             │         │             │         │
│ Trigger:│             │ Trigger:│             │ Trigger:│
│ "my     │             │ "my     │             │ "my     │
│  domain"│             │  domain"│             │  domain"│
└─────────┘             └─────────┘             └─────────┘

OPPORTUNISTIC PARTICIPATION:
- Agents monitor public space
- Agent fires when it can contribute
- No central coordinator
- Convergence via shared state
```

**Key Concepts**:
- **Public Space**: Facts visible to all agents
- **Private Space**: Agent's working memory (not shared)
- **Trigger Conditions**: When agent should participate
- **Contribution Protocol**: How to write to blackboard

**Pros**:
- No coordinator bottleneck
- Scales to many agents
- Natural for heterogeneous experts
- Proven pattern from AI history

**Cons**:
- Conflict resolution is tricky
- No temporal ordering
- Research prototype (not production-ready)

**Paper**: "LbMAS: Blackboard Pattern for LLM Multi-Agent Systems" (2024)

---

#### 4. CA-MCP (Context-Aware MCP with Shared Context Store)

**What it is**: Extension of MCP protocol with shared context store (SCS) for multi-agent coordination.

**Key Innovation**: Agents share context through centralized store with subscription model.

**Architecture**:
```
┌──────────────────────────────────────────────────────────────────┐
│                    SHARED CONTEXT STORE (SCS)                     │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  context_store = {                                          │  │
│  │    "task_status": {...},         # Current task state       │  │
│  │    "discovered_facts": [...],    # Accumulated knowledge    │  │
│  │    "agent_outputs": {...},       # Results from each agent  │  │
│  │    "coordination": {...}         # Who's working on what    │  │
│  │  }                                                          │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
         │                    │                    │
         │ subscribe/publish  │ subscribe/publish  │ subscribe/publish
         │                    │                    │
         ▼                    ▼                    ▼
    ┌─────────┐          ┌─────────┐          ┌─────────┐
    │ Agent 1 │          │ Agent 2 │          │ Agent 3 │
    │ MCP     │          │ MCP     │          │ MCP     │
    │ Client  │          │ Client  │          │ Client  │
    └─────────┘          └─────────┘          └─────────┘
```

**Pros**:
- MCP-native (extends existing protocol)
- Pub/sub model (efficient updates)
- Coordination built-in (who's working on what)

**Cons**:
- Experimental (not released)
- Centralized store (single point of failure)

---

## Comparison Matrix

| Solution | Persistence | Relationships | Multi-Agent | Setup | Production-Ready |
|----------|-------------|---------------|-------------|-------|------------------|
| **Graphiti MCP** | ✅ Graph DB | ✅ Knowledge Graph | ⚠️ No protocol | Medium | ✅ |
| **Mem0 MCP** | ✅ SQLite | ❌ Key-Value | ⚠️ Shared store | Low | ✅ |
| **LbMAS** | ⚠️ In-memory | ❌ Lists | ✅ Blackboard | High | ❌ |
| **CA-MCP** | ✅ Pluggable | ❌ Key-Value | ✅ Pub/Sub | High | ❌ |
| **File-Based** | ✅ Files | ❌ None | ✅ Any | Zero | ✅ |

---

## Integration with Agent Kernel

### Current Architecture (Without Shared Memory)

The Agent Kernel uses the Parallel Explore Pattern where agents:
1. Run independently (no shared state)
2. Write to separate output files
3. Supervisor synthesizes results after completion

```
Supervisor → [Agent A, Agent B, Agent C] → Synthesis
                 ↓          ↓          ↓
              file_a     file_b     file_c
```

**Limitation**: Agents cannot see each other's discoveries during execution.

### Proposed Architecture (With Blackboard)

Add a shared memory layer that agents read/write during execution:

```
┌──────────────────────────────────────────────────────────────────┐
│                      BLACKBOARD LAYER                             │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │  .claude/state/blackboard/{session_id}/                     │  │
│  │  ├─ public.yaml          # Shared facts (all agents)        │  │
│  │  ├─ goal.yaml            # Current invariant/goal           │  │
│  │  ├─ discoveries/         # Agent contributions              │  │
│  │  │   ├─ agent_a.yaml                                        │  │
│  │  │   ├─ agent_b.yaml                                        │  │
│  │  │   └─ agent_c.yaml                                        │  │
│  │  └─ conclusions.yaml     # Verified results                 │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
                              │
         ┌────────────────────┼────────────────────┐
         │ read/write         │ read/write         │ read/write
         ▼                    ▼                    ▼
    ┌─────────┐          ┌─────────┐          ┌─────────┐
    │ Agent A │          │ Agent B │          │ Agent C │
    │ (Task)  │          │ (Task)  │          │ (Task)  │
    │         │          │         │          │         │
    │ trigger:│          │ trigger:│          │ trigger:│
    │ domain A│          │ domain B│          │ domain C│
    └─────────┘          └─────────┘          └─────────┘
```

### Blackboard Protocol (for Agent Kernel)

```yaml
# .claude/protocols/blackboard.yaml

blackboard_protocol:
  description: "Shared memory coordination for parallel agents"

  spaces:
    public:
      path: ".claude/state/blackboard/{session}/public.yaml"
      access: read_write_all
      schema:
        facts: Fact[]           # Shared discoveries
        goal: Invariant         # What we're solving
        status: TaskStatus      # Overall progress

    agent_private:
      path: ".claude/state/blackboard/{session}/agents/{agent_id}.yaml"
      access: read_write_owner
      schema:
        hypotheses: Hypothesis[]
        working_memory: any[]
        contributions: Contribution[]

  operations:
    read_public:
      description: "Read shared facts"
      when: "before making decisions"

    contribute:
      description: "Add fact to public space"
      requires: confidence >= 0.8
      fields: [fact, source, evidence]

    claim_work:
      description: "Announce what I'm working on"
      prevents: duplicate_effort

    check_conclusions:
      description: "See if goal is satisfied"
      when: "before continuing work"

  integration:
    thinking_tuple:
      public.facts → Constraints (expand)
      public.goal → Invariant (define)
      agent.contributions → Check (verify)

    convergence:
      termination: "public.status == 'complete'"
      check_interval: "after each agent action"
```

### Integration Points

| Agent Kernel Component | Blackboard Integration |
|------------------------|------------------------|
| **Task tool** | Agent reads blackboard at start, writes discoveries at end |
| **Explore agent** | Contributes discovered facts to public space |
| **Parallel Explore** | All agents share same session blackboard |
| **Supervisor** | Monitors blackboard for convergence |
| **ThinkingTuple** | Blackboard facts flow into Constraints slot |
| **Gradient check** | Blackboard convergence adds to gradient |

---

## Implementation Recommendations

### Tier 1: File-Based Blackboard (Immediate)

**Effort**: Low (1-2 days)
**Dependencies**: None

Implement simple file-based shared memory:

```python
# scripts/blackboard.py

import yaml
from pathlib import Path
from datetime import datetime
from filelock import FileLock

BLACKBOARD_DIR = Path(".claude/state/blackboard")

class Blackboard:
    def __init__(self, session_id: str):
        self.session_dir = BLACKBOARD_DIR / session_id
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.public_file = self.session_dir / "public.yaml"
        self.lock = FileLock(self.session_dir / ".lock")

    def read_public(self) -> dict:
        """Read public space (other agents' contributions)."""
        if self.public_file.exists():
            return yaml.safe_load(self.public_file.read_text()) or {}
        return {"facts": [], "goal": None, "status": "running"}

    def contribute(self, fact: str, source: str, evidence: str = None):
        """Add fact to public space (thread-safe)."""
        with self.lock:
            data = self.read_public()
            data["facts"].append({
                "fact": fact,
                "source": source,
                "evidence": evidence,
                "timestamp": datetime.utcnow().isoformat()
            })
            self.public_file.write_text(yaml.dump(data))

    def set_goal(self, invariant: dict):
        """Set the goal/invariant for this session."""
        with self.lock:
            data = self.read_public()
            data["goal"] = invariant
            self.public_file.write_text(yaml.dump(data))

    def mark_complete(self, conclusions: list):
        """Mark session as complete with conclusions."""
        with self.lock:
            data = self.read_public()
            data["status"] = "complete"
            data["conclusions"] = conclusions
            self.public_file.write_text(yaml.dump(data))

    def is_complete(self) -> bool:
        """Check if goal is satisfied."""
        return self.read_public().get("status") == "complete"
```

**Integration with Task agents**:

```python
# In agent prompt template

"""
BLACKBOARD PROTOCOL:

Before starting work:
1. Read .claude/state/blackboard/{session}/public.yaml
2. Check what other agents have discovered
3. Avoid duplicating their work

During work:
4. When you discover a significant fact, add to blackboard
5. Check blackboard periodically for convergence

After completing:
6. Write your contributions to blackboard
7. Check if goal is satisfied
"""
```

### Tier 2: Graphiti MCP Integration (Medium-term)

**Effort**: Medium (1 week)
**Dependencies**: Neo4j or FalkorDB

For knowledge that needs to persist across sessions:

```yaml
# .claude/settings.json
{
  "mcpServers": {
    "graphiti": {
      "command": "uvx",
      "args": ["graphiti-mcp"],
      "env": {
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "..."
      }
    }
  }
}
```

**Usage in agents**:

```python
# When agent discovers fact worth persisting

graphiti.add_episode(
    content=f"Discovered: {fact}",
    source="agent_a",
    timestamp=datetime.now()
)

# When agent needs historical context

related = graphiti.search(
    query="previous attempts to solve X",
    limit=10
)
```

### Tier 3: Full Blackboard with Coordination (Long-term)

**Effort**: High (2-3 weeks)
**Dependencies**: Custom MCP server

Build full LbMAS-style coordination:

```python
# mcp_servers/blackboard_server.py

from mcp.server import Server
from mcp.tool import tool

server = Server()

@tool("contribute_fact")
async def contribute_fact(fact: str, confidence: float, evidence: str):
    """Add verified fact to blackboard public space."""
    # Validation, conflict detection, merge
    pass

@tool("read_public")
async def read_public(since: datetime = None):
    """Read public facts, optionally since timestamp."""
    pass

@tool("claim_subtask")
async def claim_subtask(subtask_id: str, agent_id: str):
    """Claim subtask to prevent duplicate work."""
    pass

@tool("check_convergence")
async def check_convergence():
    """Check if goal invariant is satisfied."""
    pass
```

---

## Recommended Implementation Path

### Phase 1: File-Based Blackboard (Week 1)

1. Create `scripts/blackboard.py` with basic read/write
2. Add blackboard instructions to Task agent prompts
3. Update Parallel Explore pattern to use shared session
4. Test with existing orchestration scripts

### Phase 2: Graphiti MCP for Persistence (Week 2-3)

1. Set up FalkorDB (embedded graph DB)
2. Configure Graphiti MCP server
3. Create protocol for agent→Graphiti contributions
4. Persist cross-session knowledge

### Phase 3: Full Coordination Protocol (Week 4+)

1. Build custom MCP server for blackboard
2. Implement trigger conditions for agents
3. Add convergence detection to /run
4. Create /blackboard command for inspection

---

## Architecture Decision Record

**Decision**: Implement tiered shared memory architecture

**Context**: Agent Kernel needs shared memory for parallel agents to coordinate without central coordinator

**Options Considered**:
1. Graphiti MCP only → Rich but heavy
2. Mem0 MCP only → Simple but limited
3. Custom LbMAS → Powerful but complex
4. Tiered approach → Best of all worlds

**Decision**: Tiered approach with file-based as foundation, Graphiti for persistence

**Rationale**:
- File-based works immediately with zero dependencies
- Graphiti adds temporal knowledge when needed
- Tiered allows incremental adoption
- Matches Agent Kernel's principle of minimal complexity

**Consequences**:
- Need to maintain two systems
- Migration path from files to Graphiti required
- Agents need blackboard protocol training

---

## Next Steps

1. **Create blackboard.py** with basic implementation
2. **Update Parallel Explore pattern** to use blackboard
3. **Test with multi_machine_orchestrator.py** integration
4. **Evaluate Graphiti MCP** for persistence needs
5. **Document blackboard protocol** in CLAUDE.md

---

## Sources

- [Graphiti MCP - GitHub](https://github.com/getzep/graphiti-mcp)
- [Graphiti Core Documentation](https://github.com/getzep/graphiti)
- [Mem0 MCP Server](https://github.com/mem0ai/mem0/tree/main/mcp)
- [LbMAS Paper - Blackboard for LLM Agents](https://arxiv.org/abs/2411.00223)
- [CA-MCP: Context-Aware MCP](https://github.com/modelcontextprotocol/specification/discussions)
- [Classic Blackboard Pattern - AI Handbook](https://www.sciencedirect.com/topics/computer-science/blackboard-architecture)
- [Zep AI - Long-term Memory for AI Agents](https://www.getzep.com/)
