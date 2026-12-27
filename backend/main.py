from backend.agents.coordinator import CoordinatorAgent
from backend.agents.executor import ExecutorAgent
from backend.agents.validator import ValidatorAgent


def main() -> None:
    coordinator = CoordinatorAgent(
        executor=ExecutorAgent(address="0xExec1"),
        validator=ValidatorAgent(address="0xVal1"),
    )
    cycle = coordinator.dispatch(
        task_id="demo-1",
        prompt="Verify trust-chain attestation pipeline",
    )
    print(
        {
            "task_id": cycle.execution.task_id,
            "hash": cycle.execution.output_hash,
            "approved": cycle.validation.approved,
            "reason": cycle.validation.reason,
        }
    )


if __name__ == "__main__":
    main()