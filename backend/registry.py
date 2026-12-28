from dataclasses import dataclass
import hashlib
import json
import sqlite3
from pathlib import Path


@dataclass
class AgentProfile:
    agent_id: str
    address: str
    role: str
    owner: str
    capabilities: list[str]
    allowed_actions: list[str]
    reputation: int = 100
    paused: bool = False


class NetworkStore:
    def __init__(self, db_path: str = "data/trustchain.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA journal_mode = WAL;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS agents (
                    agent_id TEXT PRIMARY KEY,
                    address TEXT NOT NULL,
                    role TEXT NOT NULL,
                    owner TEXT NOT NULL,
                    capabilities_json TEXT NOT NULL,
                    allowed_actions_json TEXT NOT NULL,
                    reputation INTEGER NOT NULL DEFAULT 100,
                    paused INTEGER NOT NULL DEFAULT 0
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
                    prev_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
                """
            )

    def upsert_agent(self, profile: AgentProfile) -> None:
        reputation = max(0, min(100, profile.reputation))
        with self._connect() as conn:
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
                    paused = excluded.paused
                """,
                (
                    profile.agent_id,
                    profile.address,
                    profile.role,
                    profile.owner,
                    json.dumps(sorted(profile.capabilities)),
                    json.dumps(sorted(profile.allowed_actions)),
                    reputation,
                    int(profile.paused),
                ),
            )

    def get_agent(self, agent_id: str) -> AgentProfile | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT agent_id, address, role, owner,
                       capabilities_json, allowed_actions_json, reputation, paused
                FROM agents
                WHERE agent_id = ?
                """,
                (agent_id,),
            ).fetchone()
        if not row:
            return None
        return AgentProfile(
            agent_id=row[0],
            address=row[1],
            role=row[2],
            owner=row[3],
            capabilities=json.loads(row[4]),
            allowed_actions=json.loads(row[5]),
            reputation=row[6],
            paused=bool(row[7]),
        )

    def discover(self, capability: str, role: str | None = None) -> list[AgentProfile]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT agent_id, address, role, owner,
                       capabilities_json, allowed_actions_json, reputation, paused
                FROM agents
                WHERE paused = 0
                ORDER BY reputation DESC
                """
            ).fetchall()

        matches: list[AgentProfile] = []
        for row in rows:
            caps = json.loads(row[4])
            if capability in caps and (role is None or row[2] == role):
                matches.append(
                    AgentProfile(
                        agent_id=row[0],
                        address=row[1],
                        role=row[2],
                        owner=row[3],
                        capabilities=caps,
                        allowed_actions=json.loads(row[5]),
                        reputation=row[6],
                        paused=bool(row[7]),
                    )
                )
        return matches

    def set_kill_switch(self, agent_id: str, paused: bool) -> None:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE agents SET paused = ? WHERE agent_id = ?",
                (int(paused), agent_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"Unknown agent_id: {agent_id}")
        self.append_event("kill_switch", "human_operator", {"agent_id": agent_id, "paused": paused})

    def adjust_reputation(self, agent_id: str, delta: int, reason: str) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT reputation FROM agents WHERE agent_id = ?", (agent_id,)
            ).fetchone()
            if not row:
                raise KeyError(f"Unknown agent_id: {agent_id}")
            previous = row[0]
            updated = max(0, min(100, previous + delta))
            conn.execute(
                "UPDATE agents SET reputation = ? WHERE agent_id = ?",
                (updated, agent_id),
            )
        self.append_event(
            "reputation_delta",
            agent_id,
            {
                "previous_reputation": previous,
                "delta": delta,
                "reputation": updated,
                "reason": reason,
            },
        )
        return updated

    def reputation_history(self, agent_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, payload_json
                FROM audit_events
                WHERE event_type = 'reputation_delta' AND actor = ?
                ORDER BY id ASC
                """,
                (agent_id,),
            ).fetchall()
        return [{"id": r[0], **json.loads(r[1])} for r in rows]

    def append_event(self, event_type: str, actor: str, payload: dict) -> str:
        with self._connect() as conn:
            prev = conn.execute(
                "SELECT event_hash FROM audit_events ORDER BY id DESC LIMIT 1"
            ).fetchone()
            prev_hash = prev[0] if prev else "GENESIS"
            canonical = json.dumps(
                {
                    "event_type": event_type,
                    "actor": actor,
                    "payload": payload,
                    "prev_hash": prev_hash,
                },
                sort_keys=True,
            )
            event_hash = "0x" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            conn.execute(
                """
                INSERT INTO audit_events (event_type, actor, payload_json, prev_hash, event_hash)
                VALUES (?, ?, ?, ?, ?)
                """,
                (event_type, actor, json.dumps(payload), prev_hash, event_hash),
            )
        return event_hash

    def verify_audit_chain(self) -> tuple[bool, int | None]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, event_type, actor, payload_json, prev_hash, event_hash
                FROM audit_events
                ORDER BY id ASC
                """
            ).fetchall()
        expected_prev = "GENESIS"
        for event_id, event_type, actor, payload_json, prev_hash, event_hash in rows:
            if prev_hash != expected_prev:
                return False, event_id
            payload = json.loads(payload_json)
            canonical = json.dumps(
                {
                    "event_type": event_type,
                    "actor": actor,
                    "payload": payload,
                    "prev_hash": prev_hash,
                },
                sort_keys=True,
            )
            expected_hash = "0x" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if event_hash != expected_hash:
                return False, event_id
            expected_prev = event_hash
        return True, None