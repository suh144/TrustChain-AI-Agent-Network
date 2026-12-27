from dataclasses import dataclass
import hashlib
import json


@dataclass
class ExecutionResult:
    task_id: str
    executor_address: str
    payload: dict
    output_hash: str


class ExecutorAgent:
    def __init__(self, address: str) -> None:
        self.address = address

    def run(self, task_id: str, prompt: str) -> ExecutionResult:
        payload = {
            "task_id": task_id,
            "prompt": prompt,
            "output": f"Executed: {prompt.strip()}",
        }
        canonical = json.dumps(payload, sort_keys=True).encode("utf-8")
        output_hash = "0x" + hashlib.sha256(canonical).hexdigest()
        return ExecutionResult(
            task_id=task_id,
            executor_address=self.address,
            payload=payload,
            output_hash=output_hash,
        )