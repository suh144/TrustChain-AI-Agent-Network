from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class StoredAgent:
    agent_id: str
    address: str
    role: str
    owner: str
    capabilities: list[str]
    allowed_actions: list[str]
    reputation: int = 100
    paused: bool = False


class SQLiteStorage:
    """SQLite store for agent profiles, tasks, reviews, kill-switch, and hash-chained audit logs."""

    def __init__(self, db_path: str | Path = "data/trustchain.db") -> None:
        self.db_path = Path(db_path)
        if str(self.db_path) != ":memory:":
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS agents (
                        agent_id TEXT PRIMARY KEY,
                        address TEXT NOT NULL,
                        role TEXT NOT NULL,
                        owner TEXT NOT NULL,
                        capabilities_json TEXT NOT NULL,
                        allowed_actions_json TEXT NOT NULL,
                        reputation INTEGER NOT NULL DEFAULT 100 CHECK (reputation >= 0),
                        paused INTEGER NOT NULL DEFAULT 0 CHECK (paused IN (0, 1)),
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS tasks (
                        task_id TEXT PRIMARY KEY,
                        executor_id TEXT NOT NULL REFERENCES agents(agent_id),
                        validator_id TEXT NOT NULL REFERENCES agents(agent_id),
                        output_hash TEXT NOT NULL,
                        approved INTEGER CHECK (approved IN (0, 1)),
                        finalized INTEGER NOT NULL DEFAULT 0 CHECK (finalized IN (0, 1)),
                        reason TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        finalized_at TEXT
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS reviews (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        task_id TEXT NOT NULL REFERENCES tasks(task_id),
                        reviewer_id TEXT NOT NULL REFERENCES agents(agent_id),
                        target_agent_id TEXT NOT NULL REFERENCES agents(agent_id),
                        score INTEGER NOT NULL CHECK (score BETWEEN -100 AND 100),
                        stake_weight INTEGER NOT NULL DEFAULT 1 CHECK (stake_weight >= 0),
                        verified_validator INTEGER NOT NULL DEFAULT 0 CHECK (verified_validator IN (0, 1)),
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS audit_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        event_type TEXT NOT NULL,
                        actor TEXT NOT NULL,
                        payload_json TEXT NOT NULL,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        prev_hash TEXT NOT NULL,
                        event_hash TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_tasks_executor_finalized ON tasks(executor_id, finalized);"
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_audit_type_created ON audit_events(event_type, created_at);"
                )
                conn.execute(
                    "CREATE INDEX IF NOT EXISTS idx_reviews_target ON reviews(target_agent_id, task_id);"
                )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    @staticmethod
    def _compute_event_hash(
        event_type: str,
        actor: str,
        payload_json: str,
        created_at: str,
        prev_hash: str,
    ) -> str:
        canonical = json.dumps(
            {
                "event_type": event_type,
                "actor": actor,
                "payload_json": payload_json,
                "created_at": created_at,
                "prev_hash": prev_hash,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return "0x" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _append_event_tx(
        self,
        conn: sqlite3.Connection,
        event_type: str,
        actor: str,
        payload: dict[str, Any],
    ) -> int:
        prev = conn.execute(
            "SELECT event_hash FROM audit_events ORDER BY id DESC LIMIT 1"
        ).fetchone()
        prev_hash = prev["event_hash"] if prev else "GENESIS"
        payload_json = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        created_at = conn.execute("SELECT CURRENT_TIMESTAMP AS ts").fetchone()["ts"]
        event_hash = self._compute_event_hash(
            event_type, actor, payload_json, created_at, prev_hash
        )
        cur = conn.execute(
            """
            INSERT INTO audit_events (event_type, actor, payload_json, created_at, prev_hash, event_hash)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (event_type, actor, payload_json, created_at, prev_hash, event_hash),
        )
        return int(cur.lastrowid)

    def upsert_agent(self, agent: StoredAgent) -> None:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                conn.execute(
                    """
                    INSERT INTO agents (
                        agent_id, address, role, owner,
                        capabilities_json, allowed_actions_json, reputation, paused
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(agent_id) DO UPDATE SET
                        address = excluded.address,
                        role = excluded.role,
                        owner = excluded.owner,
                        capabilities_json = excluded.capabilities_json,
                        allowed_actions_json = excluded.allowed_actions_json,
                        reputation = excluded.reputation,
                        paused = excluded.paused,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (
                        agent.agent_id,
                        agent.address,
                        agent.role,
                        agent.owner,
                        json.dumps(sorted(agent.capabilities)),
                        json.dumps(sorted(agent.allowed_actions)),
                        max(0, agent.reputation),
                        int(agent.paused),
                    ),
                )
                self._append_event_tx(
                    conn,
                    "agent_upserted",
                    agent.agent_id,
                    {"role": agent.role, "reputation": max(0, agent.reputation), "paused": agent.paused},
                )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def set_paused(self, agent_id: str, paused: bool, actor: str = "human_operator") -> None:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                cur = conn.execute(
                    """
                    UPDATE agents
                    SET paused = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE agent_id = ?
                    """,
                    (int(paused), agent_id),
                )
                if cur.rowcount == 0:
                    raise ValueError(f"Unknown agent_id: {agent_id}")
                self._append_event_tx(
                    conn,
                    "kill_switch",
                    actor,
                    {"agent_id": agent_id, "paused": paused},
                )
                conn.execute("COMMIT;")
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def record_event(self, event_type: str, actor: str, payload: dict[str, Any]) -> int:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                event_id = self._append_event_tx(conn, event_type, actor, payload)
                conn.execute("COMMIT;")
                return event_id
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def apply_task_outcome(
        self,
        task_id: str,
        executor_id: str,
        validator_id: str,
        output_hash: str,
        approved: bool,
        reason: str,
        rep_delta: int,
    ) -> int:
        """Atomically records a task, enforces idempotency, updates reputation, and logs an audit event."""
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                existing = conn.execute(
                    "SELECT finalized, approved FROM tasks WHERE task_id = ?",
                    (task_id,),
                ).fetchone()
                if existing is not None:
                    if existing["finalized"] == 1 and bool(existing["approved"]) != approved:
                        raise ValueError(f"Conflicting re-finalization for task_id={task_id}")
                    row = conn.execute(
                        "SELECT reputation FROM agents WHERE agent_id = ?",
                        (executor_id,),
                    ).fetchone()
                    conn.execute("COMMIT;")
                    return int(row["reputation"])

                conn.execute(
                    """
                    INSERT INTO tasks (
                        task_id, executor_id, validator_id, output_hash,
                        approved, finalized, reason, finalized_at
                    ) VALUES (?, ?, ?, ?, ?, 1, ?, CURRENT_TIMESTAMP)
                    """,
                    (task_id, executor_id, validator_id, output_hash, int(approved), reason),
                )

                current_row = conn.execute(
                    "SELECT reputation, paused FROM agents WHERE agent_id = ?",
                    (executor_id,),
                ).fetchone()
                if current_row is None:
                    raise ValueError(f"Unknown executor_id: {executor_id}")

                new_rep = max(0, int(current_row["reputation"]) + rep_delta)
                conn.execute(
                    """
                    UPDATE agents
                    SET reputation = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE agent_id = ?
                    """,
                    (new_rep, executor_id),
                )

                self._append_event_tx(
                    conn,
                    "task_finalized",
                    validator_id,
                    {
                        "task_id": task_id,
                        "executor_id": executor_id,
                        "approved": approved,
                        "reason": reason,
                        "rep_delta": rep_delta,
                        "new_reputation": new_rep,
                    },
                )
                conn.execute("COMMIT;")
                return new_rep
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def record_review(
        self,
        task_id: str,
        reviewer_id: str,
        target_agent_id: str,
        score: int,
        stake_weight: int = 1,
        verified_validator: bool = False,
    ) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE;")
            try:
                conn.execute(
                    """
                    INSERT INTO reviews (
                        task_id, reviewer_id, target_agent_id,
                        score, stake_weight, verified_validator
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        task_id,
                        reviewer_id,
                        target_agent_id,
                        score,
                        stake_weight,
                        int(verified_validator),
                    ),
                )
                # Explicit honest check: unverified/Sybil accounts contribute 0 to trusted reputation.
                trusted_delta = score if (verified_validator and stake_weight > 0) else 0
                flagged_sybil = not verified_validator
                self._append_event_tx(
                    conn,
                    "review_submitted",
                    reviewer_id,
                    {
                        "task_id": task_id,
                        "target_agent_id": target_agent_id,
                        "score": score,
                        "verified_validator": verified_validator,
                        "trusted_delta": trusted_delta,
                        "flagged_sybil": flagged_sybil,
                    },
                )
                conn.execute("COMMIT;")
                return {
                    "trusted_delta": trusted_delta,
                    "flagged_sybil": flagged_sybil,
                }
            except Exception:
                conn.execute("ROLLBACK;")
                raise

    def verify_audit_chain(self) -> tuple[bool, str]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, event_type, actor, payload_json, created_at, prev_hash, event_hash
                FROM audit_events
                ORDER BY id ASC
                """
            ).fetchall()

        expected_prev = "GENESIS"
        for row in rows:
            if row["prev_hash"] != expected_prev:
                return False, f"Broken prev_hash at event id={row['id']}"
            recomputed = self._compute_event_hash(
                row["event_type"],
                row["actor"],
                row["payload_json"],
                row["created_at"],
                row["prev_hash"],
            )
            if recomputed != row["event_hash"]:
                return False, f"Tampered event_hash at event id={row['id']}"
            expected_prev = row["event_hash"]
        return True, f"Verified {len(rows)} audit events"

    def list_events(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, event_type, actor, payload_json, created_at, prev_hash, event_hash
                FROM audit_events
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "id": r["id"],
                "event_type": r["event_type"],
                "actor": r["actor"],
                "payload": json.loads(r["payload_json"]),
                "created_at": r["created_at"],
                "prev_hash": r["prev_hash"],
                "event_hash": r["event_hash"],
            }
            for r in rows
        ]