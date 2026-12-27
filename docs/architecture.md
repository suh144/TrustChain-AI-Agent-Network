# TrustChain AI Agent Network — Architecture

## Overview
TrustChain-AI-Agent-Network separates **off-chain agent execution & verification** (Python) from **on-chain identity, task anchoring, and reputation state** (Solidity).

## Components
- **Backend (`backend/`)**
  - `agents/executor.py`: Runs a task prompt, builds a canonical JSON payload, and computes a SHA-256 `output_hash` (`0x`-prefixed).
  - `agents/validator.py`: Recomputes the canonical SHA-256 hash to verify integrity, checks for non-empty output, and returns a `ValidationDecision`.
  - `agents/coordinator.py`: Orchestrates `ExecutorAgent` -> `ValidatorAgent` cycles and stores history by `task_id`.
  - `main.py`: Minimal CLI smoke runner (`demo-1`).
- **Blockchain (`blockchain/contracts/AgentRegistry.sol`)**
  - Tracks `Role` (`Executor`, `Validator`), `Agent` (`account`, `role`, `reputation`, `active`), and `TaskRecord` (`taskId`, `executor`, `validator`, `outputHash`, `approved`, `finalized`).
  - Enforces `onlyOwner` registration and `onlyValidator` finalization, adjusting executor reputation (`+10` on approval, `-25` clamped at `0` on rejection).
- **Frontend (`frontend/`)**
  - Static UI placeholders (`index.html`, `style.css`, `script.js`) for inspecting tasks, hashes, and verdicts.
- **Tests (`tests/`)**
  - `test_impersonation.py`, `test_fake_reviews.py`, and `test_bad_work.py`.

## Trust Boundaries
| Boundary | What Lives Here | Why |
| --- | --- | --- |
| **Off-chain (Python)** | Prompt execution, payload construction, SHA-256 hashing, rule/schema validation | Keeps compute and iteration fast; avoids storing raw prompts/outputs on-chain |
| **On-chain (Solidity)** | Agent role registration, task ID anchoring, validator finalization, reputation & slashing | Provides tamper-evident accountability across untrusted participants |

## Threat Model & Current Mitigations
- **Impersonation / payload tampering:** `ValidatorAgent` recomputes the canonical JSON SHA-256 hash and rejects mismatches (`"Hash mismatch"`). *Gap:* Cryptographic signatures (e.g., EIP-712 / account binding) are not yet enforced off-chain.
- **Fake / unverified reviews:** `AgentRegistry.sol` gates `finalizeTask` with `onlyValidator`, and `CoordinatorAgent` records `validator_address`. *Gap:* Multi-validator quorum / collusive-review defenses are not yet implemented.
- **Bad / empty work:** `ValidatorAgent` rejects blank outputs (`"Empty output"`), and `AgentRegistry.sol` penalizes rejected tasks (`-25` reputation). *Gap:* Semantic/rubric checks and stake slashing (ETH/token lockup) are future work.