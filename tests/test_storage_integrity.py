import sqlite3
import pytest

from backend.storage import SQLiteStorage, StoredAgent


def test_audit_chain_detects_tampering(tmp_path):
    db_path = tmp_path / "test.db"
    store = SQLiteStorage(db_path)

    store.upsert_agent(
        StoredAgent("exec-1", "0xExec1", "Executor", "alice-sim", ["draft"], ["execute_task"], reputation=100)
    )
    store.upsert_agent(
        StoredAgent("val-1", "0xVal1", "Validator", "bob-sim", ["verify_hash"], ["approve_task"], reputation=100)
    )

    rep = store.apply_task_outcome(
        task_id="t-1",
        executor_id="exec-1",
        validator_id="val-1",
        output_hash="0x" + "a" * 64,
        approved=True,
        reason="Valid attestation",
        rep_delta=10,
    )
    assert rep == 110

    # Idempotent retry with same verdict returns same reputation without double-counting.
    rep_retry = store.apply_task_outcome(
        task_id="t-1",
        executor_id="exec-1",
        validator_id="val-1",
        output_hash="0x" + "a" * 64,
        approved=True,
        reason="Valid attestation",
        rep_delta=10,
    )
    assert rep_retry == 110

    # Conflicting re-finalization is rejected.
    with pytest.raises(ValueError, match="Conflicting re-finalization"):
        store.apply_task_outcome(
            task_id="t-1",
            executor_id="exec-1",
            validator_id="val-1",
            output_hash="0x" + "a" * 64,
            approved=False,
            reason="Flip",
            rep_delta=-25,
        )

    ok, msg = store.verify_audit_chain()
    assert ok is True, msg

    # Simulate an attacker editing audit_events directly in SQLite.
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE audit_events SET actor = 'tampered_actor' WHERE id = 1")
    conn.commit()
    conn.close()

    ok_after, reason_after = store.verify_audit_chain()
    assert ok_after is False
    assert "Tampered event_hash" in reason_after