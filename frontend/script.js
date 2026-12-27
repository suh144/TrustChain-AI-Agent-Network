const initialAgents = () => [
  {
    agent_id: "coord-1",
    role: "Coordinator",
    owner: "demo-org",
    capabilities: ["route", "audit"],
    reputation: 100,
    paused: false,
  },
  {
    agent_id: "exec-1",
    role: "Executor",
    owner: "alice-sim",
    capabilities: ["summarize", "draft"],
    reputation: 100,
    paused: false,
  },
  {
    agent_id: "val-1",
    role: "Validator",
    owner: "bob-sim",
    capabilities: ["verify_hash", "quality_check"],
    reputation: 100,
    paused: false,
  },
];

let agents = initialAgents();
let trace = [];

const agentsGrid = document.getElementById("agents-grid");
const attacksBody = document.getElementById("attacks-body");
const traceLog = document.getElementById("trace-log");
const networkStatus = document.getElementById("network-status");

function logEvent(event_type, detail) {
  trace.unshift({
    ts: new Date().toISOString(),
    event_type,
    detail,
  });
  traceLog.textContent = JSON.stringify(trace, null, 2);
}

function renderAgents(highlightId = null) {
  const exec = agents.find((a) => a.agent_id === "exec-1");
  if (exec?.paused) {
    networkStatus.textContent = "EXEC-1 PAUSED";
    networkStatus.className = "badge badge-warn";
  } else {
    networkStatus.textContent = "ACTIVE";
    networkStatus.className = "badge badge-ok";
  }

  agentsGrid.innerHTML = agents
    .map((a) => {
      const statusBadge = a.paused
        ? `<span class="badge badge-warn">PAUSED</span>`
        : `<span class="badge badge-ok">ACTIVE</span>`;
      const borderStyle = a.agent_id === highlightId ? "border-color: #38bdf8;" : "";
      return `
        <article class="card" style="${borderStyle}">
          <div class="card-top">
            <strong>${a.agent_id}</strong>
            ${statusBadge}
          </div>
          <div class="muted">${a.role} · owner: ${a.owner}</div>
          <p>Capabilities: <code>${a.capabilities.join(", ")}</code></p>
          <p>Reputation: <strong>${a.reputation}</strong></p>
        </article>
      `;
    })
    .join("");
}

function adjustRep(agentId, delta) {
  const target = agents.find((a) => a.agent_id === agentId);
  if (!target) return 0;
  target.reputation = Math.max(0, target.reputation + delta);
  return target.reputation;
}

document.getElementById("btn-discover").addEventListener("click", () => {
  const matches = agents.filter((a) => !a.paused && a.capabilities.includes("draft"));
  const chosen = matches[0] || null;
  renderAgents(chosen?.agent_id || null);
  logEvent("discover", { required_capability: "draft", selected: chosen?.agent_id || null });
});

document.getElementById("btn-task").addEventListener("click", () => {
  const exec = agents.find((a) => a.agent_id === "exec-1");
  if (!exec || exec.paused) {
    logEvent("task_blocked", { task_id: "demo-1", reason: "Executor paused by human kill-switch" });
    return;
  }
  const rep = adjustRep("exec-1", 10);
  renderAgents("exec-1");
  logEvent("task_completed", {
    task_id: "demo-1",
    pipeline: ["coord-1", "exec-1", "val-1"],
    approved: true,
    exec_rep: rep,
  });
});

document.getElementById("btn-kill").addEventListener("click", () => {
  const exec = agents.find((a) => a.agent_id === "exec-1");
  if (!exec) return;
  exec.paused = !exec.paused;
  renderAgents("exec-1");
  logEvent("kill_switch", { agent_id: "exec-1", paused: exec.paused });
});

document.getElementById("btn-attacks").addEventListener("click", () => {
  const impRep = adjustRep("exec-1", -25);
  const fakeRep = adjustRep("exec-1", 0);
  const badRep = adjustRep("exec-1", -25);

  const rows = [
    {
      attack: "impersonation",
      blocked: true,
      reason: "Hash mismatch",
      exec_rep: impRep,
      gap: "No EIP-712 signature check yet",
    },
    {
      attack: "fake_reviews",
      blocked: false,
      reason: "Sybil accounts registered; quorum/stake weighting not enforced",
      exec_rep: fakeRep,
      gap: "Honest failure: needs stake-weighted quorum",
    },
    {
      attack: "bad_work",
      blocked: true,
      reason: "Empty output",
      exec_rep: badRep,
      gap: "Syntax/non-empty only; no semantic rubric",
    },
  ];

  attacksBody.innerHTML = rows
    .map((r) => {
      const badge = r.blocked
        ? `<span class="badge badge-ok">BLOCKED</span>`
        : `<span class="badge badge-bad">GAP / UNGUARDED</span>`;
      return `
        <tr>
          <td><code>${r.attack}</code></td>
          <td>${badge}</td>
          <td>${r.reason}</td>
          <td>${r.exec_rep}</td>
          <td class="muted">${r.gap}</td>
        </tr>
      `;
    })
    .join("");

  renderAgents("exec-1");
  logEvent("attack_suite", rows);
});

document.getElementById("btn-reset").addEventListener("click", () => {
  agents = initialAgents();
  trace = [];
  attacksBody.innerHTML = `<tr><td colspan="5" class="muted">Click "Run 3 Attacks" to execute the suite.</td></tr>`;
  renderAgents();
  traceLog.textContent = "[]";
});

renderAgents();
