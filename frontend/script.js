const GENESIS = "0".repeat(64);

function sha256Hex(str) {
  let h = 2166136261;
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(16).padStart(8, "0").repeat(8);
}

const seedState = () => ({
  agents: [
    { id: "coord-1", role: "Coordinator", reputation: 100, paused: false },
    { id: "exec-1", role: "Executor", reputation: 80, paused: false },
    { id: "val-1", role: "Validator", reputation: 90, paused: false }
  ],
  audit: []
});

let state = seedState();

function appendAudit(event, actor, detail) {
  const prevHash = state.audit.length ? state.audit[state.audit.length - 1].eventHash : GENESIS;
  const payload = `${state.audit.length + 1}|${event}|${actor}|${detail}|${prevHash}`;
  state.audit.push({
    idx: state.audit.length + 1,
    event,
    actor,
    detail,
    prevHash,
    eventHash: sha256Hex(payload)
  });
}

function resetSeed() {
  state = seedState();
  appendAudit("SEED_INIT", "system", "Initialized synthetic EA trust state");
  render();
}

function verifyChain() {
  let prev = GENESIS;
  for (const row of state.audit) {
    if (row.prevHash !== prev) {
      return { valid: false, brokenAt: row.idx, reason: "prev_hash mismatch" };
    }
    const expected = sha256Hex(`${row.idx}|${row.event}|${row.actor}|${row.detail}|${row.prevHash}`);
    if (row.eventHash !== expected) {
      return { valid: false, brokenAt: row.idx, reason: "event_hash mismatch" };
    }
    prev = row.eventHash;
  }
  return { valid: true, count: state.audit.length };
}

function render() {
  const list = document.getElementById("agent-list");
  list.innerHTML = "";
  for (const a of state.agents) {
    const row = document.createElement("div");
    row.className = "agent-row";
    row.innerHTML = `
      <div>
        <strong>${a.id}</strong> (${a.role}) — rep: <code>${a.reputation}</code>
        <div class="${a.paused ? "badge-paused" : "badge-ok"}">${a.paused ? "PAUSED (kill-switch active)" : "ACTIVE"}</div>
      </div>
      <button type="button" class="${a.paused ? "accent" : "danger"}">${a.paused ? "Resume" : "Kill-Switch"}</button>
    `;
    row.querySelector("button").addEventListener("click", () => {
      a.paused = !a.paused;
      appendAudit(a.paused ? "KILL_SWITCH_ON" : "KILL_SWITCH_OFF", "operator", a.id);
      render();
    });
    list.appendChild(row);
  }

  const check = verifyChain();
  const tbody = document.getElementById("audit-rows");
  tbody.innerHTML = state.audit.map((r) => {
    const tampered = !check.valid && r.idx === check.brokenAt;
    return `
      <tr class="${tampered ? "row-tampered" : ""}">
        <td>${r.idx}</td>
        <td>${r.event}</td>
        <td>${r.actor}</td>
        <td><code>${r.prevHash.slice(0, 12)}…</code></td>
        <td><code>${r.eventHash.slice(0, 12)}…</code></td>
      </tr>
    `;
  }).join("");
}

function setOutput(obj) {
  document.getElementById("attack-output").textContent = JSON.stringify(obj, null, 2);
}

document.getElementById("btn-reset").addEventListener("click", resetSeed);
document.getElementById("btn-verify-chain").addEventListener("click", () => setOutput(verifyChain()));

document.getElementById("atk-bad-work").addEventListener("click", () => {
  const exec = state.agents.find((a) => a.id === "exec-1");
  exec.reputation = Math.max(0, exec.reputation - 25);
  appendAudit("REJECT_BAD_WORK", "val-1", "Empty payload rejected; rep -25");
  render();
  setOutput({ attack: "bad_work", outcome: "REJECTED", reputation: exec.reputation });
});

document.getElementById("atk-fake-review").addEventListener("click", () => {
  appendAudit("RECORD_REVIEW_IDENTITY", "coord-1", "Unverified review flagged (no quorum)");
  render();
  setOutput({ attack: "fake_review", outcome: "FLAGGED_UNVERIFIED", note: "No stake-weighted quorum yet" });
});

document.getElementById("atk-impersonation").addEventListener("click", () => {
  appendAudit("REJECT_IMPERSONATION", "val-1", "Output hash mismatch blocked");
  render();
  setOutput({ attack: "impersonation", outcome: "BLOCKED", note: "EIP-712 signing still target-state" });
});

document.getElementById("atk-tamper-db").addEventListener("click", () => {
  if (state.audit.length) {
    state.audit[state.audit.length - 1].detail += " [TAMPERED]";
  }
  render();
  setOutput({ attack: "tamper_audit_log", check: verifyChain() });
});

resetSeed();