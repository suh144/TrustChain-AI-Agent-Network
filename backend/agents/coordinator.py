from dataclasses import dataclass
from backend.agents.executor import ExecutorAgent, ExecutionResult
from backend.agents.validator import ValidatorAgent, ValidationDecision


@dataclass
class TaskCycle:
    execution: ExecutionResult
    validation: ValidationDecision


class CoordinatorAgent:
    def __init__(self, executor: ExecutorAgent, validator: ValidatorAgent) -> None:
        self.executor = executor
        self.validator = validator
        self.history: dict[str, TaskCycle] = {}

    def dispatch(self, task_id: str, prompt: str) -> TaskCycle:
        execution = self.executor.run(task_id=task_id, prompt=prompt)
        validation = self.validator.validate(execution)
        cycle = TaskCycle(execution=execution, validation=validation)
        self.history[task_id] = cycle
        return cycle