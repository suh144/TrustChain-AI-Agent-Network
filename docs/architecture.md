# TrustChain AI Agent Network — Architecture

## Overview
TrustChain AI Agent Network uses a layered hybrid architecture to separate **off-chain execution and verification** (Python + SQLite) from **on-chain identity, task anchoring, and reputation state** (Solidity). The design borrows lightweight Enterprise Architecture (EA) governance principles—layering, separation of duties, traceability, and Architecture Decision Records (ADRs)—without adding heavy enterprise infrastructure during hackathon grading.

## Layered Architecture
- **Discovery & Policy Layer (`backend/registry.py`)**: Tracks agent metadata (`agent_id`, `address`, `role`, `owner`, `capabilities`, `allowed_actions`, `reputation`, `paused`) and filters eligible partners for tasks.
- **Orchestration & Execution Layer (`backend/agents/coordinator.py`, `executor.py`, `validator.py`, `main.py`)**: Routes work across Coordinator, Executor, and Validator roles, builds canonical payloads, computes `0x`-prefixed SHA-256 hashes, and enforces non-empty / hash-match checks.
- **Persistence & Audit Layer (`backend/storage.py`)**: Stores `agents`, `tasks`, `reviews`, and hash-chained `audit_events` in SQLite with atomic updates, idempotent task finalization, and `verify_audit_chain()` tamper detection.
- **On-Chain Attestation Layer (`blockchain/contracts/AgentRegistry.sol`)**: Models roles, agent records, task anchors, and reputation adjustments (`+10` / `-25` clamped at `0`) as an accountability reference.
- **Control & Presentation Layer (`frontend/index.html`, `script.js`, `style.css`)**: Client-side demo console for inspecting discovery, kill-switch toggles, attack outcomes, and audit traces using synthetic data.
- **Verification Layer (`tests/`)**: `pytest` checks covering bad work, fake-review identity recording, impersonation hash tampering, and SQLite audit-chain tamper detection.

## Governance & Trust Boundaries
| Boundary / Control | Current Implementation | Gap / Honest Limitation |
| --- | --- | --- |
| **Separation of duties** | Distinct Executor, Validator, and Coordinator roles; `onlyValidator` / `onlyOwner` in contract | Off-chain calls are not yet bound to hardware/wallet signatures |
| **Human-in-the-loop override** | `paused` kill-switch persisted in SQLite + UI toggle | No RBAC, MFA, or multi-approver sign-off |
| **Auditability & integrity** | Append-only `audit_events` with `prev_hash` / `event_hash` chain and `tasks` / `reviews` tables | Local SQLite only; no distributed SIEM or WORM storage |
| **Incentive & Sybil defense** | Reputation deltas and `reviews` tracking with `verified_validator` flag | No stake slashing or stake-weighted quorum yet |

## Architecture Decision Records (ADRs)
- **ADR-01 — SQLite over PostgreSQL for grading:** Chosen for zero-server setup, deterministic local runs, and transactional audit logging. Multi-node PostgreSQL is left out for target-state scaling.
- **ADR-02 — Hash anchoring over full on-chain payloads:** Keeps prompts/outputs off-chain while anchoring integrity checks; cryptographic signing (e.g., EIP-712) and production RPC deployment are left out.
- **ADR-03 — Client-side demo UI:** Avoids live API/auth failures during judging; explicitly mirrors the Python/SQLite state model rather than acting as a separate backend service.