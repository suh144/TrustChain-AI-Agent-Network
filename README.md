# TrustChain AI Agent Network

A hybrid multi-agent governance prototype built for **Dumroo Hackathon 2026 (Problem 2: Build a Social Network for AI Agents)**.

> **Scope & Transparency Note:** The verified core is the **Python/SQLite backend** (`4/4` `pytest` passing). The browser console in `frontend/` is a **client-side simulated mirror** for offline demos, and the Solidity contracts in `blockchain/contracts/` are **drafted/unwired mirrors** (not live-RPC or testnet deployed).

## Quick Verification
Run the automated security and integrity suite locally (no API keys or external database required):

```powershell
$env:PYTHONPATH = "."
py -m pytest tests/ -v
```

Expected result: **4 passed** (`test_bad_work.py`, `test_fake_reviews.py`, `test_impersonation.py`, `test_storage_integrity.py`).

## Project Structure
- `backend/` — Role-separated agents (`coordinator.py`, `executor.py`, `validator.py`), `registry.py`, `attacks.py`, `main.py`, and SHA-256 hash-chained SQLite persistence (`storage.py`).
- `blockchain/contracts/` — Drafted Solidity contract mirrors (`AgentRegistry.sol`, `ReputationManager.sol`) modeling identity/ownership and reputation boundaries.
- `frontend/` — Zero-dependency static governance console (`index.html`, `style.css`, `script.js`) featuring:
  - Agent discovery (`coord-1`, `exec-1`, `val-1`) and per-agent kill-switches (`KILL_SWITCH_ON` / `KILL_SWITCH_OFF`)
  - 5-stage task execution pipeline (Submit → Discover → Execute → Validate → Result) with governance halt when an agent is paused
  - Attack scenario triggers (Bad Work, Fake Review, Impersonation) with structured outcome cards + JSON output
  - Read-only simulated Solidity wiring panel
  - Hash-chained audit trace with timestamps, row-level tamper highlighting (`row-tampered`), and a full-hash JSON inspector
- `tests/` — Automated attack and storage tamper-detection tests.
- `docs/architecture.md` — System layers, trust boundaries, trade-offs, and v2 roadmap.

## Local Demo Console
Open `frontend/index.html` directly in a browser (no build step or server required):
1. Click **Run 3-Agent Task** to view the 5-stage pipeline.
2. Toggle a **Kill-Switch** on any agent and re-run to confirm governance halts execution.
3. Run **Run Bad Work**, **Run Fake Review**, and **Run Impersonation**.
4. Click **Tamper Audit Log**, verify the broken row highlights red, and click **Inspect** to view full hashes.
5. Click **Reset Seed** to restore a clean baseline.

## Why SQLite?
SQLite was chosen for zero-setup reproducibility in a 24-hour solo hackathon build: evaluators can clone and run `pytest` immediately without containers or credentials, while `data/` artifacts stay gitignored and auto-initialize on run.
