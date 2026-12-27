import hashlib
import json
from backend.agents.executor import ExecutorAgent
from backend.agents.validator import ValidatorAgent


def test_empty_output_is_rejected():
    executor = ExecutorAgent(address="0xExec1")
    validator = ValidatorAgent(address="0xVal1")

    result = executor.run(task_id="task-bad-1", prompt="   ")
    bad_payload = {"task_id": "task-bad-1", "prompt": "   ", "output": "   "}
    bad_hash = "0x" + hashlib.sha256(
        json.dumps(bad_payload, sort_keys=True).encode("utf-8")
    ).hexdigest()

    bad_result = result.__class__(
        task_id=result.task_id,
        executor_address=result.executor_address,
        payload=bad_payload,
        output_hash=bad_hash,
    )

    decision = validator.validate(bad_result)
    assert decision.approved is False
    assert decision.reason == "Empty output"