(function () {
  "use strict";
  const P = Pipeline, $ = id => document.getElementById(id);
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const money = c => (c < 0 ? "−" : "") + P.dollars(Math.abs(c), false);
  const day = d => new Date(d + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
  const monthName = m => new Date(m + "-01T00:00:00Z").toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
  const KINDS = { all: "All", ask: "Questions", past: "Past answers", model: "Language model", code: "Code", you: "You", out: "Not counted" };
  const WHO = { past: "Settled by your past answers", model: "Settled by the language model", code: "Settled by code", you: "Answered by you", ask: "Question", out: "Not counted" };
  let s = null;

  // ---------- state ----------
  function start(key) {
    document.querySelectorAll(".tabs button").forEach(b => b.setAttribute("aria-pressed", b.dataset.sample === key));
    $("own").hidden = key !== "own";
    if (key === "own") { s = null; $("statement").hidden = $("side").hidden = true; $("file").value = ""; $("month").hidden = true; $("error").textContent = ""; return; }
    const x = SAMPLES[key], history = x.history.map(([date, store, cents, category]) => ({ date, store, cents, category }));
    s = { title: x.title, month: x.month, charges: P.readBankCsv(x.csv).charges, history, earlier: x.earlier, truth: x.truth, model: () => x.reply, summaries: x.summaries, notes: [] };
    begin();
  }

  function begin() {
    Object.assign(s, { answers: {}, filter: "all", selected: null, ...P.chooseRecords(s.charges, s.month) });
    const out = P.categorize(s.counted, s.history, s.model);
    Object.assign(s, { decisions: out.decisions, prompt: out.prompt, replyText: out.reply });
    s.sent = s.counted.filter(c => P.settleWithoutModel(c, s.history) === null).length;
    s.questions = open().length;
    s.selected = (open()[0] || s.counted[0] || {}).line;
    $("statement").hidden = $("side").hidden = false;
    render();
  }

  const byLine = n => s.charges.find(c => c.line === n);
  const decisionFor = n => s.decisions.find(d => d.line === n);
  function kind(n) {
    const d = decisionFor(n);
    if (!d) return "out";
    if (s.answers[n]) return "you";
    return { "past answer": "past", model: "model", code: "code", ask: "ask" }[d.by];
  }
  const category = n => s.answers[n] || (decisionFor(n) || {}).category || "";
  function open() { return s.counted.filter(c => !category(c.line)); }

  function answer(n, cat) {
    const wasOpen = !category(n);
    s.answers[n] = cat;
    if (!s.model) {           // own file: use the new answer for other charges from the same store, like a past answer
      const mine = Object.entries(s.answers).map(([k, c]) => ({ date: byLine(+k).date, store: P.storeKey(byLine(+k).text), cents: byLine(+k).cents, category: c }));
      s.decisions = P.categorize(s.counted, mine, null).decisions;
    }
    if (wasOpen) {
      const left = open();
      s.selected = (left.find(c => s.charges.indexOf(c) > s.charges.indexOf(byLine(n))) || left[0] || { line: n }).line;
    }
    render();
    const row = document.querySelector('.row[aria-current="true"]'), list = $("rows");
    if (row && list.scrollHeight > list.clientHeight) list.scrollTo({ top: row.offsetTop - list.offsetTop - list.clientHeight / 3 });
  }

  // ---------- drawing ----------
  function render() {
    const lines = s.charges.map(c => c.line), count = {};
    lines.forEach(n => (count[kind(n)] = (count[kind(n)] || 0) + 1));
    if (s.filter !== "all" && !count[s.filter]) s.filter = "all";
    $("title").textContent = `${s.title ? s.title.split(",")[0] + ", " : ""}${monthName(s.month)}: ${s.counted.length} charges`;
    $("filters").innerHTML = Object.entries(KINDS).filter(([k]) => k === "all" || count[k]).map(([k, name]) =>
      `<button type="button" data-filter="${k}" aria-pressed="${s.filter === k}" class="by-${k}">${k === "all" ? "" : '<span class="dot"></span>'}${name} ${k === "all" ? lines.length : count[k]}</button>`).join("");
    $("rows").innerHTML = s.charges.filter(c => s.filter === "all" || kind(c.line) === s.filter).map(c => {
      const k = kind(c.line), store = P.storeKey(c.text);
      return `<li><button type="button" class="row" data-line="${c.line}" aria-current="${s.selected === c.line}">
        <span class="date">${day(c.date)}</span><span class="store">${esc(store)}<span class="raw">${esc(c.text)}</span></span>
        <span class="tag by-${k}"><span class="dot"></span>${esc(k === "out" ? "not counted" : category(c.line) || "question")}</span>
        <span class="amount${c.cents > 0 ? " plus" : ""}">${c.cents > 0 ? "+" : ""}${money(c.cents)}</span></button></li>`;
    }).join("");
    drawCharge();
    drawTotals();
    $("saw").hidden = !s.model;
    if (s.model) $("saw-body").innerHTML = `<p>${s.sent} of ${s.counted.length} charges were sent, without dates and long numbers. This is the whole prompt.</p><pre>${esc(s.prompt)}</pre><p>And this is the whole reply.</p><pre>${esc(s.replyText)}</pre>`;
  }

  function drawCharge() {
    const c = byLine(s.selected), left = open();
    if (!c) { $("ask").innerHTML = ""; return; }
    const k = kind(c.line), d = decisionFor(c.line), store = P.storeKey(c.text), now = category(c.line);
    const past = s.history.filter(p => p.store === store).sort((a, b) => (a.date < b.date ? 1 : -1)).slice(0, 8);
    let why = k === "out" ? `This row is ${(s.leftOut.find(([x]) => x.line === c.line) || [])[1]}, so it is not in the totals.`
      : k === "you" ? "You picked this category. It will be a past answer next month." : d.reason[0].toUpperCase() + d.reason.slice(1) + ".";
    const number = s.questions - left.length + 1;
    $("ask").innerHTML = `
      <div class="kicker"><span><span class="dot by-${k}" style="background:var(--c)"></span>${k === "ask" ? `Question ${number} of ${s.questions}` : WHO[k]}</span><span>${day(c.date)}</span></div>
      <h2><span>${esc(store)}</span><span class="${c.cents > 0 ? "plus" : ""}">${c.cents > 0 ? "+" : ""}${money(c.cents)}</span></h2>
      <p class="raw">${esc(c.text)}</p>
      <p class="why by-${k}">${esc(why)}</p>
      ${past.length ? `<div><p class="label">Your answers for this store before</p><ul class="past">${past.map(p => `<li>${money(Math.abs(p.cents))} ${esc(p.category)}</li>`).join("")}</ul></div>` : ""}
      ${k === "out" ? "" : `<div><p class="label">${k === "ask" ? "What was it?" + (d.suggestion ? " The model's guess has the orange border." : "") : "Wrong? Pick another category."}</p>
      <div class="choices">${P.CATEGORIES.map(x => `<button type="button" data-pick="${esc(x)}" class="${x === now ? "chosen" : k === "ask" && x === d.suggestion ? "guess" : ""}">${esc(x)}</button>`).join("")}</div></div>`}
      ${left.length ? "" : `<p class="done">Every charge is sorted.</p>`}
      <div class="actions">${k !== "ask" && left.length ? `<button type="button" class="link" data-do="next">Go to the next question</button>` : ""}
      ${s.truth && left.length ? `<button type="button" class="link" data-do="fill">Fill in ${Object.keys(s.answers).length ? `the right answers for the other ${left.length}` : `all ${left.length} right answers`}</button>` : ""}
      ${Object.keys(s.answers).length ? `<button type="button" class="link" data-do="reset">Start over</button>` : ""}</div>`;
  }

  function drawTotals() {
    const r = P.analyze({ charges: s.charges, month: s.month, decisions: s.decisions, answers: s.answers, earlier: s.earlier || [] }), t = r.totals;
    const top = Math.max(1, ...t.byCategory.map(([, v]) => v)), saved = (s.summaries || []).find(x => x.data === r.data), bills = Object.entries(r.bills);
    $("totals").innerHTML = `
      <div class="big"><div><span>Spent in ${monthName(s.month).split(" ")[0]}</span><strong>${money(t.spending)}</strong></div>
      <div class="small"><span>Earned</span><strong>${money(t.income)}</strong></div>
      ${r.questions ? `<div class="small"><span>Not sorted yet</span><strong>${money(t.notSorted)}</strong></div>` : ""}</div>
      <div class="bars">${t.byCategory.map(([c, v]) => `<span>${esc(c)}</span><i style="width:${Math.max(0, (100 * v) / top)}%"></i><b>${money(v)}</b>`).join("")}</div>
      ${bills.length ? `<div><p class="label">Possible monthly bills</p><ul class="past">${bills.map(([b, v]) => `<li>${esc(b)} ${money(v)}</li>`).join("")}</ul></div>` : ""}
      <div><p class="label">Summary, written by ${saved ? "the language model and checked by code" : "code"}</p><p class="summary">${esc(saved ? saved.text : P.plainSummary(monthName(s.month), r))}</p></div>
      ${s.notes.map(n => `<p class="label">${esc(n)}</p>`).join("")}`;
  }

  // ---------- own file ----------
  async function openFile() {
    const f = $("file").files[0];
    $("error").textContent = "";
    if (!f) return;
    try {
      const { charges, notes } = P.readBankCsv(await f.text()), months = [...new Set(charges.map(c => c.month))].sort().reverse();
      $("month").innerHTML = months.map(m => `<option value="${m}">${monthName(m)}</option>`).join("");
      $("month").hidden = months.length < 2;
      $("month").onchange = () => { s = { title: "", month: $("month").value, charges, history: [], earlier: [], truth: null, model: null, notes }; begin(); };
      $("month").onchange();
    } catch (e) { $("error").textContent = e.message; $("statement").hidden = $("side").hidden = true; }
  }

  document.addEventListener("click", e => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.sample) start(b.dataset.sample);
    else if (b.dataset.filter) { s.filter = b.dataset.filter; render(); }
    else if (b.dataset.line) { s.selected = +b.dataset.line; render(); }
    else if (b.dataset.pick) answer(s.selected, b.dataset.pick);
    else if (b.dataset.do === "next") { s.selected = open()[0].line; render(); }
    else if (b.dataset.do === "fill") { open().forEach(c => (s.answers[c.line] = s.truth[c.line])); render(); }
    else if (b.dataset.do === "reset") begin();
  });
  $("file").addEventListener("change", openFile);
  start("a");
})();
