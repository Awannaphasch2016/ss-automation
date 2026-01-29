#!/usr/bin/env python3
"""
Multi-Machine Agent Orchestrator

Coordinates Agent SDK workers across multiple machines.
Inspired by Agentrooms (HTTP endpoints) and Claude-Flow (task distribution).

Usage:
    # Register workers
    python multi_machine_orchestrator.py register local http://localhost:8081
    python multi_machine_orchestrator.py register mac-mini http://100.x.x.1:8081
    python multi_machine_orchestrator.py register aws-gpu http://100.x.x.2:8081

    # Run task on specific worker
    python multi_machine_orchestrator.py run aws-gpu "train the model"

    # Run task on any available worker
    python multi_machine_orchestrator.py run-any "fix the bug"

    # Parallel across all workers
    python multi_machine_orchestrator.py scatter "review code quality"

    # Check all workers
    python multi_machine_orchestrator.py status
"""

import asyncio
import aiohttp
import argparse
import json
import uuid
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Optional

CONFIG_PATH = Path.home() / ".claude" / "workers.json"


@dataclass
class Worker:
    name: str
    url: str
    tags: list[str] = None  # e.g., ["gpu", "high-memory"]

    def __post_init__(self):
        if self.tags is None:
            self.tags = []


def load_workers() -> dict[str, Worker]:
    if CONFIG_PATH.exists():
        data = json.loads(CONFIG_PATH.read_text())
        return {name: Worker(**w) for name, w in data.items()}
    return {}


def save_workers(workers: dict[str, Worker]):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {name: asdict(w) for name, w in workers.items()}
    CONFIG_PATH.write_text(json.dumps(data, indent=2))


async def health_check(worker: Worker) -> dict:
    """Check if worker is healthy."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{worker.url}/health", timeout=5) as resp:
                if resp.status == 200:
                    return await resp.json()
                return {"status": "unhealthy", "code": resp.status}
    except Exception as e:
        return {"status": "unreachable", "error": str(e)}


async def submit_task(worker: Worker, prompt: str, task_id: str = None) -> dict:
    """Submit task to worker."""
    task_id = task_id or str(uuid.uuid4())[:8]

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{worker.url}/run",
                json={"task_id": task_id, "prompt": prompt},
                timeout=30
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                return {"status": "error", "code": resp.status, "detail": await resp.text()}
    except Exception as e:
        return {"status": "error", "error": str(e)}


async def get_task_status(worker: Worker, task_id: str) -> dict:
    """Get task status from worker."""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{worker.url}/task/{task_id}", timeout=10) as resp:
                return await resp.json()
    except Exception as e:
        return {"status": "error", "error": str(e)}


async def run_on_worker(worker_name: str, prompt: str):
    """Run task on specific worker."""
    workers = load_workers()
    if worker_name not in workers:
        print(f"Worker '{worker_name}' not found. Available: {list(workers.keys())}")
        return

    worker = workers[worker_name]
    print(f"Submitting to {worker_name} ({worker.url})...")

    result = await submit_task(worker, prompt)
    print(f"Task ID: {result.get('task_id')}")
    print(f"Status: {result.get('status')}")

    if result.get("status") in ["pending", "running"]:
        print(f"\nPoll status with:")
        print(f"  python multi_machine_orchestrator.py poll {worker_name} {result.get('task_id')}")


async def run_any(prompt: str):
    """Run on first available worker."""
    workers = load_workers()
    if not workers:
        print("No workers registered. Use 'register' command first.")
        return

    # Find first healthy worker
    for name, worker in workers.items():
        health = await health_check(worker)
        if health.get("status") == "healthy":
            active = health.get("active_tasks", 0)
            print(f"Selected: {name} (active tasks: {active})")
            await run_on_worker(name, prompt)
            return

    print("No healthy workers available.")


async def scatter(prompt: str):
    """Run same task on all workers (parallel exploration)."""
    workers = load_workers()
    if not workers:
        print("No workers registered.")
        return

    print(f"Scattering to {len(workers)} workers...")
    tasks = []
    for name, worker in workers.items():
        task_id = f"{name}-{str(uuid.uuid4())[:4]}"
        tasks.append((name, submit_task(worker, prompt, task_id)))

    results = await asyncio.gather(*[t[1] for t in tasks], return_exceptions=True)

    for (name, _), result in zip(tasks, results):
        if isinstance(result, Exception):
            print(f"  {name}: ERROR - {result}")
        else:
            print(f"  {name}: {result.get('status')} (task_id: {result.get('task_id')})")


async def status():
    """Check all workers."""
    workers = load_workers()
    if not workers:
        print("No workers registered.")
        return

    print("Worker Status:")
    print("-" * 60)

    health_tasks = [(name, health_check(w)) for name, w in workers.items()]
    results = await asyncio.gather(*[t[1] for t in health_tasks])

    for (name, _), health in zip(health_tasks, results):
        worker = workers[name]
        status = health.get("status", "unknown")
        active = health.get("active_tasks", "?")
        sdk = "SDK" if health.get("sdk_available") else "no-SDK"
        print(f"  {name:15} {worker.url:30} [{status}] tasks={active} {sdk}")


async def poll(worker_name: str, task_id: str, wait: bool = False):
    """Poll task status."""
    workers = load_workers()
    if worker_name not in workers:
        print(f"Worker '{worker_name}' not found.")
        return

    worker = workers[worker_name]

    while True:
        result = await get_task_status(worker, task_id)
        status = result.get("status")
        print(f"[{status}] {task_id}")

        if status == "completed":
            print(f"\nResult:\n{result.get('result', 'No output')}")
            break
        elif status == "failed":
            print(f"\nError:\n{result.get('error', 'Unknown error')}")
            break
        elif not wait:
            break

        await asyncio.sleep(5)


def register(name: str, url: str, tags: str = ""):
    """Register a worker."""
    workers = load_workers()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()]
    workers[name] = Worker(name=name, url=url.rstrip("/"), tags=tag_list)
    save_workers(workers)
    print(f"Registered: {name} -> {url}")
    if tag_list:
        print(f"  Tags: {tag_list}")


def unregister(name: str):
    """Remove a worker."""
    workers = load_workers()
    if name in workers:
        del workers[name]
        save_workers(workers)
        print(f"Unregistered: {name}")
    else:
        print(f"Worker '{name}' not found.")


def list_workers():
    """List registered workers."""
    workers = load_workers()
    if not workers:
        print("No workers registered.")
        return

    print("Registered Workers:")
    for name, worker in workers.items():
        tags = f" [{', '.join(worker.tags)}]" if worker.tags else ""
        print(f"  {name}: {worker.url}{tags}")


def main():
    parser = argparse.ArgumentParser(description="Multi-Machine Agent Orchestrator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Register
    reg = subparsers.add_parser("register", help="Register a worker")
    reg.add_argument("name", help="Worker name")
    reg.add_argument("url", help="Worker URL (e.g., http://100.x.x.1:8081)")
    reg.add_argument("--tags", default="", help="Comma-separated tags")

    # Unregister
    unreg = subparsers.add_parser("unregister", help="Remove a worker")
    unreg.add_argument("name", help="Worker name")

    # List
    subparsers.add_parser("list", help="List workers")

    # Status
    subparsers.add_parser("status", help="Check all workers")

    # Run on specific worker
    run = subparsers.add_parser("run", help="Run on specific worker")
    run.add_argument("worker", help="Worker name")
    run.add_argument("prompt", help="Task prompt")

    # Run on any available
    run_any_p = subparsers.add_parser("run-any", help="Run on first available")
    run_any_p.add_argument("prompt", help="Task prompt")

    # Scatter (all workers)
    scatter_p = subparsers.add_parser("scatter", help="Run on all workers")
    scatter_p.add_argument("prompt", help="Task prompt")

    # Poll
    poll_p = subparsers.add_parser("poll", help="Poll task status")
    poll_p.add_argument("worker", help="Worker name")
    poll_p.add_argument("task_id", help="Task ID")
    poll_p.add_argument("--wait", action="store_true", help="Wait for completion")

    args = parser.parse_args()

    if args.command == "register":
        register(args.name, args.url, args.tags)
    elif args.command == "unregister":
        unregister(args.name)
    elif args.command == "list":
        list_workers()
    elif args.command == "status":
        asyncio.run(status())
    elif args.command == "run":
        asyncio.run(run_on_worker(args.worker, args.prompt))
    elif args.command == "run-any":
        asyncio.run(run_any(args.prompt))
    elif args.command == "scatter":
        asyncio.run(scatter(args.prompt))
    elif args.command == "poll":
        asyncio.run(poll(args.worker, args.task_id, args.wait))


if __name__ == "__main__":
    main()
