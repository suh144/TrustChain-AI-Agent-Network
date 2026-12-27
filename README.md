# TrustChain-AI-Agent-Network

Prototype multi-agent trust and attestation system pairing Python off-chain execution/validation with an `AgentRegistry` Solidity contract.

## Repository Layout
- `backend/` — `CoordinatorAgent`, `ExecutorAgent`, `ValidatorAgent`, `main.py`, `requirements.txt`
- `blockchain/contracts/AgentRegistry.sol` — Role registry, task anchoring, and reputation updates
- `frontend/` — Static demo UI files (`index.html`, `style.css`, `script.js`)
- `tests/` — `pytest` checks for impersonation, fake reviews, and bad work
- `docs/architecture.md` — Trust boundaries and threat model

## Local Runbook (PowerShell)
Install test dependencies:
```powershell
py -m pip install -r backend\requirements.txt