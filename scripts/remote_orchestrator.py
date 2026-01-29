#!/usr/bin/env python3
"""
Remote Agent Orchestrator

Patterns for launching long-running Claude sessions:
1. Local SDK execution
2. Cloud handoff via & (--remote)
3. Hybrid orchestration

Usage:
    python remote_orchestrator.py local "fix the auth bug"
    python remote_orchestrator.py cloud "refactor entire API"
    python remote_orchestrator.py parallel tasks.yaml
"""

import asyncio
import subprocess
import argparse
import yaml
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

# Optional: Agent SDK (install with: pip install claude-agent-sdk)
try:
    from claude_agent_sdk import query, ClaudeAgentOptions, AgentDefinition
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    print("Note: claude-agent-sdk not installed. Cloud-only mode available.")


@dataclass
class TaskResult:
    task: str
    status: str  # "success" | "error" | "pending"
    output: Optional[str] = None
    session_id: Optional[str] = None


async def run_local(prompt: str, working_dir: str = ".") -> TaskResult:
    """Execute task locally via Agent SDK."""
    if not SDK_AVAILABLE:
        return TaskResult(task=prompt, status="error", output="SDK not installed")

    results = []
    try:
        async for msg in query(
            prompt=prompt,
            options=ClaudeAgentOptions(
                working_directory=working_dir,
                allowed_tools=["Read", "Edit", "Bash", "Glob", "Grep", "Task"],
            )
        ):
            if hasattr(msg, "result"):
                results.append(msg.result)

        return TaskResult(
            task=prompt,
            status="success",
            output=results[-1] if results else "No output"
        )
    except Exception as e:
        return TaskResult(task=prompt, status="error", output=str(e))


def run_cloud(prompt: str) -> TaskResult:
    """Hand off task to cloud via claude --remote."""
    try:
        # This spawns a cloud session on claude.ai/code
        result = subprocess.run(
            ["claude", "--remote", prompt],
            capture_output=True,
            text=True,
            timeout=30  # Just for spawning, not completion
        )

        # Parse session ID from output if available
        # Format varies, but typically includes session identifier
        output = result.stdout + result.stderr

        return TaskResult(
            task=prompt,
            status="pending",  # Cloud tasks are async
            output=f"Cloud session spawned. Use /tasks to monitor.\n{output[:200]}"
        )
    except subprocess.TimeoutExpired:
        return TaskResult(
            task=prompt,
            status="pending",
            output="Cloud session spawned (timeout is expected for async)"
        )
    except Exception as e:
        return TaskResult(task=prompt, status="error", output=str(e))


async def run_parallel(tasks_file: str) -> list[TaskResult]:
    """
    Run multiple tasks in parallel.

    tasks.yaml format:
    ```
    tasks:
      - prompt: "fix auth bug"
        mode: local
      - prompt: "refactor entire API"
        mode: cloud
      - prompt: "add comprehensive tests"
        mode: cloud
    ```
    """
    with open(tasks_file) as f:
        config = yaml.safe_load(f)

    results = []
    local_tasks = []
    cloud_tasks = []

    for task in config.get("tasks", []):
        if task.get("mode") == "local":
            local_tasks.append(task["prompt"])
        else:
            cloud_tasks.append(task["prompt"])

    # Run local tasks concurrently
    if local_tasks and SDK_AVAILABLE:
        local_results = await asyncio.gather(
            *[run_local(t) for t in local_tasks],
            return_exceptions=True
        )
        results.extend(local_results)

    # Spawn cloud tasks (these are fire-and-forget)
    for prompt in cloud_tasks:
        result = run_cloud(prompt)
        results.append(result)

    return results


def check_tasks():
    """Check status of running cloud tasks."""
    subprocess.run(["claude", "/tasks"])


def teleport_session(session_id: Optional[str] = None):
    """Teleport a cloud session back to local."""
    if session_id:
        subprocess.run(["claude", "--teleport", session_id])
    else:
        subprocess.run(["claude", "--teleport"])


def main():
    parser = argparse.ArgumentParser(description="Remote Agent Orchestrator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Local execution
    local_parser = subparsers.add_parser("local", help="Run task locally via SDK")
    local_parser.add_argument("prompt", help="Task prompt")
    local_parser.add_argument("--dir", default=".", help="Working directory")

    # Cloud execution
    cloud_parser = subparsers.add_parser("cloud", help="Hand off to claude.ai/code")
    cloud_parser.add_argument("prompt", help="Task prompt")

    # Parallel execution
    parallel_parser = subparsers.add_parser("parallel", help="Run tasks from YAML")
    parallel_parser.add_argument("file", help="Tasks YAML file")

    # Check tasks
    subparsers.add_parser("status", help="Check running cloud tasks")

    # Teleport
    tp_parser = subparsers.add_parser("teleport", help="Teleport session back")
    tp_parser.add_argument("--session", help="Session ID (optional)")

    args = parser.parse_args()

    if args.command == "local":
        result = asyncio.run(run_local(args.prompt, args.dir))
        print(f"Status: {result.status}")
        print(f"Output: {result.output}")

    elif args.command == "cloud":
        result = run_cloud(args.prompt)
        print(f"Status: {result.status}")
        print(f"Output: {result.output}")

    elif args.command == "parallel":
        results = asyncio.run(run_parallel(args.file))
        for r in results:
            print(f"\n[{r.status}] {r.task[:50]}...")
            if r.output:
                print(f"  {r.output[:100]}")

    elif args.command == "status":
        check_tasks()

    elif args.command == "teleport":
        teleport_session(args.session)


if __name__ == "__main__":
    main()
