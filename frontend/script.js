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
  audit: [],
  lastAttack: null,
  lastTx: "sim-seed-0001",
  pipeline: [
    { stage: "1. Submit", status: "idle", detail: "Awaiting task" },
    { stage: "2. Discover", status: "idle", detail: "coord-1, exec-1, val-1" },
    { stage: "3. Execute", status: "idle", detail: "Pending" },
    { stage: "4. Validate", status: "idle", detail: "Pending" },
    { stage: "5. Result", status: "idle", detail: "Pending" }
  ]
});

let state = seedState();
let selectedRowIdx = null;

function nowTime() {
  return new Date().toLocaleTimeString([], { hour12: false });
}

function appendAudit(event, actor, detail) {
  const prevHash = state.audit.length ? state.audit[state.audit.length - 1].eventHash : GENESIS;
  const idx = state.audit.length + 1;
  const time = nowTime();
  const payload = `${idx}|${time}|${event}|${actor}|${detail}|${prevHash}`;
  state.audit.push({
    idx,
    time,
    event,
    actor,
    detail,
    prevHash,
    eventHash: sha256Hex(payload)
  });
  state.lastTx = `0x${state.audit[state.audit.length - 1].eventHash.slice(0, 10)}`;
}

function resetSeed() {
  state = seedState();
  selectedRowIdx = null;
  appendAudit("SEED_INIT", "system", "Initialized synthetic EA trust state");
  state.lastAttack = null;
  render();
  setOutput({ status: "seeded", auditCount: state.audit.length, note: "Simulated mirror reset" });
}

function verifyChain() {
  let prev = GENESIS;
  const rowStatuses = new Map();
  for (const row of state.audit) {
    if (row.prevHash !== prev) {
      rowStatuses.set(row.idx, "BROKEN_PREV");
      return {
        valid: false,
        count: state.audit.length,
        brokenAt: row.idx,
        reason: "prev_hash mismatch",
        rowStatuses
      };
    }
    const expected = sha256Hex(`${row.idx}|${row.time}|${row.event}|${row.actor}|${row.detail}|${row.prevHash}`);
    if (row.eventHash !== expected) {
      rowStatuses.set(row.idx, "TAMPERED");
      return {
        valid: false,
        count: state.audit.length,
        brokenAt: row.idx,
        reason: "event_hash mismatch",
        rowStatuses
      };
    }
    rowStatuses.set(row.idx, "OK");
    prev = row.eventHash;
  }
  return { valid: true, count: state.audit.length, rowStatuses };
}

function renderAttackSummary() {
  const el = document.getElementById("attack-summary");
  if (!state.lastAttack) {
    el.innerHTML = `<div class="muted">No attack executed yet.</div>`;
    return;
  }
  const a = state.lastAttack;
  el.innerHTML = `
    <div><strong>Type:</strong> ${a.type}</div>
    <div><strong>Actor:</strong> ${a.actor}</div>
    <div><strong>Result:</strong> ${a.result}</div>
    <div><strong>Rep Impact:</strong> ${a.repImpact}</div>
    <div><strong>Audit Event:</strong> <code>${a.auditEvent}</code></div>
  `;
}

function renderPipeline() {
  const el = document.getElementById("task-pipeline");
  el.innerHTML = state.pipeline.map((p) => `
    <div class="pipe-step pipe-${p.status}">
      <strong>${p.stage}</strong>
      <span>${p.detail}</span>
    </div>
  `).join("");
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
      appendAudit(a.paused ? "KILL_SWITCH_ON" : "KILL_SWITCH_OFF", "operator", `${a.id} toggled`);
      render();
    });
    list.appendChild(row);
  }

  renderAttackSummary();
  renderPipeline();

  document.getElementById("sim-tx").textContent = state.lastTx;
  document.getElementById("sim-agents").textContent = state.agents.map((a) => `${a.id}(${a.paused ? "PAUSED" : a.reputation})`).join(", ");

  const check = verifyChain();
  document.getElementById("audit-meta").textContent = `${state.audit.length} rows · chain ${check.valid ? "VALID" : `BROKEN @ #${check.brokenAt}`}`;

  const tbody = document.getElementById("audit-rows");
  tbody.innerHTML = state.audit.map((r) => {
    const status = check.rowStatuses.get(r.idx) || (check.valid ? "OK" : "UNVERIFIED");
    const tampered = status !== "OK";
    return `
      <tr class="${tampered ? "row-tampered" : ""}">
        <td>${r.idx}</td>
        <td>${r.time}</td>
        <td>${r.event}</td>
        <td>${r.actor}</td>
        <td><span class="${tampered ? "badge-paused" : "badge-ok"}">${status}</span></td>
        <td><code>${r.prevHash.slice(0, 12)}…</code></td>
        <td><code>${r.eventHash.slice(0, 12)}…</code></td>
        <td><button type="button" class="ghost inspect-btn" data-idx="${r.idx}">Inspect</button></td>
      </tr>
    `;
  }).join("");

  tbody.querySelectorAll(".inspect-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      selectedRowIdx = Number(btn.dataset.idx);
      renderInspector();
    });
  });

  renderInspector();
}

function renderInspector() {
  const inspector = document.getElementById("hash-inspector");
  const row = state.audit.find((r) => r.idx === selectedRowIdx);
  if (!row) {
    inspector.textContent = 'Click "Inspect" on any row to view full hashes and payload details.';
    return;
  }
  inspector.textContent = JSON.stringify({
    idx: row.idx,
    time: row.time,
    event: row.event,
    actor: row.actor,
    detail: row.detail,
    prevHash: row.prevHash,
    eventHash: row.eventHash
  }, null, 2);
}

function setOutput(obj) {
  document.getElementById("attack-output").textContent = JSON.stringify(obj, null, 2);
}

document.getElementById("btn-reset").addEventListener("click", resetSeed);
document.getElementById("btn-verify-chain").addEventListener("click", () => {
  const check = verifyChain();
  const payload = {
    valid: check.valid,
    count: check.count,
    scope: "all_rows_in_audit_log",
    ...(check.valid ? {} : { brokenAt: check.brokenAt, reason: check.reason })
  };
  setOutput(payload);
});

document.getElementById("btn-run-task").addEventListener("click", () => {
  const prompt = (document.getElementById("task-input").value || "Security triage").trim();
  const coord = state.agents.find((a) => a.id === "coord-1");
  const exec = state.agents.find((a) => a.id === "exec-1");
  const val = state.agents.find((a) => a.id === "val-1");

  if (coord.paused || exec.paused || val.paused) {
    state.pipeline = [
      { stage: "1. Submit", status: "ok", detail: prompt },
      { stage: "2. Discover", status: "warn", detail: "Kill-switch active on >=1 agent" },
      { stage: "3. Execute", status: "bad", detail: "Blocked by governance" },
      { stage: "4. Validate", status: "bad", detail: "Skipped" },
      { stage: "5. Result", status: "bad", detail: "HALTED" }
    ];
    appendAudit("TASK_BLOCKED_PAUSED", "coord-1", `Blocked "${prompt}" due to active kill-switch`);
    render();
    setOutput({ task: prompt, outcome: "BLOCKED_BY_KILL_SWITCH" });
    return;
  }

  state.pipeline = [
    { stage: "1. Submit", status: "ok", detail: prompt },
    { stage: "2. Discover", status: "ok", detail: "3 active agents matched" },
    { stage: "3. Execute", status: "ok", detail: "exec-1 drafted triage report" },
    { stage: "4. Validate", status: "ok", detail: "val-1 verified payload hash" },
    { stage: "5. Result", status: "ok", detail: "Consensus approved" }
  ];
  appendAudit("TASK_COMPLETED", "coord-1", `3-agent run passed: ${prompt}`);
  render();
  setOutput({ task: prompt, outcome: "APPROVED", participants: ["coord-1", "exec-1", "val-1"] });
});

document.getElementById("atk-bad-work").addEventListener("click", () => {
  const exec = state.agents.find((a) => a.id === "exec-1");
  const before = exec.reputation;
  exec.reputation = Math.max(0, exec.reputation - 25);
  appendAudit("REJECT_BAD_WORK", "val-1", `Empty payload rejected; rep ${before} -> ${exec.reputation}`);
  state.lastAttack = {
    type: "Bad Work",
    actor: "exec-1 (detected by val-1)",
    result: "REJECTED",
    repImpact: `${before} -> ${exec.reputation} (-25)`,
    auditEvent: "REJECT_BAD_WORK"
  };
  render();
  setOutput({ attack: "bad_work", outcome: "REJECTED", reputation: exec.reputation, auditCount: state.audit.length });
});

document.getElementById("atk-fake-review").addEventListener("click", () => {
  appendAudit("RECORD_REVIEW_IDENTITY", "coord-1", "Unverified review flagged (no quorum)");
  state.lastAttack = {
    type: "Fake Review",
    actor: "unverified-reviewer",
    result: "FLAGGED_UNVERIFIED",
    repImpact: "0 (no stake-weighted quorum)",
    auditEvent: "RECORD_REVIEW_IDENTITY"
  };
  render();
  setOutput({ attack: "fake_review", outcome: "FLAGGED_UNVERIFIED", auditCount: state.audit.length });
});

document.getElementById("atk-impersonation").addEventListener("click", () => {
  appendAudit("REJECT_IMPERSONATION", "val-1", "Output hash mismatch blocked");
  state.lastAttack = {
    type: "Impersonation",
    actor: "spoofed-exec",
    result: "BLOCKED",
    repImpact: "0 (EIP-712 target-state)",
    auditEvent: "REJECT_IMPERSONATION"
  };
  render();
  setOutput({ attack: "impersonation", outcome: "BLOCKED", auditCount: state.audit.length });
});

document.getElementById("atk-tamper-db").addEventListener("click", () => {
  if (state.audit.length) {
    const target = state.audit[state.audit.length - 1];
    target.detail += " [TAMPERED]";
    selectedRowIdx = target.idx;
  }
  const check = verifyChain();
  state.lastAttack = {
    type: "Tamper Audit Log",
    actor: "external-modifier",
    result: check.valid ? "UNDETECTED" : `DETECTED @ #${check.brokenAt}`,
    repImpact: "Chain integrity flagged",
    auditEvent: "verifyChain()"
  };
  render();
  setOutput({ attack: "tamper_audit_log", check: { valid: check.valid, count: check.count, brokenAt: check.brokenAt, reason: check.reason } });
});

resetSeed();