(function () {
  "use strict";
  const P = Pipeline, $ = id => document.getElementById(id), KEY = "spending-analyzer-book", M = Plan.money, name = Plan.niceName;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const asDate = d => new Date(d + "T00:00:00Z"), fmt = (d, o) => asDate(d).toLocaleDateString("en-US", { ...o, timeZone: "UTC" });
  const day = d => fmt(d, { month: "short", day: "numeric" }), long = d => fmt(d, { month: "long", day: "numeric" }), monthName = m => fmt(m + "-01", { month: "long" }), short = m => fmt(m + "-01", { month: "short" });
  const whole = c => M(Math.round(c / 100) * 100).replace(/\.00$/, ""), plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
  const ICONS = {
    Groceries: "M3 4h2l2.4 11h10.2L20 7H6M9 20h.01M17 20h.01", Dining: "M7 3v7a2 2 0 0 0 2 2v9M11 3v7a2 2 0 0 1-2 2M9 3v6M17 21v-7M17 14c-2 0-3-2-3-5s1-6 3-6z", Transport: "M5 17h14M6 17V7a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v10M6 12h12M8 20v-3M16 20v-3",
    Subscriptions: "M4 12a8 8 0 0 1 14-5l2 2M20 4v5h-5M20 12a8 8 0 0 1-14 5l-2-2M4 20v-5h5", "Rent & Utilities": "M4 11l8-7 8 7M6 10v10h12V10M10 20v-6h4v6", Shopping: "M5 8h14l1 12H4zM9 8a3 3 0 0 1 6 0", Health: "M12 20S4 15 4 9a4 4 0 0 1 8-1 4 4 0 0 1 8 1c0 6-8 11-8 11z",
    Entertainment: "M4 8h16v3a2 2 0 0 0 0 4v3H4v-3a2 2 0 0 0 0-4zM10 8v10", Fees: "M12 4l9 16H3zM12 10v4M12 17h.01", Income: "M12 4v14M6 12l6 6 6-6", Transfers: "M4 8h15l-4-4M20 16H5l4 4", Other: "M6 12h.01M12 12h.01M18 12h.01", ask: "M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17.5h.01",
    home: "M4 11l8-7 8 7M6 10v10h12V10", list: "M8 6h12M8 12h12M8 18h12M4 6h.01M4 12h.01M4 18h.01", budget: "M4 20V10M10 20V4M16 20v-8M21 20H3", bills: "M5 5h14v15H5zM5 10h14M9 3v4M15 3v4", chat: "M4 5h16v11H9l-5 4z", files: "M5 3h9l5 5v13H5zM14 3v5h5" };
  const icon = k => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${ICONS[k] || ICONS.Other}"/></svg>`;
  const LOGO = `<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#0b6e4f"/><path d="M9 21v-5M16 21V10M23 21v-8" stroke="#fff" stroke-width="3.4" stroke-linecap="round"/></svg>`;
  const TABS = [["home", "Home", "home"], ["charges", "Charges", "list"], ["budget", "Budget", "budget"], ["bills", "Bills", "bills"], ["ask", "Ask", "chat"], ["files", "My files", "files"]];

  // ---------- state ----------
  let who = null, book = null, v = null, tab = "home", ui = {};
  const saved = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch (e) { return null; } };
  function save() { if (who === "own") try { localStorage.setItem(KEY, JSON.stringify(book)); } catch (e) { toast("Your browser did not let us save. Please download your data on the My files page."); } }
  function load(k) {
    who = k; ui = { asked: [], month: "", cat: "", find: "", edit: null, setup: {}, skip: [] };
    book = k === "own" ? saved() || Book.empty() : JSON.parse(JSON.stringify(EXAMPLES[k].book));
    update();
    go(k === "own" && !v.charges.length ? "files" : "home");
  }
  function update() { v = Book.open(book); save(); }
  function go(t) { tab = t; render(); window.scrollTo(0, 0); }
  let timer;
  function toast(t) { $("toast").textContent = t; $("toast").classList.add("on"); clearTimeout(timer); timer = setTimeout(() => $("toast").classList.remove("on"), 4200); }
  const set = (k, x) => { book.settings = { ...book.settings, [k]: x }; update(); };
  const cents = s => { const n = parseFloat(String(s).replace(/[$,\s]/g, "")); return isFinite(n) ? Math.round(n * 100) : null; };
  const inBox = c => (c === null || c === undefined ? "" : (c / 100).toFixed(c % 100 ? 2 : 0));

  // ---------- parts ----------
  function row(c, editable) {
    const k = c.category || "ask";
    return `<${editable ? `button type="button" class="charge" data-edit="${esc(c.id)}" aria-expanded="${ui.edit === c.id}"` : 'div class="charge"'}><span class="icon${c.category === "Income" ? " in" : c.category ? "" : " warn"}">${icon(k)}</span>
      <span class="grow" style="flex:1;min-width:0"><span class="name">${esc(name(c.store))}</span><span class="small soft">${editable ? "" : day(c.date) + " · "}${c.category ? esc(c.category) : "Needs your answer"}</span></span>
      <span class="amount${c.cents > 0 ? " plus" : ""}">${c.cents > 0 ? "+" : ""}${M(Math.abs(c.cents))}</span></${editable ? "button" : "div"}>`;
  }
  const chips = (id, on) => `<div class="chips">${P.CATEGORIES.map(c => `<button type="button" class="chip" data-pick="${esc(c)}" data-id="${esc(id)}" aria-pressed="${c === on}">${esc(c)}</button>`).join("")}</div>`;
  const bar = (part, all) => `<div class="bar${part > all ? " over" : ""}"><i style="width:${all > 0 ? Math.max(0, Math.min(100, (100 * part) / all)) : part > 0 ? 100 : 0}%"></i></div>`;

  function monthsInOut() {
    const rows = Plan.ownTransfers(v.rows), months = [...new Set(rows.map(r => r.date.slice(0, 7)))].slice(-6);
    return months.map(m => {
      const r = rows.filter(x => x.date.startsWith(m)), add = f => r.filter(f).reduce((t, x) => t + x.cents, 0);
      return { m, pay: add(x => x.category === "Income"), other: add(x => x.category === "Transfers" && x.cents > 0), out: -add(x => x.category === "" || P.SPENDING.includes(x.category)) };
    });
  }
  function chartInOut(list) {
    const W = 460, H = 210, base = 178, top = Math.max(1, ...list.flatMap(x => [x.pay + x.other, x.out])), w = W / list.length, b = Math.min(30, w / 3.2), y = c => Math.max(0, ((base - 22) * c) / top);
    const bar = (x, c, color) => `<path d="M${x} ${base}v${-Math.max(0, y(c) - 4)}q0 -4 4 -4h${b - 8}q4 0 4 4v${Math.max(0, y(c) - 4)}z" fill="${color}"/>`;
    return `<div class="chart" data-chart="months"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Money in and money out for each month">${list.map((x, i) => {
      const mid = w * i + w / 2, a = x.pay + x.other;
      return `<g>${bar(mid - b - 1, a, "#0b6e4f")}${bar(mid + 1, x.out, "#2f6fde")}<text x="${mid}" y="${base + 20}" text-anchor="middle">${short(x.m)}</text>
        <rect x="${w * i}" y="0" width="${w}" height="${H}" fill="transparent" data-tip="${esc(`<b>${monthName(x.m)}</b><br>In ${M(a)}<br>Out ${M(x.out)}`)}" data-x="${(100 * mid) / W}" data-y="${(100 * (base - Math.max(y(a), y(x.out)))) / H}"/></g>`;
    }).join("")}<line x1="0" x2="${W}" y1="${base}" y2="${base}" stroke="#c8cfd6"/></svg></div><div class="legend"><span><i style="background:#0b6e4f"></i>Money in</span><span><i style="background:#2f6fde"></i>Money out</span></div>`;
  }
  function chartForecast(f) {
    const small = innerWidth < 860, W = small ? 360 : 720, H = small ? 220 : 250, L = 56, R = 14, T = 18, B = 30, n = f.usual.length - 1, lo = Math.min(0, ...f.usual), hi = Math.max(100, ...f.usual), x = i => L + ((W - L - R) * i) / n, y = c => T + ((H - T - B) * (hi - c)) / (hi - lo);
    const d = i => Plan.plusDays(v.today, i), low = Plan.daysBetween(v.today, f.low_usual[0]), step = [10000, 20000, 25000, 50000, 100000, 200000, 500000].find(s => (hi - lo) / s <= 5) || 1000000, ticks = [];
    for (let c = Math.ceil(lo / step) * step; c <= hi; c += step) ticks.push(c);
    const line = f.usual.map((c, i) => `${i ? "H" + x(i) + "V" : "M" + x(0) + " "}${y(c)}`).join("");
    return `<div class="chart" data-chart="forecast"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Expected balance for the next 30 days">${ticks.map(c => `<line x1="${L}" x2="${W - R}" y1="${y(c)}" y2="${y(c)}" stroke="${c ? "#e8ecef" : "#98a2ac"}"/><text x="${L - 9}" y="${y(c) + 4}" text-anchor="end">${whole(c)}</text>`).join("")}
      ${(small ? [0, 14, 28] : [0, 7, 14, 21, 28]).map(i => `<text x="${x(i)}" y="${H - 8}" text-anchor="${i ? "middle" : "start"}">${i ? day(d(i)) : "Today"}</text>`).join("")}<path d="${line}" fill="none" stroke="#2f6fde" stroke-width="2.5" stroke-linejoin="round"/>
      <circle cx="${x(low)}" cy="${y(f.usual[low])}" r="6" fill="${f.usual[low] < 0 ? "#b3261e" : "#2f6fde"}" stroke="#fff" stroke-width="2"/><text class="v" x="${x(low) + (low > 9 ? -26 : 26)}" y="${Math.min(H - B - 8, y(f.usual[low]) + 5)}" text-anchor="${low > 9 ? "end" : "start"}">${whole(f.usual[low])} on ${day(d(low))}</text>
      ${f.usual.map((c, i) => `<rect x="${x(i) - (W - L - R) / n / 2}" y="0" width="${(W - L - R) / n}" height="${H}" fill="transparent" data-tip="${esc(`<b>${day(d(i))}</b> ${M(c)}${f.events.filter(e => e[0] === d(i)).map(e => `<br>${esc(e[1])} ${e[2] > 0 ? "+" : ""}${M(e[2])}`).join("")}`)}" data-x="${(100 * x(i)) / W}" data-y="${(100 * y(c)) / H}"/>`).join("")}</svg></div>`;
  }

  // ---------- pages ----------
  const PAGES = {
    home() {
      const p = v.plan, s = p.settings, todo = [], months = monthsInOut(), over = Plan.FLEXIBLE.filter(k => p.budget[k] > 0 && (p.spent[k] || 0) > p.budget[k]);
      if (v.questions.length) todo.push(["ask", `${plural(v.questions.length, "charge")} ${v.questions.length === 1 ? "needs" : "need"} your answer`, `Worth ${M(v.questions.reduce((t, c) => t + Math.abs(c.cents), 0))}. The app was not sure about ${v.questions.length === 1 ? "it" : "them"}.`, "charges", "Answer"]);
      over.forEach(k => todo.push([k, `${k} is over the budget`, `You spent ${M(p.spent[k])} of ${M(p.budget[k])}.`, "budget", "See budget"]));
      p.payments.filter(x => x.change > 0).forEach(x => todo.push(["Subscriptions", `${esc(name(x.store))} costs more now`, `It went up by ${M(x.change)} to ${M(x.cents)} a month.`, "bills", "See bills"]));
      if (p.forecast && p.forecast.low_usual[1] < 5000) todo.unshift(["Fees", "Your account could run low", `We expect ${M(p.forecast.low_usual[1])} on ${long(p.forecast.low_usual[0])}.`, "bills", "See why"]);
      if (!s.goal_cents) todo.push(["budget", "Set a savings goal", "The app puts the money for it aside in your budget.", "budget", "Add goal"]);
      if (s.balance === null) todo.push(["bills", "Add what is in your account", "Then the app can show if it lasts for the next 30 days.", "bills", "Add"]);
      const cats = Plan.FLEXIBLE.filter(k => p.spent[k] || p.usual_by_now[k]).sort((a, b) => (p.spent[b] || 0) - (p.spent[a] || 0));
      const next = p.payments.filter(x => x.next > v.today).slice(0, 4);
      return `<header class="page"><div><h1>${monthName(p.month)}</h1><p class="soft">Up to ${long(v.today)}, the last day in ${who === "own" ? "your files" : "this example"}</p></div></header>
      <div class="grid"><section class="card wide hero"><div><h2>Left to spend until ${long(p.end)}</h2><div class="amount${p.left < 0 ? " minus" : ""}">${M(p.left)}</div>
        <p>${p.left < 0 ? "You are over what this month can pay for." : p.days_left ? `That is <b>${M(p.left_per_day)} a day</b> for ${plural(p.days_left, "day")}.` : "The month is over."}</p>
        <div style="margin:18px 0 8px">${bar(p.spent_total, Math.min(p.available, p.cap || p.available))}</div><p class="small soft">You spent ${M(p.spent_total)} without bills. ${p.full_months ? `Usually it is ${M(p.usual_by_now_total)} by the ${fmt(v.today, { day: "numeric" })}${["th", "st", "nd", "rd"][+v.today.slice(8) % 10 < 4 && ![11, 12, 13].includes(+v.today.slice(8)) ? +v.today.slice(8) % 10 : 0]}.` : ""}</p></div>
        <div class="sum" aria-label="How we got this number"><span>Pay${p.pay_to_come ? " (some still to come)" : ""}</span><span>${M(p.pay_so_far + p.pay_to_come)}</span><span>Family and other money</span><span>${M(p.other_money)}</span><span>Bills, paid and still to come</span><span>${M(-p.bills)}</span><span>Put aside for savings</span><span>${M(-p.saving)}</span><span class="total">You can spend this month</span><span class="total">${M(p.available)}</span>
        ${p.planned && p.cap < p.available ? `<span class="small soft" style="grid-column:1/-1;text-align:left">Your budget plans ${M(p.cap)} of it.</span>` : ""}</div></section>
      <section class="card"><h2>To do</h2>${todo.length ? `<ul class="todo">${todo.slice(0, 5).map(([i, t, d, go, b]) => `<li><span class="icon warn">${icon(i)}</span><div><h3>${t}</h3><p class="small soft">${d}</p></div><button type="button" class="btn" data-go="${go}">${b}</button></li>`).join("")}</ul>` : `<p class="soft">Nothing. Everything is sorted and you are inside your budget.</p>`}</section>
      <section class="card"><h2>Money in and out</h2><p>${monthName(p.month)} so far: <b>${M(p.pay_so_far + months[months.length - 1].other)}</b> in and <b>${M(p.out_so_far)}</b> out</p>${chartInOut(months)}<p class="soft small" style="margin-top:8px">Payments between your own accounts are not counted.</p></section>
      <section class="card"><h2>Where it went in ${monthName(p.month)}</h2><p class="soft small">Without bills, compared with your usual amount by this day</p><ul class="cats">${cats.map(k => { const a = p.spent[k] || 0, u = p.usual_by_now[k] || 0; return `<li><div class="row"><span class="icon">${icon(k)}</span><div class="grow"><h3>${k}</h3><p class="small soft">Usually ${M(u)}</p></div><div class="right"><b>${M(a)}</b><br>${p.full_months && Math.abs(a - u) >= 500 ? `<span class="tag ${a > u ? "bad" : "good"}">${whole(Math.abs(a - u))} ${a > u ? "more" : "less"}</span>` : ""}</div></div></li>`; }).join("")}</ul></section>
      <div class="col"><section class="card"><h2>Next bills</h2>${next.length ? next.map(billRow).join("") : `<p class="soft">We need two months of charges to find your bills.</p>`}<div class="actions"><button type="button" class="btn" data-go="bills">All bills</button></div></section>
      <section class="card"><h2>Latest charges</h2><ul class="list">${[...v.charges].reverse().slice(0, 5).map(c => `<li>${row(c)}</li>`).join("")}</ul><div class="actions"><button type="button" class="btn" data-go="charges">All charges</button></div></section></div></div>`;
    },

    charges() {
      const stores = Book.storesToSort(v);
      if (who === "own" && stores.length > 12) return setupPage(stores);
      const c = v.questions.find(x => !ui.skip.includes(x.id)) || v.questions[0], same = c ? v.questions.filter(x => x.store === c.store).length : 0, months = [...new Set(v.charges.map(x => x.month))].reverse(), find = ui.find.toLowerCase();
      const list = [...v.charges].reverse().filter(x => (!ui.month || x.month === ui.month) && (!ui.cat || (ui.cat === "ask" ? !x.category : x.category === ui.cat)) && (!find || `${name(x.store)} ${x.text} ${M(Math.abs(x.cents))}`.toLowerCase().includes(find)));
      const shown = list.slice(0, ui.more || 60), past = c ? v.history.filter(p => p.store === c.store).slice(-4).reverse() : [];
      let last = "";
      return `<header class="page"><h1>Charges</h1></header><div class="col">
      ${c ? `<section class="card review" aria-live="polite"><p class="soft">${plural(v.questions.length, "charge")} left to answer</p><div class="big"><span>${esc(name(c.store))}</span><span class="${c.cents > 0 ? "plus" : ""}">${c.cents > 0 ? "+" : ""}${M(Math.abs(c.cents))}</span></div>
        <p class="soft">${fmt(c.date, { weekday: "long", month: "long", day: "numeric" })}, ${esc(c.account)}</p><p class="raw">${esc(c.text)}</p>
        ${past.length ? `<p class="small" style="margin-top:8px">Your answers here before: ${past.map(p => `${M(Math.abs(p.cents))} ${esc(p.category)}`).join(", ")}</p>` : ""}<h3 style="margin-top:16px">What was this?</h3>
        ${c.suggestion ? `<div class="actions" style="margin-top:8px"><button type="button" class="btn main" data-pick="${esc(c.suggestion)}" data-id="${esc(c.id)}">${esc(c.suggestion)}</button><span class="soft small" style="align-self:center">is our best guess. Or pick another one:</span></div>` : ""}${chips(c.id, "")}${same > 1 ? `<label style="margin-top:16px;font-weight:400"><input type="checkbox" id="all" style="width:20px;height:20px;vertical-align:-4px;margin:0 8px 0 0">Use my answer for all ${same} open charges from ${esc(name(c.store))}</label>` : ""}${v.questions.length > 1 ? `<p style="margin-top:8px"><button type="button" class="link" data-do="skip" data-id="${esc(c.id)}">Skip this one</button></p>` : ""}</section>` : `<p class="notice good">Every charge is sorted.</p>`}
      <section class="card"><div class="filters"><input type="search" id="find" placeholder="Search a store or amount" aria-label="Search" value="${esc(ui.find)}"><select id="month" aria-label="Month"><option value="">All months</option>${months.map(m => `<option value="${m}"${m === ui.month ? " selected" : ""}>${monthName(m)} ${m.slice(0, 4)}</option>`).join("")}</select>
        <select id="cat" aria-label="Category"><option value="">All categories</option><option value="ask"${ui.cat === "ask" ? " selected" : ""}>Needs an answer</option>${P.CATEGORIES.map(x => `<option${x === ui.cat ? " selected" : ""}>${esc(x)}</option>`).join("")}</select></div>
        <ul class="list">${shown.map(x => { const h = x.date !== last ? `<li class="date-head">${fmt(x.date, { weekday: "long", month: "long", day: "numeric" })}</li>` : ""; last = x.date; return `${h}<li>${row(x, true)}${ui.edit === x.id ? `<div class="edit"><p class="raw">${esc(x.text)}</p><p class="small soft">${esc(x.account)}. ${esc(why(x))}</p>${chips(x.id, x.category)}</div>` : ""}</li>`; }).join("")}</ul>
        ${list.length ? "" : `<p class="soft">No charge fits this search.</p>`}${list.length > shown.length ? `<div class="actions"><button type="button" class="btn" data-do="more">Show more (${list.length - shown.length} left)</button></div>` : ""}</section></div>`;
    },

    budget() {
      const p = v.plan, s = p.settings, g = p.goal, have = s.goal_cents ? Math.min(100, (100 * s.goal_saved) / s.goal_cents) : 0;
      return `<header class="page"><div><h1>Budget for ${monthName(p.month)}</h1><p class="soft">The app starts with what you usually spend. You can change every amount.</p></div></header><div class="grid">
      <section class="card wide"><div class="row" style="flex-wrap:wrap;gap:8px 30px"><div><span class="soft small">You can spend</span><br><b style="font-size:24px">${M(p.available)}</b></div><div><span class="soft small">Planned</span><br><b style="font-size:24px">${M(p.planned)}</b></div><div><span class="soft small">Spent so far</span><br><b style="font-size:24px">${M(p.spent_total)}</b></div></div>
        ${p.planned > p.available ? `<p class="notice bad" style="margin-top:14px">Your budget is ${M(p.planned - p.available)} more than this month can pay for.</p>` : p.planned < p.usual_total ? `<p class="notice" style="margin-top:14px">You usually spend ${M(p.usual_total)} a month without bills. That does not fit with your goal, so the app lowered shopping, dining and entertainment first.</p>` : ""}
        <div style="margin-top:8px"><div class="budget head"><span></span><span>Spent so far</span><span>Monthly budget</span></div>${Plan.FLEXIBLE.map(k => { const a = p.spent[k] || 0, b = p.budget[k]; return `<div class="budget"><span class="icon">${icon(k)}</span><div><div class="row"><h3 class="grow">${k}</h3><span class="small">${M(a)}${b - a >= 0 ? `, ${M(b - a)} left` : `, <b style="color:var(--red)">${M(a - b)} over</b>`}</span></div>${bar(a, b)}<p class="small soft" style="margin-top:5px">Usual month: ${M(p.usual[k] || 0)}</p></div><span class="money-in"><input type="number" min="0" step="5" inputmode="decimal" data-budget="${k}" aria-label="Budget for ${k}" value="${inBox(b)}"></span></div>`; }).join("")}</div>
        ${p.not_sorted ? `<p class="small soft">${M(p.spent["Not sorted"] || 0)} in ${plural(p.not_sorted, "charge")} is not sorted yet.</p>` : ""}${Object.keys(s.budget).length ? `<div class="actions"><button type="button" class="btn" data-do="reset-budget">Use the suggested budget again</button></div>` : ""}</section>
      <section class="card"><h2>Savings goal</h2>${g ? `<p>${esc(s.goal_name || "Your goal")}: put aside <b>${M(g)} a month</b> until ${long(s.goal_date)}.</p><div style="margin:12px 0 6px" class="bar"><i style="width:${have}%"></i></div><p class="small soft">${M(s.goal_saved)} of ${M(s.goal_cents)} saved</p>` : `<p class="soft">For example a trip, a laptop or money for emergencies.</p>`}
        <form class="form" data-form="goal"><label class="wide">What for<input type="text" name="goal_name" maxlength="40" value="${esc(s.goal_name)}"></label><label class="money-in">Amount<input type="number" min="0" step="1" name="goal_cents" value="${inBox(s.goal_cents || null)}"></label><label class="money-in">Already saved<input type="number" min="0" step="1" name="goal_saved" value="${inBox(s.goal_saved || null)}"></label><label class="wide">Until<input type="date" name="goal_date" min="${Plan.plusDays(v.today, 1)}" value="${s.goal_date}"></label><button class="btn main wide">Save goal</button></form></section>
      <div class="col"><section class="card"><h2>Can I afford it?</h2><form data-form="afford" class="askbox" style="margin-top:12px"><label class="money-in">Price<input type="number" min="0" step="0.01" inputmode="decimal" name="price" value="${inBox(ui.price || null)}"></label><button class="btn main" style="align-self:end">Check</button></form>${ui.price ? affordText() : ""}</section>
      <section class="card"><h2>Family and other money</h2><p class="soft small">${s.other_money === null ? `We found about ${M(p.other_usual)} a month in your files that is not pay. Change it if it is different.` : "The amount that you typed in."}</p><form class="form" data-form="other"><label class="money-in">Amount a month<input type="number" min="0" step="1" name="other_money" value="${inBox(p.other_usual)}"></label><label>Day of the month<input type="number" min="1" max="31" name="other_day" value="${p.other_day}"></label><button class="btn wide">Save</button></form></section></div></div>`;
    },

    bills() {
      const p = v.plan, f = p.forecast, next = p.payments.filter(x => x.next > v.today), subs = [...p.payments, ...p.cancelled].filter(x => x.kind === "subscription").sort((a, b) => b.cents - a.cents), t = subs.reduce((a, x) => a + x.cents, 0), off = p.cancelled.reduce((a, x) => a + x.cents, 0);
      const pays = p.pay.flatMap(x => Plan.payDates(x, Plan.plusDays(v.today, 1), Plan.plusDays(v.today, 31)).map(d => ({ store: x.store, cents: -x.cents, next: d, pay: true }))), all = [...next, ...pays].sort((a, b) => (a.next < b.next ? -1 : 1));
      return `<header class="page"><h1>Bills</h1></header><div class="grid"><section class="card wide"><h2>Your account in the next 30 days</h2>
        ${f ? `<p>${f.low_usual[1] < 0 ? `With your usual spending the money runs out. The lowest point is <b>${M(f.low_usual[1])}</b> on ${long(f.low_usual[0])}.` : `The lowest point is <b>${M(f.low_usual[1])}</b> on ${long(f.low_usual[0])}, if you spend like you usually do.`}</p>${chartForecast(f)}` : `<p class="soft">Type in what is in your account today, and the app shows if it lasts until your next pay.</p>`}
        <form data-form="balance" class="askbox" style="margin-top:14px;max-width:420px"><label class="money-in">In your account on ${long(v.today)}<input type="number" step="0.01" inputmode="decimal" name="balance" value="${inBox(p.settings.balance)}"></label><button class="btn" style="align-self:end">Save</button></form></section>
      <section class="card"><h2>Coming up</h2><p class="soft small">We found these in your charges. Amounts that change are the average of the last three.</p><div style="margin-top:8px">${all.map(x => billRow(x, true)).join("") || `<p class="soft">We need two months of charges to find your bills.</p>`}</div></section>
      <section class="card"><h2>Subscriptions</h2>${subs.length ? `<p><b>${M(t)} a month</b>, which is ${M(t * 12)} a year</p>${subs.map(x => `<div class="bill"><div class="grow" style="flex:1"><h3 style="${p.cancelled.includes(x) ? "text-decoration:line-through" : ""}">${esc(name(x.store))}</h3><p class="small soft">${M(x.cents)} a month, ${M(x.cents * 12)} a year${x.change > 0 ? `. Went up by ${M(x.change)}` : ""}</p></div><button type="button" class="chip" aria-pressed="${p.cancelled.includes(x)}" data-cancel="${esc(x.id)}">${p.cancelled.includes(x) ? "Keep it" : "I will cancel"}</button></div>`).join("")}${off ? `<p class="notice good" style="margin-top:12px">Without these you keep ${M(off)} a month and ${M(off * 12)} a year. You still have to cancel them yourself with the company.</p>` : `<p class="small soft" style="margin-top:10px">Press “I will cancel” to see what it changes. The app cannot cancel anything for you.</p>`}` : `<p class="soft">We found none.</p>`}</section></div>`;
    },

    ask() {
      const e = who !== "own" && EXAMPLES[who].asked, qs = Object.keys(e || {}).length ? Object.keys(e) : ["Can I afford a $60 concert ticket?", "Which bills are coming up?", "Where can I cut back?", "How much did I spend on groceries?", "What do my subscriptions cost?", "Will my money last until the next pay?"];
      return `<header class="page"><div><h1>Ask about your money</h1><p class="soft">The app works out the numbers and then answers with them.</p></div></header>
      <form class="askbox" data-form="ask"><input type="text" name="q" aria-label="Your question" placeholder="Can I afford a $60 ticket?" maxlength="200" autocomplete="off"><button class="btn main">Ask</button></form>
      <div class="asked" aria-live="polite">${[...ui.asked].reverse().map(x => `<p class="q">${esc(x.q)}</p><div class="a"><p>${esc(x.a)}</p><p class="small soft">${x.by === "model" ? "Written by a language model (a saved reply). The app checked that every dollar amount is one of your numbers." : "Written by the app from your numbers."}</p><details><summary class="small">The numbers behind it</summary><pre>${esc(x.facts)}</pre></details></div>`).join("")}</div>
      <h2>Questions you can ask</h2><div class="chips" style="margin-bottom:24px">${qs.map(q => `<button type="button" class="chip" data-ask="${esc(q)}">${esc(q)}</button>`).join("")}</div>
      <section class="card"><h2>Use your own AI chat</h2><p>Copy your numbers with our rules and paste them into any AI chat. It gets totals and bill names, but none of your single charges.</p><div class="actions"><button type="button" class="btn" data-do="copy-facts">Copy my numbers</button><button type="button" class="btn" data-go="files">Connect an AI app</button></div></section>`;
    },

    files() {
      const own = who === "own", acc = Object.entries(book.accounts), left = v.left.length;
      return `<header class="page"><div><h1>My files</h1><p class="soft">${own ? "Your files stay in this browser. Nothing is sent to us." : `You are looking at ${esc(EXAMPLES[who].title)}. Your own files are kept apart from it.`}</p></div></header><div class="grid">
      <section class="card wide">${own ? `<h2>Add a bank file</h2>` : `<h2>Use your own bank file</h2>`}<div class="drop" id="drop" style="margin-top:12px"><p><b>Drop a CSV or PDF here</b></p><p class="soft small">Most banks have “Download” or “Export” on the page with your transactions. Three months or more works best. PDF is only tested with Capital One card statements.</p><div class="actions"><button type="button" class="btn main" data-do="pick">Choose files</button></div></div>
        ${own && acc.length ? `<h3 style="margin-top:18px">Your accounts</h3>${acc.map(([k, r]) => `<div class="bill"><div style="flex:1"><h3>${esc(k)}</h3><p class="small soft">${plural(r.length, "charge")}, ${day(r[0][0])} to ${day(r[r.length - 1][0])}</p></div><button type="button" class="chip" data-remove="${esc(k)}">Remove</button></div>`).join("")}` : ""}</section>
      ${own && left ? `<section class="card wide"><h2>Let an AI chat sort the new charges</h2><p>${plural(left, "charge")} ${left === 1 ? "is" : "are"} new for the app. You can copy them into an AI chat, paste its reply here, and then only answer what it was not sure about. The app takes long numbers out of the text, but a name of a person can still be in it, so read it first.</p><div class="actions"><button type="button" class="btn" data-do="copy-sort">Copy the charges</button></div><form data-form="reply"><textarea name="reply" aria-label="Reply of the AI chat" placeholder="1 | Groceries | sure" style="margin-top:12px"></textarea><div class="actions"><button class="btn">Use this reply</button></div></form></section>` : ""}
      <section class="card"><h2>Connect an AI app</h2><p>With our connector an AI app like Claude Desktop can open your bank files, sort them with you and answer questions about your budget. Your data is one file on your computer, but the AI app reads what it needs from it.</p><div class="actions"><a class="btn" href="spending-analyzer.mcpb" download>Download the connector</a><a class="btn" href="https://github.com/phonixdrive/spending-analyzer/tree/main/connector">How to use it</a></div></section>
      <section class="card"><h2>Questions for small charges</h2><p>If you do not want to answer for small amounts, the app uses its best guess below this amount.</p><form class="askbox" data-form="from" style="margin-top:12px"><label class="money-in">Do not ask me below<input type="number" min="0" max="100" step="1" name="ask_from" value="${inBox(book.ask_from || 0)}"></label><button class="btn" style="align-self:end">Save</button></form></section>
      ${own ? `<section class="card"><h2>Your data</h2><p>Save everything as one file, for another computer or for the connector.</p><div class="actions"><button type="button" class="btn" data-do="download">Download</button><button type="button" class="btn" data-do="open-book">Open a saved file</button><button type="button" class="btn danger" data-do="delete">Delete everything</button></div></section>` : ""}
      <section class="card"><h2>Example students</h2><p>The example student is a changed copy of real card statements with rent, pay and a checking account added. Students A and B are made up and come from our tests.</p><div class="actions">${Object.entries(EXAMPLES).map(([k, e]) => `<button type="button" class="chip" data-load="${k}" aria-pressed="${who === k}">${esc(e.title)}</button>`).join("")}${saved() && !own ? `<button type="button" class="chip" data-load="own">My own files</button>` : ""}</div></section></div>`;
    },
  };
  const why = c => ({ you: "You picked this category.", "past answer": `${c.reason[0].toUpperCase() + c.reason.slice(1)}.`, model: "Sorted by the language model, and it passed our checks.", code: `${c.reason[0].toUpperCase() + c.reason.slice(1)}.`, small: c.reason, ask: `We ask because: ${c.reason}.` })[c.by] || "";
  const billRow = (x, edit) => `<div class="bill"><span class="day">${short(x.next.slice(0, 7))}<b>${+x.next.slice(8)}</b></span><div style="flex:1;min-width:0"><h3>${esc(name(x.store))}</h3>${edit === true && !x.pay ? `<button type="button" class="link small" data-notbill="${esc(x.id)}">Not a bill</button>` : x.pay ? `<p class="small soft">Pay we expect</p>` : ""}</div><b class="${x.pay ? "plus" : ""}">${x.pay ? "+" : ""}${M(Math.abs(x.cents))}</b></div>`;
  function affordText() {
    const a = Plan.afford(v.plan, ui.price), kind = { yes: "good", tight: "", no: "bad" }[a.answer];
    return `<p class="notice ${kind}" style="margin-top:14px">${esc(Book.reply(v, `Can I afford ${M(ui.price)}?`))}</p>`;
  }
  function setupPage(stores) {
    const list = stores.filter(s => !s.mixed), shown = list.slice(0, 25);
    return `<header class="page"><div><h1>Set up your stores</h1><p class="soft">You only do this once. The app remembers your answers for the next file.</p></div></header><section class="card"><p>Check our guesses and change what is wrong. ${plural(stores.length, "store")} ${stores.length === 1 ? "is" : "are"} left, the biggest ones come first.</p>
      <div style="margin-top:10px">${shown.map(s => `<div class="setup"><div style="min-width:0"><h3>${esc(s.name)}</h3><p class="small soft">${plural(s.count, "charge")}, ${M(Math.abs(s.cents))}</p></div><select data-setup="${esc(s.store)}" aria-label="Category for ${esc(s.name)}"><option value="">Skip for now</option>${P.CATEGORIES.map(c => `<option${c === (ui.setup[s.store] ?? s.guess) ? " selected" : ""}>${esc(c)}</option>`).join("")}</select></div>`).join("")}</div>
      <div class="actions"><button type="button" class="btn main" data-do="save-setup">Save these ${shown.length}</button><button type="button" class="btn" data-go="home">Later</button></div></section>`;
  }

  // ---------- drawing ----------
  const START = () => `<div class="start"><div class="brand">${LOGO}Spending Analyzer</div><h1>See what you have left to spend this month</h1><p class="lead">Add the file from your bank. The app sorts your charges, finds your bills, makes a budget and answers questions about your money.</p>
    <div class="grid"><section class="card"><h2>Try it with an example</h2><p class="soft">Five months of a student with a card, a checking account, rent and a campus job.</p><button type="button" class="btn main" data-load="example">Open the example</button></section>
    <section class="card"><h2>Use my own bank file</h2><p class="soft">CSV or PDF. Your file stays in this browser and is not sent to us.</p><button type="button" class="btn" data-load="own">${saved() ? "Continue with my files" : "Add my file"}</button></section></div>
    <p class="soft small" style="margin-top:26px">A student project for CSCI 4150 at RPI. The code and the tests are on <a href="https://github.com/phonixdrive/spending-analyzer">GitHub</a>. The app does not give investment, loan or tax advice.</p></div>`;
  function render() {
    if (!who) { $("app").innerHTML = START(); return; }
    const t = v.charges.length ? tab : "files";
    $("app").innerHTML = `<div class="shell"><nav aria-label="Pages"><div class="brand">${LOGO}Spending Analyzer</div>${TABS.map(([k, n, i]) => `<button type="button" class="tab" data-go="${k}"${t === k ? ' aria-current="page"' : ""}>${icon(i)}${n}${k === "charges" && v.questions.length ? `<b>${v.questions.length > 99 ? "99+" : v.questions.length}</b>` : ""}</button>`).join("")}
      <label class="who">Looking at<select id="who">${Object.entries(EXAMPLES).map(([k, e]) => `<option value="${k}"${who === k ? " selected" : ""}>${esc(e.title)}</option>`).join("")}<option value="own"${who === "own" ? " selected" : ""}>My own files</option></select></label></nav><main>${PAGES[t]()}</main></div>`;
    const d = $("drop");
    if (d) { d.ondragover = e => { e.preventDefault(); d.classList.add("over"); }; d.ondragleave = () => d.classList.remove("over"); d.ondrop = e => { e.preventDefault(); d.classList.remove("over"); addFiles(e.dataTransfer.files); }; }
  }

  // ---------- own files ----------
  let pdfjs;
  async function readPdf(file) {
    pdfjs = pdfjs || (await import("./vendor/pdf.min.mjs"));
    pdfjs.GlobalWorkerOptions.workerSrc = "vendor/pdf.worker.min.mjs";
    const doc = await pdfjs.getDocument({ data: new Uint8Array(await file.arrayBuffer()) }).promise, pages = [];
    for (let i = 1; i <= doc.numPages; i++) pages.push((await (await doc.getPage(i)).getTextContent()).items.map(x => [x.str, x.transform[4], x.transform[5], x.width]));
    return Book.linesFromPdf(pages);
  }
  async function addFiles(files) {
    if (who !== "own") load("own");
    const done = [], bad = [];
    for (const f of files) {
      try {
        const pdf = /\.pdf$/i.test(f.name), text = pdf ? await readPdf(f) : await f.text(), guess = pdf ? "Credit card" : /card|credit/i.test(f.name) ? "Credit card" : "Checking";
        // Two files from the same account get the same name, so the app can leave out charges that are in both.
        const account = files.length > 1 || Object.keys(book.accounts).length === 0 ? guess : (prompt(`Which account is ${f.name} from? Use the same name for files from the same account.`, guess) || guess).trim().slice(0, 40);
        const r = pdf ? Book.addPdf(book, account, text) : Book.addCsv(book, account, text);
        done.push(`${f.name}: ${plural(r.added, "new charge")}. ${r.notes.join(" ")}`);
      } catch (e) { bad.push(`${f.name}: ${e.message}`); }
    }
    update();
    if (bad.length) alert(bad.join("\n\n"));
    if (done.length) { toast(done.length === 1 ? done[0] : `Added ${done.length} files. You now have ${plural(v.charges.length, "charge")}.`); go(v.questions.length ? "charges" : "home"); } else render();
  }
  async function copy(text, note) { try { await navigator.clipboard.writeText(text); toast(note); } catch (e) { prompt("Copy this text:", text); } }
  function askNow(q) {
    q = q.trim();
    if (!q) return;
    const price = Book.priceIn(q), facts = Plan.facts(v.plan, v.rows, price), s = who !== "own" && EXAMPLES[who].asked[q];
    if (s && s.facts === facts && Plan.checkReply(s.reply, facts, q)) ui.asked.push({ q, a: s.reply, by: "model", facts });
    else ui.asked.push({ q, by: "code", facts, a: Book.reply(v, q) || "The app does not know how to answer this one by itself. You can ask about a price, a store, a category, bills, subscriptions, your goal or your balance, or copy your numbers into an AI chat below." });
    render();
  }

  // ---------- clicks ----------
  const DO = {
    more() { ui.more = (ui.more || 60) + 100; render(); }, pick() { $("file").click(); }, "open-book"() { $("book-file").click(); },
    skip(d) { ui.skip = ui.skip.length + 1 >= v.questions.length ? [] : [...ui.skip, d.id]; render(); },
    "reset-budget"() { set("budget", {}); render(); },
    "copy-facts"() { copy(Plan.askPrompt(Plan.facts(v.plan, v.rows), "(type your question here)"), "Copied. Paste it into your AI chat and add your question."); },
    "copy-sort"() { copy(Book.sortPrompt(v), "Copied. Read it before you paste it into an AI chat."); },
    download() { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(book)], { type: "application/json" })); a.download = "spending-analyzer-data.json"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); },
    delete() { if (confirm("Delete all of your files, answers and settings from this browser? You cannot undo this.")) { localStorage.removeItem(KEY); who = null; render(); } },
    "save-setup"() { let n = 0; const stores = Book.storesToSort(v); document.querySelectorAll("[data-setup]").forEach(x => { const s = stores.find(y => y.store === x.dataset.setup); if (x.value && s) { Book.answer(book, s.charges.map(c => c.id), x.value); n++; } }); update(); toast(`Saved ${plural(n, "store")}.`); go(Book.storesToSort(v).length > 12 && n ? "charges" : n ? (v.questions.length ? "charges" : "home") : "home"); },
  };
  document.addEventListener("click", e => {
    const b = e.target.closest("button"), d = b && b.dataset;
    if (!d) return;
    if (d.load) load(d.load);
    else if (d.go) go(d.go);
    else if (d.pick) { const c = v.charges.find(x => x.id === d.id), was = c.category, all = b.closest(".review") && $("all") && $("all").checked; Book.answer(book, all ? v.questions.filter(x => x.store === c.store).map(x => x.id) : [d.id], d.pick); ui.edit = null; update(); const more = v.charges.filter(x => x.store === c.store && x.by === "past answer" && x.category === d.pick).length; render(); toast(was ? `Changed to ${d.pick}.` : `Saved as ${d.pick}.${who === "own" && more ? ` Also used for ${plural(more, "other charge")} from this store.` : ""}`); }
    else if (d.edit) { ui.edit = ui.edit === d.edit ? null : d.edit; render(); }
    else if (d.cancel || d.notbill) { const k = d.cancel ? "cancelled" : "not_bills", id = d.cancel || d.notbill, list = v.plan.settings[k]; set(k, list.includes(id) ? list.filter(x => x !== id) : [...list, id]); render(); if (d.notbill) toast("Taken off the list. It now counts as normal spending."); }
    else if (d.ask) askNow(d.ask);
    else if (d.remove) { if (confirm(`Remove ${d.remove} and all its charges?`)) { delete book.accounts[d.remove]; update(); render(); } }
    else if (d.do) DO[d.do](d);
  });
  document.addEventListener("submit", e => {
    e.preventDefault();
    const f = e.target, g = Object.fromEntries(new FormData(f)), kind = f.dataset.form;
    if (kind === "ask") return askNow(g.q);
    if (kind === "afford") { ui.price = cents(g.price) || 0; return render(); }
    if (kind === "goal") { if (g.goal_cents && !g.goal_date) return toast("Please pick a date for your goal."); book.settings = { ...book.settings, goal_name: g.goal_name.trim(), goal_cents: cents(g.goal_cents) || 0, goal_saved: cents(g.goal_saved) || 0, goal_date: g.goal_date }; }
    if (kind === "other") book.settings = { ...book.settings, other_money: cents(g.other_money), other_day: Math.min(31, Math.max(1, parseInt(g.other_day) || 1)) };
    if (kind === "balance") book.settings = { ...book.settings, balance: cents(g.balance) };
    if (kind === "from") book.ask_from = Math.max(0, cents(g.ask_from) || 0);
    if (kind === "reply") { const n = Book.saveReply(book, v, g.reply); if (!n) return toast("We could not read a category in this text."); update(); go("charges"); return toast(`Used ${plural(n, "answer")}. ${plural(v.questions.length, "charge")} left for you.`); }
    update(); render(); toast("Saved.");
  });
  document.addEventListener("change", e => {
    const t = e.target;
    if (t.id === "who") load(t.value);
    else if (t.id === "month" || t.id === "cat") { ui[t.id] = t.value; ui.more = 0; render(); }
    else if (t.dataset.setup) ui.setup[t.dataset.setup] = t.value;
    else if (t.dataset.budget) { const x = cents(t.value), b = { ...v.plan.settings.budget }; if (x === null) delete b[t.dataset.budget]; else b[t.dataset.budget] = Math.max(0, x); set("budget", b); render(); }
    else if (t.id === "file") { const f = [...t.files]; t.value = ""; if (f.length) addFiles(f); }
    else if (t.id === "book-file" && t.files[0]) t.files[0].text().then(x => { const b = JSON.parse(x); if (b.app !== "spending-analyzer" || !b.accounts) throw 0; who = "own"; book = { ...Book.empty(), ...b }; update(); go("home"); }).catch(() => alert("This is not a file from this app.")).finally(() => (t.value = ""));
  });
  document.addEventListener("input", e => { if (e.target.id === "find") { const at = e.target.selectionStart; ui.find = e.target.value; ui.more = 0; render(); const f = $("find"); f.focus(); f.setSelectionRange(at, at); } });
  const tip = e => {
    const r = e.target.closest && e.target.closest("[data-tip]");
    document.querySelectorAll(".tip").forEach(x => x.remove());
    if (!r) return;
    const t = document.createElement("div"); t.className = "tip"; t.innerHTML = r.dataset.tip; t.style.left = Math.min(86, Math.max(14, +r.dataset.x)) + "%"; t.style.top = Math.max(14, +r.dataset.y) + "%";
    r.closest(".chart").append(t);
  };
  document.addEventListener("pointerover", tip);
  document.addEventListener("pointerdown", tip);
  render();
})();
