from backend.agents.coordinator import CoordinatorAgent
from backend.agents.executor import ExecutorAgent
from backend.agents.validator import ValidatorAgent


def test_coordinator_records_validator_identity():
    coordinator = CoordinatorAgent(
        executor=ExecutorAgent(address="0xExec1"),
        validator=ValidatorAgent(address="0xValOfficial"),
    )

    cycle = coordinator.dispatch(task_id="task-review-1", prompt="Summarize logs")

    assert cycle.validation.validator_address == "0xValOfficial"
    assert cycle.validation.approved is True
    assert "task-review-1" in coordinator.history