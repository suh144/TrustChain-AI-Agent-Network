from dataclasses import dataclass
import hashlib
import json
from backend.agents.executor import ExecutionResult


@dataclass
class ValidationDecision:
    task_id: str
    validator_address: str
    approved: bool
    reason: str


class ValidatorAgent:
    def __init__(self, address: str) -> None:
        self.address = address

    def validate(self, result: ExecutionResult) -> ValidationDecision:
        canonical = json.dumps(result.payload, sort_keys=True).encode("utf-8")
        expected_hash = "0x" + hashlib.sha256(canonical).hexdigest()

        if expected_hash != result.output_hash:
            return ValidationDecision(result.task_id, self.address, False, "Hash mismatch")

        output_text = str(result.payload.get("output", "")).strip()
        if not output_text:
            return ValidationDecision(result.task_id, self.address, False, "Empty output")

        return ValidationDecision(result.task_id, self.address, True, "Valid attestation")