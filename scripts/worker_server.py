#!/usr/bin/env python3
"""
Agent Worker Server

Run this on each compute node (local, remote, cloud).
Exposes Agent SDK execution via HTTP endpoint.

Usage:
    pip install fastapi uvicorn claude-agent-sdk
    python worker_server.py --port 8081 --name "worker-1"

    # Or with uvicorn directly:
    uvicorn worker_server:app --host 0.0.0.0 --port 8081
"""

import asyncio
import os
from typing import Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel

# Agent SDK
try:
    from claude_agent_sdk import query, ClaudeAgentOptions
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False

app = FastAPI(title="Claude Agent Worker")

# In-memory task storage (use Redis for production)
TASKS: dict[str, dict] = {}
WORKER_NAME = os.getenv("WORKER_NAME", "worker")


class TaskRequest(BaseModel):
    task_id: str
    prompt: str
    working_dir: str = "."
    allowed_tools: list[str] = ["Read", "Edit", "Bash", "Glob", "Grep"]
    timeout: int = 600  # 10 minutes default


class TaskStatus(BaseModel):
    task_id: str
    status: str  # "pending" | "running" | "completed" | "failed"
    worker: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    result: Optional[str] = None
    error: Optional[str] = None


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "worker": WORKER_NAME,
        "sdk_available": SDK_AVAILABLE,
        "active_tasks": len([t for t in TASKS.values() if t["status"] == "running"])
    }


@app.post("/run", response_model=TaskStatus)
async def run_task(request: TaskRequest, background_tasks: BackgroundTasks):
    """
    Submit a task for execution.
    Returns immediately with task_id for polling.
    """
    if not SDK_AVAILABLE:
        raise HTTPException(status_code=500, detail="Agent SDK not installed")

    if request.task_id in TASKS:
        raise HTTPException(status_code=400, detail="Task ID already exists")

    TASKS[request.task_id] = {
        "task_id": request.task_id,
        "status": "pending",
        "worker": WORKER_NAME,
        "prompt": request.prompt,
        "started_at": None,
        "completed_at": None,
        "result": None,
        "error": None,
    }

    # Execute in background
    background_tasks.add_task(execute_task, request)

    return TaskStatus(**TASKS[request.task_id])


async def execute_task(request: TaskRequest):
    """Background task execution."""
    task = TASKS[request.task_id]
    task["status"] = "running"
    task["started_at"] = datetime.utcnow().isoformat()

    try:
        results = []
        async for msg in query(
            prompt=request.prompt,
            options=ClaudeAgentOptions(
                working_directory=request.working_dir,
                allowed_tools=request.allowed_tools,
            )
        ):
            if hasattr(msg, "result"):
                results.append(msg.result)

        task["status"] = "completed"
        task["result"] = results[-1] if results else "No output"
        task["completed_at"] = datetime.utcnow().isoformat()

    except Exception as e:
        task["status"] = "failed"
        task["error"] = str(e)
        task["completed_at"] = datetime.utcnow().isoformat()


@app.get("/task/{task_id}", response_model=TaskStatus)
async def get_task(task_id: str):
    """Poll task status."""
    if task_id not in TASKS:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatus(**TASKS[task_id])


@app.get("/tasks")
async def list_tasks():
    """List all tasks on this worker."""
    return {"worker": WORKER_NAME, "tasks": list(TASKS.values())}


@app.delete("/task/{task_id}")
async def delete_task(task_id: str):
    """Remove completed task from memory."""
    if task_id not in TASKS:
        raise HTTPException(status_code=404, detail="Task not found")
    del TASKS[task_id]
    return {"deleted": task_id}


if __name__ == "__main__":
    import argparse
    import uvicorn

    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8081)
    parser.add_argument("--name", default="worker")
    parser.add_argument("--host", default="0.0.0.0")
    args = parser.parse_args()

    os.environ["WORKER_NAME"] = args.name

    print(f"Starting worker '{args.name}' on {args.host}:{args.port}")
    uvicorn.run(app, host=args.host, port=args.port)
