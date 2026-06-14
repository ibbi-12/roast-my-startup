const API_BASE = "http://localhost:8000";

const pitchInput = document.getElementById("pitch-input");
const charCountEl = document.getElementById("char-count");
const roastBtn = document.getElementById("roast-btn");
const btnText = document.getElementById("btn-text");
const statusLine = document.getElementById("status-line");
const statusText = document.getElementById("status-text");

// Cmd/Ctrl+Enter to submit
pitchInput.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key === "Enter") startRoast();
});

pitchInput.addEventListener("input", () => {
  charCountEl.textContent = pitchInput.value.length;
});

const AGENT_NODES = ["vc_agent", "cto_agent", "customer_agent", "competitor_agent"];

const KEY_MAP = {
  vc_agent: "vc_roast",
  cto_agent: "cto_roast",
  customer_agent: "customer_roast",
  competitor_agent: "competitor_roast",
};

const STATUS_MAP = {
  parse_pitch:      "PARSING PITCH...",
  vc_agent:         "VC AGENT REVIEWING BUSINESS MODEL...",
  cto_agent:        "CTO AGENT ASSESSING TECHNICAL FEASIBILITY...",
  customer_agent:   "CUSTOMER AGENT QUESTIONING VALUE PROP...",
  competitor_agent: "COMPETITOR ANALYST SEARCHING THE MARKET...",
  rebuttal_round:   "AGENTS ARE ARGUING WITH EACH OTHER...",
  judge:            "JUDGE WRITING FINAL VERDICT...",
};

function getSeverity() {
  return document.querySelector('input[name="severity"]:checked')?.value ?? "medium";
}

// ── Error banner ──────────────────────────────────
function showError(msg) {
  document.getElementById("error-text").textContent = msg;
  document.getElementById("error-banner").classList.remove("hidden");
}

function dismissError() {
  document.getElementById("error-banner").classList.add("hidden");
}

// ── Status line ───────────────────────────────────
function setStatus(msg) {
  statusText.textContent = msg;
  statusLine.classList.remove("hidden");
}

function hideStatus() {
  statusLine.classList.add("hidden");
}

// ── Card state management ─────────────────────────
function revealAllCards() {
  document.getElementById("roast-section").classList.remove("hidden");
  AGENT_NODES.forEach((id, i) => {
    const card = document.getElementById(`card-${id}`);
    setTimeout(() => {
      card.classList.add("revealed");
      card.dataset.state = "waiting";
    }, i * 80);
  });
}

function setCardActive(nodeId) {
  const card = document.getElementById(`card-${nodeId}`);
  if (!card) return;
  card.dataset.state = "active";
  const badge = document.getElementById(`badge-${nodeId}`);
  if (badge) badge.className = "card-badge spinning";
}

function setCardDone(nodeId, text) {
  const card = document.getElementById(`card-${nodeId}`);
  if (!card) return;
  card.dataset.state = "done";

  const badge = document.getElementById(`badge-${nodeId}`);
  if (badge) badge.className = "card-badge done";

  const body = document.getElementById(`body-${nodeId}`);
  if (body) {
    body.innerHTML = `<div class="card-text">${escapeHtml(text)}</div>`;
  }
}

// ── Rebuttals ─────────────────────────────────────
function renderRebuttals(rebuttals) {
  const section = document.getElementById("rebuttal-section");
  const list = document.getElementById("rebuttal-list");
  list.innerHTML = "";
  rebuttals.forEach((r) => {
    const item = document.createElement("div");
    item.className = "rebuttal-item";
    item.innerHTML = `
      <div class="rebuttal-meta">
        <span class="from">${escapeHtml(r.agent)}</span>
        <span class="arrow">→</span>
        <span class="to">${escapeHtml(r.target)}</span>
      </div>
      <div class="rebuttal-text">${escapeHtml(r.rebuttal)}</div>
    `;
    list.appendChild(item);
  });
  section.classList.remove("hidden");
  section.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

// ── Memo ──────────────────────────────────────────
function renderMemo(memo, score) {
  const section = document.getElementById("memo-section");
  const content = document.getElementById("memo-content");
  const scoreEl = document.getElementById("score-display");

  // Convert "## Heading" lines into styled spans
  const html = memo
    .split("\n")
    .map((line) => {
      if (line.startsWith("## ")) {
        return `<span class="memo-heading">${escapeHtml(line.slice(3))}</span>`;
      }
      return escapeHtml(line);
    })
    .join("\n");

  content.innerHTML = html;
  section.classList.remove("hidden");

  // Score color tier
  const numScore = parseFloat(score) || 0;
  const tier = numScore <= 3 ? "score-low" : numScore <= 6 ? "score-mid" : "score-high";
  scoreEl.className = `score-display ${tier}`;

  // Count-up animation
  animateScore(scoreEl, numScore);

  document.getElementById("reset-row").classList.remove("hidden");
  section.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

function animateScore(el, target) {
  const duration = 1200;
  const start = performance.now();
  const tick = (now) => {
    const t = Math.min((now - start) / duration, 1);
    const eased = 1 - Math.pow(1 - t, 3);
    el.textContent = (eased * target).toFixed(1);
    if (t < 1) requestAnimationFrame(tick);
    else el.textContent = target % 1 === 0 ? target.toFixed(0) : target.toFixed(1);
  };
  requestAnimationFrame(tick);
}

// ── Main flow ─────────────────────────────────────
async function startRoast() {
  const pitch = pitchInput.value.trim();
  if (!pitch) { pitchInput.focus(); return; }

  dismissError();
  roastBtn.disabled = true;
  btnText.textContent = "ROASTING...";

  setStatus("CONNECTING TO BACKEND...");

  const severity = getSeverity();
  const url = `${API_BASE}/roast/stream?pitch=${encodeURIComponent(pitch)}&severity=${severity}`;

  let source;
  try {
    source = new EventSource(url);
  } catch {
    showError("Could not connect to the backend. Is it running on port 8000?");
    resetBtn();
    return;
  }

  // Track which agent is up next
  const agentQueue = [...AGENT_NODES];

  source.onmessage = (event) => {
    let payload;
    try { payload = JSON.parse(event.data); } catch { return; }
    const { node, data } = payload;

    if (node === "done") {
      source.close();
      hideStatus();
      resetBtn();
      return;
    }

    setStatus(STATUS_MAP[node] ?? "Working...");

    if (node === "parse_pitch") {
      revealAllCards();
      // Mark first agent active
      if (agentQueue.length) setCardActive(agentQueue[0]);
      return;
    }

    if (AGENT_NODES.includes(node)) {
      const text = data[KEY_MAP[node]];
      if (text) setCardDone(node, text);

      // Advance active state to next card
      agentQueue.shift();
      if (agentQueue.length) setCardActive(agentQueue[0]);
      return;
    }

    if (node === "rebuttal_round" && data.rebuttals) {
      renderRebuttals(data.rebuttals);
      return;
    }

    if (node === "judge" && data.investment_memo) {
      renderMemo(data.investment_memo, data.final_score ?? 0);
    }
  };

  source.onerror = () => {
    source.close();
    hideStatus();
    resetBtn();
    showError("Stream interrupted. Check that the backend is running on port 8000.");
  };
}

function resetBtn() {
  roastBtn.disabled = false;
  btnText.textContent = "ROAST ME";
}

// ── Reset ─────────────────────────────────────────
function resetUI() {
  pitchInput.value = "";
  charCountEl.textContent = "0";
  dismissError();
  hideStatus();
  resetBtn();

  AGENT_NODES.forEach((id) => {
    const card = document.getElementById(`card-${id}`);
    if (card) {
      card.classList.remove("revealed");
      card.dataset.state = "waiting";
    }
    const badge = document.getElementById(`badge-${id}`);
    if (badge) badge.className = "card-badge";
    const body = document.getElementById(`body-${id}`);
    if (body) body.innerHTML = `
      <div class="skeleton-wrap">
        <div class="skeleton-line" style="width:85%"></div>
        <div class="skeleton-line" style="width:70%"></div>
        <div class="skeleton-line" style="width:90%"></div>
        <div class="skeleton-line" style="width:65%"></div>
      </div>`;
  });

  document.getElementById("roast-section").classList.add("hidden");
  document.getElementById("rebuttal-section").classList.add("hidden");
  document.getElementById("rebuttal-list").innerHTML = "";
  document.getElementById("memo-section").classList.add("hidden");
  document.getElementById("memo-content").innerHTML = "";
  document.getElementById("score-display").textContent = "—";
  document.getElementById("score-display").className = "score-display";
  document.getElementById("reset-row").classList.add("hidden");

  window.scrollTo({ top: 0, behavior: "smooth" });
  pitchInput.focus();
}

// ── Util ──────────────────────────────────────────
function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
