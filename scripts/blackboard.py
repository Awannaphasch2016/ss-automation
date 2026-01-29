#!/usr/bin/env python3
"""
Blackboard Pattern — Coordination Layer for /run Sessions

A thin coordination shim over existing Agent Kernel state infrastructure.
Provides ONLY the primitives that don't exist elsewhere:
  1. Concurrent fact sharing (FileLock-protected read/write)
  2. Work claiming (mutual exclusion for parallel agents)

Does NOT duplicate:
  - Goals/invariants  → .claude/specs/{slug}/invariants.md
  - Completion status  → .claude/state/convergence/{slug}.yaml
  - Run state          → .claude/state/runs/{run_id}.json
  - Conclusions        → .claude/consolidate/{date}-{slug}.md

Architecture:
    .claude/state/blackboard/{run_id}/
    ├─ facts.yaml       # Shared facts (agents read/write concurrently)
    ├─ claims.yaml      # Work claims (mutual exclusion)
    └─ .lock            # FileLock for atomic writes

Integration with /run:
    /run creates RuntimeState → passes run_id to parallel agents →
    agents use Blackboard(run_id) for coordination →
    /run reads facts for gradient evaluation →
    conclusions promoted to .claude/consolidate/

Usage:
    from scripts.blackboard import Blackboard

    bb = Blackboard("run-1769487329532-dt99mc")

    # Agent claims work before starting
    if bb.try_claim("agent_a", "evaluate Redis"):
        # Do work...
        bb.contribute("Redis achieves 45ms", source="agent_a", evidence="benchmark.json")

    # Supervisor reads all facts for synthesis
    facts = bb.read_facts()
"""

import yaml
from pathlib import Path
from datetime import datetime, timezone
from filelock import FileLock
from typing import Optional


BLACKBOARD_DIR = Path(".claude/state/blackboard")


class Blackboard:
    """
    Coordination layer for parallel agents within a /run session.

    Only provides concurrent fact sharing and work claiming.
    All other state management delegates to existing infrastructure:
      - Goal/invariant: read from specs or RuntimeState
      - Completion: written to convergence state
      - Conclusions: promoted to consolidation docs
    """

    def __init__(self, run_id: str):
        self.run_id = run_id
        self.session_dir = BLACKBOARD_DIR / run_id
        self.session_dir.mkdir(parents=True, exist_ok=True)

        self._facts_file = self.session_dir / "facts.yaml"
        self._claims_file = self.session_dir / "claims.yaml"
        self._lock = FileLock(self.session_dir / ".lock")

    # ── Fact Sharing ──────────────────────────────────────────

    def contribute(
        self,
        fact: str,
        source: str,
        evidence: Optional[str] = None,
        confidence: float = 1.0,
    ):
        """Add a fact to shared space. Thread-safe via FileLock."""
        with self._lock:
            facts = self._read_yaml(self._facts_file, default=[])
            facts.append({
                "fact": fact,
                "source": source,
                "evidence": evidence,
                "confidence": confidence,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })
            self._write_yaml(self._facts_file, facts)

    def read_facts(self) -> list[dict]:
        """Read all shared facts. No lock needed for reads."""
        return self._read_yaml(self._facts_file, default=[])

    def read_facts_since(self, since_iso: str) -> list[dict]:
        """Read facts contributed after a given timestamp."""
        return [f for f in self.read_facts() if f["timestamp"] > since_iso]

    # ── Work Claiming ─────────────────────────────────────────

    def try_claim(self, agent_id: str, work_item: str) -> bool:
        """
        Atomically claim work. Returns True if claimed, False if already taken.

        This is the core coordination primitive — prevents two agents
        from doing the same work.
        """
        with self._lock:
            claims = self._read_yaml(self._claims_file, default=[])
            if any(c["work_item"] == work_item for c in claims):
                return False
            claims.append({
                "agent_id": agent_id,
                "work_item": work_item,
                "claimed_at": datetime.now(timezone.utc).isoformat(),
            })
            self._write_yaml(self._claims_file, claims)
            return True

    def is_claimed(self, work_item: str) -> bool:
        """Check if work is already claimed."""
        claims = self._read_yaml(self._claims_file, default=[])
        return any(c["work_item"] == work_item for c in claims)

    def list_claims(self) -> list[dict]:
        """List all work claims."""
        return self._read_yaml(self._claims_file, default=[])

    # ── Session Info ──────────────────────────────────────────

    def summary(self) -> dict:
        """Minimal session summary."""
        facts = self.read_facts()
        claims = self.list_claims()
        agents = set()
        for f in facts:
            agents.add(f["source"])
        for c in claims:
            agents.add(c["agent_id"])
        return {
            "run_id": self.run_id,
            "facts_count": len(facts),
            "claims_count": len(claims),
            "agents": sorted(agents),
        }

    @staticmethod
    def list_sessions() -> list[str]:
        """List all blackboard sessions."""
        if not BLACKBOARD_DIR.exists():
            return []
        return [d.name for d in BLACKBOARD_DIR.iterdir() if d.is_dir()]

    # ── Internal ──────────────────────────────────────────────

    @staticmethod
    def _read_yaml(path: Path, default=None):
        if path.exists():
            content = yaml.safe_load(path.read_text())
            return content if content is not None else (default if default is not None else {})
        return default if default is not None else {}

    @staticmethod
    def _write_yaml(path: Path, data):
        path.write_text(yaml.dump(data, sort_keys=False, allow_unicode=True))


if __name__ == "__main__":
    print("Blackboard — Coordination Layer for /run Sessions")
    print("=" * 55)

    bb = Blackboard("demo-session")

    # Agent A claims and contributes
    claimed = bb.try_claim("agent_a", "evaluate Redis")
    print(f"agent_a claimed 'evaluate Redis': {claimed}")

    # Agent B tries same work — blocked
    claimed = bb.try_claim("agent_b", "evaluate Redis")
    print(f"agent_b claimed 'evaluate Redis': {claimed}")  # False

    # Agent B claims different work
    claimed = bb.try_claim("agent_b", "evaluate in-memory")
    print(f"agent_b claimed 'evaluate in-memory': {claimed}")

    # Both contribute facts
    bb.contribute("Redis achieves 45ms", source="agent_a", evidence="benchmark.json", confidence=0.95)
    bb.contribute("LRU cache achieves 12ms", source="agent_b", evidence="local_bench.json", confidence=0.98)

    # Read shared facts
    facts = bb.read_facts()
    print(f"\nShared facts ({len(facts)}):")
    for f in facts:
        print(f"  [{f['source']}] {f['fact']} (confidence: {f['confidence']})")

    print(f"\nSummary: {bb.summary()}")
