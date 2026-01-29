#!/usr/bin/env python3
"""
Test Graphiti MCP connection to FalkorDB
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_file = Path(__file__).parent.parent / ".env.graphiti"
load_dotenv(env_file)

print(f"Testing Graphiti connection...")
print(f"NEO4J_URI: {os.getenv('NEO4J_URI')}")
print(f"NEO4J_USER: {os.getenv('NEO4J_USER', '(empty)')}")
print(f"GRAPHITI_GROUP_ID: {os.getenv('GRAPHITI_GROUP_ID')}")

try:
    from graphiti_core import Graphiti
    from graphiti_core.nodes import EpisodeType
    from neo4j import GraphDatabase

    # Test Neo4j connection first
    print("\n1. Testing Neo4j/FalkorDB connection...")
    uri = os.getenv("NEO4J_URI")
    user = os.getenv("NEO4J_USER", "")
    password = os.getenv("NEO4J_PASSWORD", "")

    driver = GraphDatabase.driver(uri, auth=(user, password) if user else None)
    with driver.session() as session:
        result = session.run("RETURN 1 as num")
        record = result.single()
        print(f"✅ Neo4j/FalkorDB connection successful: {record['num']}")
    driver.close()

    # Test Graphiti client
    print("\n2. Testing Graphiti client initialization...")
    client = Graphiti(uri, user, password)
    print("✅ Graphiti client initialized")

    # Test adding an episode
    print("\n3. Testing episode creation...")
    episode_body = "Testing Graphiti MCP integration with FalkorDB for shared memory layer."

    # Note: This requires OPENAI_API_KEY for entity extraction
    if os.getenv("OPENAI_API_KEY"):
        client.add_episode(
            name="graphiti_test",
            episode_body=episode_body,
            source=EpisodeType.text,
            source_description="Test episode from ss-automation"
        )
        print("✅ Episode added successfully")
    else:
        print("⚠️  Skipping episode test (no OPENAI_API_KEY)")

    print("\n✅ All tests passed!")
    print("\nNext steps:")
    print("1. Add Graphiti MCP to Claude Code settings")
    print("2. Create blackboard integration")

except ImportError as e:
    print(f"\n❌ Import error: {e}")
    print("Run: pip install graphiti-core graphiti-memory")
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
