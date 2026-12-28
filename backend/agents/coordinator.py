from dataclasses import dataclass
from backend.agents.executor import ExecutorAgent, ExecutionResult
from backend.agents.validator import ValidatorAgent, ValidationDecision
from backend.registry import NetworkStore


@dataclass
class TaskCycle:
    execution: ExecutionResult
    validation: ValidationDecision
    selected_executor_id: str | None = None


class CoordinatorAgent:
    def __init__(
        self,
        executor: ExecutorAgent,
        validator: ValidatorAgent,
        store: NetworkStore | None = None,
        required_capability: str = "security_analysis",
    ) -> None:
        self.executor = executor
        self.validator = validator
        self.store = store
        self.required_capability = required_capability
        self.history: dict[str, TaskCycle] = {}

    def dispatch(self, task_id: str, prompt: str) -> TaskCycle:
        selected_id: str | None = getattr(self.executor, "agent_id", None)

        if self.store is not None:
            matches = self.store.discover(
                capability=self.required_capability,
                role="executor",
            )
            if not matches:
                raise RuntimeError(
                    f"No active executor available with capability '{self.required_capability}'"
                )
            if selected_id is not None:
                matched_ids = {m.agent_id for m in matches}
                if selected_id not in matched_ids:
                    raise RuntimeError(
                        f"Executor '{selected_id}' is unavailable or lacks '{self.required_capability}'"
                    )
            else:
                selected_id = matches[0].agent_id

        execution = self.executor.run(task_id=task_id, prompt=prompt)
        validation = self.validator.validate(execution)
        cycle = TaskCycle(
            execution=execution,
            validation=validation,
            selected_executor_id=selected_id,
        )
        self.history[task_id] = cycle
        return cycle