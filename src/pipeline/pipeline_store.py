"""
SQLite Pipeline Store for Step Outputs

Stores pipeline run metadata and step outputs alongside existing file writes.
Phase 1: Write-only (both file + SQLite). Phase 2 (future): SQLite as resume source.

Schema tracks:
- Pipeline runs with git commit, config, status
- Step outputs with data, timing, LLM usage

DB location: output/pipeline.db (covered by *.db in .gitignore)
"""

import json
import logging
import sqlite3
import subprocess
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent.parent / "output" / "pipeline.db"

# Step number -> name mapping
STEP_NAMES = {
    1: "brief",
    2: "strategy",
    3: "page_spec",
    4: "campaigns",
    5: "landing_page",
    6: "deploy",
    7: "meta_ads",
    8: "google_ads",
}

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS pipeline_runs (
    run_id          TEXT PRIMARY KEY,
    client_name     TEXT NOT NULL,
    started_at      TEXT NOT NULL,
    finished_at     TEXT,
    git_commit      TEXT NOT NULL,
    git_dirty       INTEGER NOT NULL DEFAULT 0,
    config_json     TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'running',
    failed_at_step  INTEGER,
    start_from_step INTEGER NOT NULL DEFAULT 1,
    total_duration_ms INTEGER,
    error_message   TEXT
);

CREATE TABLE IF NOT EXISTS step_outputs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id          TEXT NOT NULL REFERENCES pipeline_runs(run_id),
    step_number     INTEGER NOT NULL,
    step_name       TEXT NOT NULL,
    status          TEXT NOT NULL,
    output_data     TEXT,
    content_type    TEXT NOT NULL DEFAULT 'application/json',
    data_size_bytes INTEGER,
    llm_model       TEXT,
    llm_tokens      INTEGER,
    duration_ms     INTEGER,
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    error_message   TEXT,
    UNIQUE(run_id, step_number)
);
"""


def _get_git_info() -> dict:
    """Get current git commit and dirty status."""
    info = {"commit": "unknown", "dirty": True}
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            info["commit"] = result.stdout.strip()

        result = subprocess.run(
            ["git", "diff", "--quiet", "HEAD"],
            capture_output=True,
            timeout=5,
        )
        info["dirty"] = result.returncode != 0
    except Exception as e:
        logger.warning(f"Failed to get git info: {e}")

    return info


class PipelineStore:
    """SQLite store for pipeline run metadata and step outputs."""

    def __init__(self, db_path: Path = DB_PATH):
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.executescript(_SCHEMA_SQL)
        self._conn.commit()
        logger.debug(f"PipelineStore initialized: {self._db_path}")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False

    def start_run(
        self,
        client_name: str,
        config_summary: dict,
        start_from_step: int = 1,
    ) -> str:
        """Record a new pipeline run. Returns run_id."""
        run_id = uuid.uuid4().hex[:12]
        git = _get_git_info()
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")

        self._conn.execute(
            """
            INSERT INTO pipeline_runs
                (run_id, client_name, started_at, git_commit, git_dirty,
                 config_json, status, start_from_step)
            VALUES (?, ?, ?, ?, ?, ?, 'running', ?)
            """,
            (
                run_id,
                client_name,
                now,
                git["commit"],
                int(git["dirty"]),
                json.dumps(config_summary),
                start_from_step,
            ),
        )
        self._conn.commit()
        logger.info(f"Pipeline run started: {run_id} (git={git['commit']}, dirty={git['dirty']})")
        return run_id

    def save_step(
        self,
        run_id: str,
        step: int,
        step_name: str,
        data=None,
        status: str = "completed",
        content_type: str = "application/json",
        llm_model: Optional[str] = None,
        llm_tokens: Optional[int] = None,
        duration_ms: Optional[int] = None,
        error_message: Optional[str] = None,
    ) -> None:
        """Save output for a pipeline step."""
        if data is not None:
            if content_type == "application/json":
                serialized = json.dumps(data)
            else:
                serialized = str(data)
            data_size = len(serialized.encode("utf-8"))
        else:
            serialized = None
            data_size = 0

        self._conn.execute(
            """
            INSERT INTO step_outputs
                (run_id, step_number, step_name, status, output_data,
                 content_type, data_size_bytes, llm_model, llm_tokens,
                 duration_ms, error_message)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                step,
                step_name,
                status,
                serialized,
                content_type,
                data_size,
                llm_model,
                llm_tokens,
                duration_ms,
                error_message,
            ),
        )
        self._conn.commit()
        logger.debug(
            f"Step {step} ({step_name}) saved: status={status}, "
            f"size={data_size}B, duration={duration_ms}ms"
        )

    def finish_run(
        self,
        run_id: str,
        success: bool,
        total_duration_ms: Optional[int] = None,
        error_message: Optional[str] = None,
        failed_at_step: Optional[int] = None,
    ) -> None:
        """Mark a pipeline run as finished."""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        status = "completed" if success else "failed"

        cursor = self._conn.execute(
            """
            UPDATE pipeline_runs
            SET finished_at = ?, status = ?, total_duration_ms = ?,
                error_message = ?, failed_at_step = ?
            WHERE run_id = ?
            """,
            (now, status, total_duration_ms, error_message, failed_at_step, run_id),
        )
        self._conn.commit()

        if cursor.rowcount == 0:
            logger.warning(f"finish_run: no run found with id {run_id}")
        else:
            logger.info(f"Pipeline run finished: {run_id} status={status}")

    def load_step(self, run_id: str, step: int) -> Optional[dict]:
        """Load a single step output. Returns dict or None."""
        row = self._conn.execute(
            "SELECT * FROM step_outputs WHERE run_id = ? AND step_number = ?",
            (run_id, step),
        ).fetchone()

        if not row:
            return None

        result = dict(row)
        if result["output_data"] and result["content_type"] == "application/json":
            result["output_data"] = json.loads(result["output_data"])
        return result

    def load_run_outputs(self, run_id: str, up_to_step: int) -> dict:
        """
        Load all step outputs for a run up to a given step.

        Returns dict with same shape as load_all_saved_outputs() for
        future compatibility as the resume source.
        """
        rows = self._conn.execute(
            """
            SELECT * FROM step_outputs
            WHERE run_id = ? AND step_number < ? AND status = 'completed'
            ORDER BY step_number
            """,
            (run_id, up_to_step),
        ).fetchall()

        outputs = {
            "client_name": None,
            "client_brief": None,
            "strategy_package": None,
            "page_spec": None,
            "campaigns": None,
            "html_content": None,
            "local_path": None,
            "deployment_url": None,
        }

        # Get client name from run record
        run = self._conn.execute(
            "SELECT client_name FROM pipeline_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()
        if run:
            outputs["client_name"] = run["client_name"]

        for row in rows:
            data = row["output_data"]
            if data and row["content_type"] == "application/json":
                data = json.loads(data)

            step = row["step_number"]
            if step == 1:
                outputs["client_brief"] = data
            elif step == 2:
                outputs["strategy_package"] = data
            elif step == 3:
                outputs["page_spec"] = data
            elif step == 4:
                outputs["campaigns"] = data
            elif step == 5:
                outputs["html_content"] = data  # raw HTML string
            elif step == 6:
                if isinstance(data, dict):
                    outputs["deployment_url"] = data.get("deployment_url")

        return outputs

    def get_latest_run(self, client_name: str, status: Optional[str] = None) -> Optional[dict]:
        """Get the most recent run for a client, optionally filtered by status."""
        if status:
            row = self._conn.execute(
                """
                SELECT * FROM pipeline_runs
                WHERE client_name = ? AND status = ?
                ORDER BY started_at DESC LIMIT 1
                """,
                (client_name, status),
            ).fetchone()
        else:
            row = self._conn.execute(
                """
                SELECT * FROM pipeline_runs
                WHERE client_name = ?
                ORDER BY started_at DESC LIMIT 1
                """,
                (client_name,),
            ).fetchone()

        return dict(row) if row else None

    def get_latest_completed_run(self, client_name: str) -> Optional[str]:
        """Get the run_id of the latest completed run for a client."""
        run = self.get_latest_run(client_name, status="completed")
        return run["run_id"] if run else None

    def list_runs(self, client_name: Optional[str] = None, limit: int = 20) -> list[dict]:
        """List recent pipeline runs, optionally filtered by client."""
        if client_name:
            rows = self._conn.execute(
                """
                SELECT * FROM pipeline_runs
                WHERE client_name = ?
                ORDER BY started_at DESC LIMIT ?
                """,
                (client_name, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM pipeline_runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()

        return [dict(r) for r in rows]

    def check_version_compatibility(self, run_id: str) -> dict:
        """
        Compare git commit of a run with current HEAD.

        Returns dict with:
            - run_commit: commit when run was recorded
            - current_commit: current HEAD
            - compatible: True if commits match
            - run_dirty: whether working tree was dirty during run
        """
        row = self._conn.execute(
            "SELECT git_commit, git_dirty FROM pipeline_runs WHERE run_id = ?",
            (run_id,),
        ).fetchone()

        if not row:
            return {"error": f"Run {run_id} not found"}

        current = _get_git_info()
        return {
            "run_commit": row["git_commit"],
            "current_commit": current["commit"],
            "compatible": row["git_commit"] == current["commit"],
            "run_dirty": bool(row["git_dirty"]),
            "current_dirty": current["dirty"],
        }

    def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None
            logger.debug("PipelineStore closed")
