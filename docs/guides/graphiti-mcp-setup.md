# Graphiti MCP Setup Guide (Tier 2: Optional)

**Status**: Optional enhancement for persistent cross-session memory

**When to use**: When you need temporal knowledge graphs that persist across Claude Code sessions

---

## Overview

Graphiti MCP provides a temporal knowledge graph for AI agent memory, enabling:
- **Bi-temporal tracking**: When events occurred + when they were recorded
- **Entity extraction**: Automatic extraction of entities and relationships
- **Cross-session persistence**: Knowledge survives beyond single sessions
- **Relationship queries**: Find related facts through graph traversal

---

## Prerequisites

1. **Tier 1 file-based blackboard** already installed (`scripts/blackboard.py`)
2. **Neo4j database** running (local or cloud)
3. **OpenAI API key** (for entity extraction)

---

## Installation

### Step 1: Install Dependencies

Already installed:
```bash
pip install graphiti-core graphiti-memory
```

### Step 2: Start Neo4j

**Option A: Docker (Local Development)**

```bash
docker run -d \
  --name neo4j \
  -p 7474:7474 \
  -p 7687:7687 \
  -e NEO4J_AUTH=neo4j/your-password \
  neo4j:latest
```

Wait ~30 seconds for Neo4j to start, then verify:
```bash
docker logs neo4j | grep "Started"
```

**Option B: Neo4j Aura (Cloud)**

1. Go to https://neo4j.com/cloud/platform/aura-graph-database/
2. Create free instance
3. Note connection URI, username, password

### Step 3: Configure Environment

Create `.env.graphiti`:
```bash
# Neo4j connection
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your-password

# OpenAI for entity extraction
OPENAI_API_KEY=your-openai-key

# Group ID for organizing data
GRAPHITI_GROUP_ID=ss-automation
```

### Step 4: Test Connection

```bash
python scripts/test_graphiti.py
```

Expected output:
```
✅ Neo4j/FalkorDB connection successful
✅ Graphiti client initialized
✅ Episode added successfully
✅ All tests passed!
```

---

## Integration with Claude Code

### Option A: MCP Server (Recommended)

Add to Claude Code settings (`~/.claude/settings.json` or project `.claude/settings.json`):

```json
{
  "mcpServers": {
    "graphiti": {
      "command": "python",
      "args": ["-m", "graphiti_memory.server"],
      "env": {
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "your-password",
        "OPENAI_API_KEY": "your-openai-key",
        "GRAPHITI_GROUP_ID": "ss-automation"
      }
    }
  }
}
```

Restart Claude Code to load the MCP server.

### Option B: Direct Python Integration

```python
from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType
import os
from dotenv import load_dotenv

# Load config
load_dotenv(".env.graphiti")

# Initialize client
client = Graphiti(
    uri=os.getenv("NEO4J_URI"),
    user=os.getenv("NEO4J_USER"),
    password=os.getenv("NEO4J_PASSWORD")
)

# Add episode (stores knowledge)
client.add_episode(
    name="caching_research",
    episode_body="Redis achieves 45ms response time with 2GB memory.",
    source=EpisodeType.text,
    source_description="Agent exploration of caching strategies"
)

# Search knowledge
results = client.search("caching performance")
for result in results:
    print(f"{result.name}: {result.content}")
```

---

## Integration with Blackboard (Tier 1 + Tier 2)

Combine file-based blackboard (Tier 1) with Graphiti (Tier 2) for best of both:

```python
from scripts.blackboard import Blackboard
from graphiti_core import Graphiti
from graphiti_core.nodes import EpisodeType
import os
from dotenv import load_dotenv

load_dotenv(".env.graphiti")

# Tier 1: File-based blackboard for session coordination
bb = Blackboard("my-session")
bb.set_goal({"invariant": "Find best caching solution"})

# Tier 2: Graphiti for persistent knowledge
graphiti = Graphiti(
    uri=os.getenv("NEO4J_URI"),
    user=os.getenv("NEO4J_USER"),
    password=os.getenv("NEO4J_PASSWORD")
)

# Agent contributes to both layers
def contribute_fact(fact, source, evidence):
    # Layer 1: Session blackboard (fast, ephemeral)
    bb.contribute(fact=fact, source=source, evidence=evidence)

    # Layer 2: Graphiti knowledge graph (slow, persistent)
    graphiti.add_episode(
        name=f"{source}_contribution",
        episode_body=f"{fact}. Evidence: {evidence}",
        source=EpisodeType.text,
        source_description=source
    )

# Use it
contribute_fact(
    fact="Redis achieves 45ms response time",
    source="agent_a",
    evidence="benchmark_results.json"
)
```

---

## MCP Tools Available

Once MCP server is running, Claude has access to:

| Tool | Purpose | Example |
|------|---------|---------|
| `add_episode` | Store knowledge | Add research findings |
| `search` | Semantic search | Find related facts |
| `get_entity` | Get entity graph | See all Redis facts |
| `delete_episode` | Remove knowledge | Clean up test data |

---

## Use Cases

### 1. Cross-Session Memory

**Problem**: File-based blackboard is ephemeral (one session only)

**Solution**: Graphiti persists knowledge across sessions

```python
# Session 1: Agent A explores Redis
graphiti.add_episode(
    name="redis_exploration",
    episode_body="Redis achieves 45ms with 2GB memory. Cost: $30/month.",
    source=EpisodeType.text
)

# Session 2 (days later): Agent B searches historical knowledge
results = graphiti.search("redis performance")
# Finds Agent A's findings from previous session
```

### 2. Relationship Discovery

**Problem**: File-based blackboard stores flat facts

**Solution**: Graphiti creates knowledge graph with relationships

```python
# Add multiple episodes
graphiti.add_episode(name="ep1", episode_body="Redis is a cache")
graphiti.add_episode(name="ep2", episode_body="ElastiCache uses Redis")
graphiti.add_episode(name="ep3", episode_body="ElastiCache costs $30/month")

# Graph automatically links: ElastiCache → uses → Redis → is → cache
# Query finds transitive relationships
```

### 3. Temporal Tracking

**Problem**: Hard to track "what we knew when"

**Solution**: Bi-temporal model tracks event time vs record time

```python
# Record fact with event timestamp
graphiti.add_episode(
    name="benchmark",
    episode_body="Redis benchmark showed 45ms latency",
    source=EpisodeType.text,
    # valid_at: when benchmark was run
    # created_at: when we recorded this fact
)

# Later query: "What did we know about Redis performance on Jan 20?"
```

---

## Troubleshooting

### Error: "Couldn't connect to localhost:7687"

**Cause**: Neo4j not running

**Fix**:
```bash
docker ps --filter "name=neo4j"
# If not running:
docker start neo4j
# Or create new:
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/password neo4j:latest
```

### Error: "Failed to read four byte Bolt handshake"

**Cause**: Wrong port or protocol

**Fix**: Verify Neo4j is using Bolt protocol on port 7687:
```bash
docker logs neo4j | grep "Bolt enabled"
```

### Error: "OpenAI API key not found"

**Cause**: Graphiti needs OpenAI for entity extraction

**Fix**: Add `OPENAI_API_KEY` to `.env.graphiti`

---

## Performance Considerations

| Operation | Latency | When to Use |
|-----------|---------|-------------|
| **Blackboard (Tier 1)** | <1ms | Real-time agent coordination |
| **Graphiti (Tier 2)** | 100-500ms | Persistent knowledge storage |

**Best Practice**: Use both layers
- **Tier 1 blackboard**: Fast session coordination
- **Tier 2 Graphiti**: Long-term knowledge persistence

---

## Next Steps

1. ✅ File-based blackboard working (`scripts/blackboard.py`)
2. ⏭️ Optional: Set up Neo4j + Graphiti for cross-session memory
3. ⏭️ Integrate both layers for optimal performance

---

## References

- [Graphiti GitHub](https://github.com/getzep/graphiti)
- [Graphiti MCP Server](https://github.com/getzep/graphiti-mcp)
- [Neo4j Aura (Cloud)](https://neo4j.com/cloud/platform/aura-graph-database/)
- [Research Report](.claude/consolidate/shared-memory-layer-research.md)
