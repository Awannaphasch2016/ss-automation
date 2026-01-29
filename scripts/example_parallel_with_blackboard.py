#!/usr/bin/env python3
"""
Example: Parallel Agent Coordination with Blackboard

Shows how the blackboard integrates with /run's RuntimeState.
The blackboard only handles coordination (facts + claims).
Everything else delegates to existing infrastructure:

  Goal/Invariant  → .claude/state/runs/{run_id}.json (RuntimeState)
  Completion      → .claude/state/convergence/{slug}.yaml
  Conclusions     → .claude/consolidate/{date}-{slug}.md

Workflow:
    1. /run creates RuntimeState with goal/invariant
    2. /run passes run_id to parallel agents
    3. Each agent:
       - Claims work via blackboard (mutual exclusion)
       - Contributes facts via blackboard (shared knowledge)
    4. /run supervisor reads facts from blackboard for gradient evaluation
    5. Conclusions promoted to .claude/consolidate/
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

from blackboard import Blackboard


def supervisor_workflow():
    """
    Supervisor creates blackboard tied to a /run session,
    launches agents, then reads their contributions.
    """
    print("=" * 60)
    print("SUPERVISOR: /run with Blackboard Coordination")
    print("=" * 60)

    # In real /run, this comes from RuntimeState.id
    run_id = "run-demo-caching-strategies"
    bb = Blackboard(run_id)
    print(f"\nBlackboard created for run: {run_id}")

    # Goal lives in RuntimeState, NOT in blackboard
    print("Goal (from RuntimeState): Find optimal caching strategy")
    print("  Invariant: response < 100ms, cost < $50/mo")

    # Launch parallel agents (conceptual — via Task tool)
    print("\nLaunching 3 parallel agents...")

    # Agent A
    bb.try_claim("agent_a", "evaluate Redis")
    bb.contribute("Redis achieves 45ms p50", source="agent_a",
                  evidence="benchmark 1000 req/s", confidence=0.95)
    bb.contribute("Redis costs $30/mo on ElastiCache", source="agent_a",
                  evidence="AWS pricing", confidence=0.99)

    # Agent B
    bb.try_claim("agent_b", "evaluate in-memory")
    bb.contribute("LRU cache achieves 12ms p50", source="agent_b",
                  evidence="local benchmark", confidence=0.98)
    bb.contribute("In-memory limited to single server", source="agent_b",
                  evidence="no cross-server sharing", confidence=1.0)

    # Agent C
    bb.try_claim("agent_c", "evaluate CDN")
    bb.contribute("CDN achieves <10ms for static", source="agent_c",
                  evidence="CloudFlare benchmarks", confidence=0.9)

    # Supervisor reads facts for gradient evaluation
    facts = bb.read_facts()
    print(f"\nCollected {len(facts)} facts from agents:")
    for f in facts:
        print(f"  [{f['source']}] {f['fact']}")

    # Conclusions go to .claude/consolidate/, NOT blackboard
    print("\nConclusions would be written to:")
    print("  .claude/consolidate/2026-01-27-caching-strategies.md")

    print(f"\nSummary: {bb.summary()}")


def agent_workflow(agent_id: str):
    """
    Individual agent uses blackboard for coordination only.
    """
    print(f"\nAGENT {agent_id.upper()}: Workflow")
    print("=" * 40)

    run_id = "run-demo-caching-strategies"
    bb = Blackboard(run_id)

    # 1. Check existing facts (avoid redundant work)
    facts = bb.read_facts()
    print(f"1. Read {len(facts)} existing facts from blackboard")

    # 2. Claim work (atomic — returns False if already taken)
    work = f"evaluate {agent_id} solution"
    if bb.try_claim(agent_id, work):
        print(f"2. Claimed: {work}")
    else:
        print(f"2. Already claimed, skipping")
        return

    # 3. Do work and contribute
    print(f"3. Researching {agent_id} solution...")
    bb.contribute(
        fact=f"{agent_id} meets performance target",
        source=agent_id,
        evidence=f"{agent_id}_benchmark.json",
        confidence=0.95,
    )
    print(f"4. Contributed finding to blackboard")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Blackboard coordination example")
    parser.add_argument("--mode", choices=["supervisor", "agent"], default="supervisor")
    parser.add_argument("--agent-id", help="Agent ID (for agent mode)")
    args = parser.parse_args()

    if args.mode == "supervisor":
        supervisor_workflow()
    else:
        if not args.agent_id:
            print("Error: --agent-id required for agent mode")
            sys.exit(1)
        agent_workflow(args.agent_id)
