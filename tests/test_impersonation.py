from backend.agents.executor import ExecutorAgent
from backend.agents.validator import ValidatorAgent


def test_tampered_output_hash_is_rejected():
    executor = ExecutorAgent(address="0xExec1")
    validator = ValidatorAgent(address="0xVal1")

    result = executor.run(task_id="task-1", prompt="Audit node telemetry")
    spoofed = result.__class__(
        task_id=result.task_id,
        executor_address="0xFakeExec",
        payload=result.payload,
        output_hash="0x" + "0" * 64,
    )

    decision = validator.validate(spoofed)
    assert decision.approved is False
    assert decision.reason == "Hash mismatch"