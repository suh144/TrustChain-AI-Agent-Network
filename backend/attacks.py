import hashlib
import json
from backend.agents.executor import ExecutorAgent
from backend.agents.registry import AgentProfile, NetworkStore
from backend.agents.validator import ValidatorAgent


def seed_demo_agents(store: NetworkStore) -> None:
    for p in [
        AgentProfile("coord-1", "0xCoord1", "Coordinator", "demo-org", ["route", "audit"], ["dispatch", "halt"]),
        AgentProfile("exec-1", "0xExec1", "Executor", "alice-sim", ["summarize", "draft"], ["execute_task"]),
        AgentProfile("val-1", "0xVal1", "Validator", "bob-sim", ["verify_hash", "quality_check"], ["approve_task"]),
    ]:
        store.upsert_agent(p)


def run_attack_suite(db_path: str = "data/trustchain.db") -> list[dict]:
    store = NetworkStore(db_path)
    seed_demo_agents(store)
    validator = ValidatorAgent(address="0xVal1")
    executor = ExecutorAgent(address="0xExec1")

    # 1. Impersonation (tampered hash)
    good = executor.run(task_id="atk-imp", prompt="Draft release note")
    forged = good.__class__(
        task_id=good.task_id,
        executor_address="0xExec1",
        payload=good.payload,
        output_hash="0x" + "f" * 64,
    )
    imp_dec = validator.validate(forged)
    imp_rep = store.adjust_reputation("exec-1", -25 if not imp_dec.approved else 0, "impersonation_test")

    # 2. Fake reviews (honest gap note if unguarded)
    store.upsert_agent(AgentProfile("sybil-1", "0xSybil1", "Validator", "attacker-sim", ["verify_hash"], ["approve_task"], reputation=50))
    store.upsert_agent(AgentProfile("sybil-2", "0xSybil2", "Validator", "attacker-sim", ["verify_hash"], ["approve_task"], reputation=50))
    fake_rep = store.adjust_reputation("exec-1", 0, "fake_reviews_flagged_no_quorum_yet")

    # 3. Bad work (empty output)
    bad_payload = {"task_id": "atk-bad", "prompt": "   ", "output": "   "}
    bad_hash = "0x" + hashlib.sha256(json.dumps(bad_payload, sort_keys=True).encode("utf-8")).hexdigest()
    bad_res = executor.run(task_id="atk-bad", prompt="   ")
    bad_res = bad_res.__class__(
        task_id=bad_res.task_id,
        executor_address=bad_res.executor_address,
        payload=bad_payload,
        output_hash=bad_hash,
    )
    bad_dec = validator.validate(bad_res)
    bad_rep = store.adjust_reputation("exec-1", -25 if not bad_dec.approved else 0, "bad_work_test")

    return [
        {"attack": "impersonation", "blocked": not imp_dec.approved, "reason": imp_dec.reason, "exec_rep": imp_rep, "gap": "No EIP-712 signature check yet"},
        {"attack": "fake_reviews", "blocked": False, "reason": "Sybil accounts registered; quorum/stake weighting not enforced", "exec_rep": fake_rep, "gap": "Honest failure: needs stake-weighted quorum"},
        {"attack": "bad_work", "blocked": not bad_dec.approved, "reason": bad_dec.reason, "exec_rep": bad_rep, "gap": "Syntax/non-empty only; no semantic rubric"},
    ]