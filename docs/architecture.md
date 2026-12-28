# Architecture — TrustChain AI Agent Network

## System Layers
1. **Python Orchestration & Attack Harness (`backend/`):** Separates duties across Coordinator (`coord-1`), Executor (`exec-1`), and Validator (`val-1`) roles alongside agent registry and attack simulation logic.
2. **SQLite Hash-Chained Audit Trail (`backend/storage.py`):** Persists agent state and links sequential audit records using SHA-256 hash chaining so post-hoc database edits fail integrity verification.
3. **Solidity Contract Mirrors (`blockchain/contracts/`):** `AgentRegistry.sol` and `ReputationManager.sol` define on-chain identity/ownership and reputation rules as drafted, unwired mirrors (no live RPC or testnet broadcast claimed).
4. **Static Human-Oversight Console (`frontend/`):** Zero-dependency client-side mirror visualizing kill-switches, a 5-stage task execution pipeline, attack outcomes, simulated contract wiring, and an inspectable audit log.

## Verified Security & Integrity Tests (`pytest`)
| Test File | Coverage | Status |
| :--- | :--- | :--- |
| `tests/test_bad_work.py` | Rejects empty executor output | Passing |
| `tests/test_fake_reviews.py` | Ensures validator identity is recorded by coordinator | Passing |
| `tests/test_impersonation.py` | Rejects tampered output hashes | Passing |
| `tests/test_storage_integrity.py` | Detects direct tampering in SQLite SHA-256 audit chain | Passing |

## Known Limitations
- **Simulation vs. Verified Runtime:** `frontend/` runs purely in-memory in the browser using a lightweight offline hash; real SHA-256 tamper-detection verification runs in `backend/storage.py` via `pytest`.
- **Fake-Review Mitigation:** Unverified reviews are flagged (`FLAGGED_UNVERIFIED`) rather than automatically slashed until stake-weighted quorum is implemented.
- **No Live RPC / Signing:** Wallet broadcasting, Hardhat deployment, and EIP-712 typed-data signing are not wired into the hackathon build.

## v2 Roadmap
- Deploy `AgentRegistry.sol` and `ReputationManager.sol` to a local Hardhat node or testnet with unauthorized-update tests.
- Add content-addressed task attestations (`TaskAttestation.sol`).
- Enforce EIP-712 typed-data signatures with nonces and expiration timestamps.
- Implement stake-weighted review quorum (noting that validator collusion remains a broader governance problem beyond smart contracts alone).
