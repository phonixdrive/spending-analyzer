// The same planning steps as spending_analyzer/plan.py and ask.py, for the website and the connector. tests/test_demo.mjs checks that both
// versions give the same numbers.
var Plan = (function (P, RULES) {
  "use strict";
  const FLEXIBLE = ["Groceries", "Dining", "Transport", "Shopping", "Entertainment", "Health", "Other"];
  const EASY = ["Dining", "Shopping", "Entertainment", "Other"], REGULAR = ["Rent & Utilities", "Subscriptions", "Health", "Fees", "Transfers"];
  const SETTINGS = { other_money: null, other_day: 1, balance: null, goal_name: "", goal_cents: 0, goal_saved: 0, goal_date: "", budget: {}, not_bills: [], cancelled: [] };
  const KEEP = new Set(RULES.keepUpper), sum = a => a.reduce((x, y) => x + y, 0), div = (a, b) => Math.floor(a / b), cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0);
  const average = a => div(sum(a) + div(a.length, 2), a.length);

  // ---------- dates ----------
  const time = d => Date.parse(d + "T00:00:00Z"), iso = t => new Date(t).toISOString().slice(0, 10), pad = n => String(n).padStart(2, "0");
  const plusDays = (d, n) => iso(time(d) + n * 864e5), daysBetween = (a, b) => Math.round((time(b) - time(a)) / 864e5);
  const monthLength = m => new Date(Date.UTC(+m.slice(0, 4), +m.slice(5, 7), 0)).getUTCDate();
  const monthPlus = (m, n) => { const k = +m.slice(0, 4) * 12 + +m.slice(5, 7) - 1 + n; return `${String(div(k, 12)).padStart(4, "0")}-${pad((k % 12) + 1)}`; };
  const onDay = (m, d) => `${m}-${pad(Math.min(d, monthLength(m)))}`, dayOf = d => +d.slice(8), monthOf = d => d.slice(0, 7);

  function niceName(store) {
    let s = store.replace(/( (ONLINE|WEB|MOBILE))? (PMT|PAYMENT)$| PPD$/, (m, a, b) => (b === "MOBILE" ? " MOBILE" : ""));
    s = s.replace(/ (INC|LLC|LTD|CORP|USA|USA LLC|NY)$/, "");
    if (s in RULES.names) return RULES.names[s];
    return s.split(/\s+/).map(w => (KEEP.has(w) || /\d/.test(w) ? w : w.slice(0, 1) + w.slice(1).toLowerCase())).join(" ");
  }

  // ---------- payments that come every month ----------
  function monthlyRun(rows, limit) {
    const run = [];
    for (const r of [...rows].sort((a, b) => cmp(a.date, b.date)).reverse()) {
      if (run.length) {
        const gap = daysBetween(r.date, run[0].date);
        if (!(gap >= 25 && gap <= 35 && Math.abs(r.cents - run[0].cents) <= limit * Math.max(-r.cents, -run[0].cents))) break;
      }
      run.unshift(r);
    }
    return run.length >= 2 ? run : [];
  }

  function regularPayments(rows, today, notBills = []) {
    const groups = new Map(), found = [];
    for (const r of rows) if (r.cents < 0 && REGULAR.includes(r.category) && r.date <= today) groups.set(r.store, [...(groups.get(r.store) || []), r]);
    const add = (run, id) => {
      const last = run[run.length - 1];
      if (notBills.includes(id) || daysBetween(last.date, today) > 40) return;
      const changes = ["Rent & Utilities", "Transfers"].includes(last.category) && new Set(run.map(r => r.cents)).size > 1;
      const cents = changes ? average(run.slice(-3).map(r => -r.cents)) : -last.cents;
      const day = dayOf(last.date) === monthLength(monthOf(last.date)) ? Math.max(...run.slice(-3).map(r => dayOf(r.date))) : dayOf(last.date);
      const kind = last.category === "Subscriptions" ? "subscription" : last.category === "Transfers" ? (/\bSAV/.test(last.store) ? "savings" : "payment") : "bill";
      found.push({ id, store: last.store, category: last.category, cents, last: last.date, next: onDay(monthPlus(monthOf(last.date), 1), day), change: changes ? 0 : run[0].cents - last.cents, kind });
    };
    for (const [store, g] of groups) {
      const run = monthlyRun(g, P.isMixed(store) ? 0 : ["Rent & Utilities", "Transfers"].includes(g[g.length - 1].category) ? 9 : 0.3);
      if (run.length && run.length >= g.length - 1) { add(run, store); continue; }
      for (const cents of [...new Set(g.map(r => r.cents))].sort((a, b) => b - a)) {
        const same = monthlyRun(g.filter(r => r.cents === cents), 0);
        if (same.length) add(same, `${store} ${-cents}`);
      }
    }
    return found.sort((a, b) => cmp(a.next, b.next) || cmp(a.id, b.id));
  }
  const belongsTo = (row, payments) => row.cents < 0 && payments.some(p => p.store === row.store && (p.id === p.store || p.id === `${p.store} ${-row.cents}`));

  // ---------- pay ----------
  function findPay(rows, today) {
    const groups = new Map(), out = [];
    for (const r of rows) if (r.category === "Income" && r.cents > 0 && r.date <= today) groups.set(r.store, [...(groups.get(r.store) || []), r]);
    for (const [store, unsorted] of groups) {
      const g = [...unsorted].sort((a, b) => cmp(a.date, b.date)), gaps = g.slice(1).map((r, i) => daysBetween(g[i].date, r.date)).sort((a, b) => a - b), last = g[g.length - 1].date;
      if (!gaps.length || daysBetween(last, today) > 40) continue;
      const gap = gaps[div(gaps.length, 2)], days = g.map(r => dayOf(r.date)), twice = g.length >= 3 && gap >= 12 && gap <= 19 && days.slice(2).every((d, i) => Math.abs(d - days[i]) <= 1), every = twice ? 15 : gap >= 6 && gap <= 8 ? 7 : gap >= 12 && gap <= 16 ? 14 : gap >= 25 && gap <= 35 ? 0 : null;
      if (every !== null) out.push({ store, cents: average(g.slice(-3).map(r => r.cents)), last, every, other_day: twice ? days[days.length - 2] : 0 });
    }
    return out;
  }
  function payDates(pay, start, end) {
    const out = [];
    if (pay.every === 15) {
      for (let m = monthOf(pay.last); m <= monthOf(end); m = monthPlus(m, 1)) for (const d of [onDay(m, dayOf(pay.last)), onDay(m, pay.other_day)]) if (d > pay.last && d >= start && d <= end) out.push(d);
      return out.sort();
    }
    for (let n = 1; ; n++) {
      const d = pay.every ? plusDays(pay.last, pay.every * n) : onDay(monthPlus(monthOf(pay.last), n), dayOf(pay.last));
      if (d > end) return out;
      if (d >= start) out.push(d);
    }
  }

  // ---------- money that moves between accounts ----------
  function ownTransfers(rows, days = 5) {
    const out = new Set(), coming = [];
    rows.forEach((r, i) => { if (r.category === "Transfers" && r.cents > 0) coming.push(i); });
    rows.forEach((r, i) => {
      if (r.category !== "Transfers" || r.cents >= 0) return;
      const gap = j => Math.abs(daysBetween(r.date, rows[j].date)), match = coming.filter(j => !out.has(j) && rows[j].cents === -r.cents && gap(j) <= days).sort((a, b) => gap(a) - gap(b) || a - b);
      if (match.length) { out.add(i); out.add(match[0]); }
    });
    return rows.filter((r, i) => !out.has(i));
  }
  const firstDate = (rows, today) => rows.reduce((a, r) => (r.date < a ? r.date : a), rows.length ? rows[0].date : today);
  const fullMonths = (rows, today, n = 3) => { const first = monthOf(firstDate(rows, today)), out = []; for (let k = 1; k <= n; k++) { const m = monthPlus(monthOf(today), -k); if (m >= first) out.push(m); } return out; };

  function moneyFromOthers(rows, today) {
    const full = fullMonths(rows, today), came = rows.filter(r => r.category === "Transfers" && r.cents > 0 && r.date <= today), old = came.filter(r => full.includes(monthOf(r.date)));
    const usual = full.length ? div(sum(old.map(r => r.cents)) + div(full.length, 2), full.length) : 0;
    const big = old.reduce((a, r) => (!a || r.cents > a.cents || (r.cents === a.cents && r.date > a.date) ? r : a), null);
    return [usual, big ? dayOf(big.date) : 1, sum(came.filter(r => monthOf(r.date) === monthOf(today)).map(r => r.cents))];
  }

  // ---------- the plan ----------
  const groupOf = c => (FLEXIBLE.includes(c) ? c : "Other");
  function flexibleSpending(rows, payments, start, end) {
    const out = {};
    for (const r of rows) if (r.date >= start && r.date <= end && !belongsTo(r, payments)) {
      const k = P.SPENDING.includes(r.category) ? groupOf(r.category) : r.category === "" ? "Not sorted" : null;
      if (k) out[k] = (out[k] || 0) - r.cents;
    }
    return out;
  }
  function usualSpending(rows, payments, today, untilDay = 31) {
    const full = fullMonths(rows, today), total = {}, out = {};
    for (const m of full) for (const [k, v] of Object.entries(flexibleSpending(rows, payments, `${m}-01`, onDay(m, untilDay)))) total[k] = (total[k] || 0) + v;
    for (const [k, v] of Object.entries(total)) if (v > 0) out[k] = div(v + div(full.length, 2), full.length);
    return [out, full.length];
  }
  function suggestBudget(usual, available) {
    const step = 500, up = k => Math.ceil((usual[k] || 0) / step) * step, budget = {};
    FLEXIBLE.forEach(k => (budget[k] = up(k)));
    let missing = sum(Object.values(budget)) - available;
    for (const [names, most] of [[EASY, 0.3], [FLEXIBLE.filter(k => !EASY.includes(k)), 0.1]])
      while (missing > 0) {
        const can = names.filter(k => budget[k] - step >= (1 - most) * up(k) && budget[k] > 0);
        if (!can.length) break;
        const k = can.reduce((a, b) => { const x = budget[a] / up(a), y = budget[b] / up(b); return y > x || (y === x && budget[b] > budget[a]) ? b : a; });
        budget[k] -= step; missing -= step;
      }
    return [budget, Math.max(0, missing)];
  }
  function goalPerMonth(s, today) {
    if (!s.goal_cents || !s.goal_date || s.goal_date <= today) return [0, 0];
    const months = Math.max(1, (+s.goal_date.slice(0, 4) - +today.slice(0, 4)) * 12 + +s.goal_date.slice(5, 7) - +today.slice(5, 7));
    return [Math.ceil(Math.max(0, s.goal_cents - s.goal_saved) / (months * 100)) * 100, months];
  }

  function makePlan(allRows, settings, today) {
    const s = { ...SETTINGS, ...settings }, rows = ownTransfers(allRows.filter(r => r.date <= today));
    const month = monthOf(today), end = onDay(month, 31), start = `${month}-01`, days_left = daysBetween(today, end), tomorrow = plusDays(today, 1);
    const all = regularPayments(rows, today, s.not_bills), payments = all.filter(p => !s.cancelled.includes(p.id)), cancelled = all.filter(p => s.cancelled.includes(p.id));
    const allRegular = [...payments, ...cancelled], pay = findPay(rows, today), now = rows.filter(r => r.date >= start);
    const pay_so_far = sum(now.filter(r => r.category === "Income").map(r => r.cents)), pay_to_come = sum(pay.map(p => p.cents * payDates(p, tomorrow, end).length));
    let [other_usual, other_day, came] = moneyFromOthers(rows, today);
    if (s.other_money !== null) { other_usual = s.other_money; other_day = s.other_day; }
    const other_money = Math.max(other_usual, came), money_in = pay_so_far + pay_to_come + other_money;
    const bills_paid = sum(now.filter(r => belongsTo(r, allRegular.filter(p => p.kind !== "savings"))).map(r => -r.cents));
    const bills_to_come = sum(payments.filter(p => p.kind !== "savings" && p.next > today && p.next <= end).map(p => p.cents));
    const [goal, goal_months] = goalPerMonth(s, today), saving = Math.max(goal, sum(payments.filter(p => p.kind === "savings").map(p => p.cents)));
    const available = money_in - bills_paid - bills_to_come - saving, spent = flexibleSpending(rows, allRegular, start, today), spent_total = sum(Object.values(spent));
    const [usual, full_months] = usualSpending(rows, allRegular, today), [usual_by_now] = usualSpending(rows, allRegular, today, dayOf(today));
    const [suggested, missing] = suggestBudget(usual, available), budget = {};
    FLEXIBLE.forEach(k => (budget[k] = k in s.budget ? s.budget[k] : suggested[k]));
    const planned = sum(Object.values(budget)), cap = planned + (usual["Not sorted"] || 0), left = (planned ? Math.min(available, cap) : available) - spent_total, moved = {};
    for (const r of now) if (r.category === "Transfers") moved[r.store] = (moved[r.store] || 0) + r.cents;
    const plan = { today, month, days_left, end, money_in, pay_so_far, pay_to_come, other_money, other_usual, other_day, bills_paid, bills_to_come, bills: bills_paid + bills_to_come, saving, goal, goal_months,
      available, spent, spent_total, usual, usual_total: sum(Object.values(usual)), usual_by_now, usual_by_now_total: sum(Object.values(usual_by_now)), full_months, suggested, missing, budget, planned, cap, left,
      left_per_day: days_left && left > 0 ? div(left, days_left) : Math.max(0, left), payments, cancelled, pay,
      out_so_far: sum(now.filter(r => P.SPENDING.includes(r.category) || r.category === "").map(r => -r.cents)), moved, not_sorted: now.filter(r => r.category === "").length, settings: s };
    plan.forecast = forecast(plan, s);
    return plan;
  }

  function forecast(plan, s, days = 30) {
    if (s.balance === null) return null;
    const { today } = plan, end = plusDays(today, days), events = [];
    for (const p of plan.payments) for (let d = p.next, n = 1; d <= end; d = onDay(monthPlus(monthOf(p.next), n), dayOf(p.next)), n++) if (d > today) events.push([d, niceName(p.store), -p.cents]);
    for (const p of plan.pay) for (const d of payDates(p, plusDays(today, 1), end)) events.push([d, niceName(p.store), p.cents]);
    if (plan.other_usual) for (const n of [0, 1]) { const d = onDay(monthPlus(monthOf(today), n), plan.other_day); if (d > today && d <= end) events.push([d, "Family and other money", plan.other_usual]); }
    events.sort((a, b) => cmp(a[0], b[0]) || cmp(a[1], b[1]) || a[2] - b[2]);
    const out = { events, usual: [s.balance], budget: [s.balance] }, later = Math.min(plan.cap, Math.max(0, plan.available));
    for (let n = 1; n <= days; n++) {
      const d = plusDays(today, n), moved = sum(events.filter(e => e[0] <= d).map(e => e[2])), here = Math.min(n, plan.days_left);
      const left = plan.days_left ? div(Math.max(0, plan.left) * here, plan.days_left) : 0;
      out.usual.push(s.balance + moved - div(plan.usual_total * 10 * n, 304));
      out.budget.push(s.balance + moved - left - div(later * 10 * (n - here), 304));
    }
    for (const k of ["usual", "budget"]) {
      let low = 1;
      for (let i = 2; i <= days; i++) if (out[k][i] < out[k][low]) low = i;
      out[`low_${k}`] = [plusDays(today, low), out[k][low]];
    }
    return out;
  }

  // ---------- questions that only need code ----------
  function afford(plan, cents) {
    const after = plan.left - cents, per_day = after > 0 && plan.days_left ? div(after, plan.days_left) : 0;
    return { cents, left: plan.left, after, days: plan.days_left, per_day, answer: after < 0 ? "no" : plan.days_left && per_day * 2 < plan.left_per_day ? "tight" : "yes" };
  }
  function mostVisited(rows, payments, start, end, most = 5) {
    const g = new Map();
    for (const r of rows) if (r.date >= start && r.date <= end && r.cents < 0 && (P.SPENDING.includes(r.category) || r.category === "") && !belongsTo(r, payments)) {
      const [n, c] = g.get(r.store) || [0, 0];
      g.set(r.store, [n + 1, c - r.cents]);
    }
    return [...g].map(([s, [n, c]]) => [s, n, c]).sort((a, b) => b[2] - a[2] || cmp(a[0], b[0])).slice(0, most);
  }
  const DELIVERY = /^(DOORDASH (?!DASHPASS)|GRUBHUB|UBER EATS|POSTMATES|SEAMLESS)/;
  function waysToSave(rows, plan) {
    const out = [], month = monthPlus(plan.month, -1), subs = plan.payments.filter(p => p.kind === "subscription").sort((a, b) => b.cents - a.cents || cmp(a.id, b.id));
    if (subs.length) out.push(["subscriptions", sum(subs.map(p => p.cents)), subs.map(p => [p.store, p.cents])]);
    const food = rows.filter(r => monthOf(r.date) === month && r.cents < 0 && DELIVERY.test(r.store));
    if (food.length) out.push(["delivery", -sum(food.map(r => r.cents)), food.length]);
    const fees = rows.filter(r => r.category === "Fees" && r.cents < 0 && r.date <= plan.today), total = -sum(fees.map(r => r.cents));
    if (fees.length) {
      const first = firstDate(rows, plan.today);
      out.push(["fees", div(total, (+plan.month.slice(0, 4) - +first.slice(0, 4)) * 12 + +plan.month.slice(5, 7) - +first.slice(5, 7) + 1), total]);
    }
    const over = k => (plan.spent[k] || 0) - (plan.usual_by_now[k] || 0), k = FLEXIBLE.reduce((a, b) => (over(b) > over(a) || (over(b) === over(a) && b > a) ? b : a));
    if (over(k) > 0 && plan.full_months) out.push(["more than usual", over(k), k]);
    return out.sort((a, b) => b[1] - a[1]);
  }

  // ---------- facts for the language model ----------
  const money = c => (c < 0 ? "-" : "") + P.dollars(Math.abs(c), false);
  const dayName = d => new Date(time(d)).toLocaleDateString("en-US", { month: "long", day: "numeric", timeZone: "UTC" });
  function facts(plan, rows, price = 0) {
    const f = plan.forecast, name = p => `${niceName(p.store)} ${money(p.cents)}`, $ = money;
    const out = [`TODAY IS ${dayName(plan.today)}, ${plan.today.slice(0, 4)}. THE MONTH HAS ${plan.days_left} DAYS LEFT.`,
      `Left to spend until ${dayName(plan.end)}: ${$(plan.left)}` + (plan.left > 0 ? `, which is ${$(plan.left_per_day)} a day` : ""),
      `Money in this month: ${$(plan.money_in)} (pay so far ${$(plan.pay_so_far)}, pay still to come ${$(plan.pay_to_come)}, family and other money ${$(plan.other_money)})`,
      `Bills this month: ${$(plan.bills)} (${$(plan.bills_paid)} already paid, ${$(plan.bills_to_come)} still to come)`,
      `Put aside for savings this month: ${$(plan.saving)}`,
      `Spent so far without bills: ${$(plan.spent_total)}. Usual by this day of the month: ${$(plan.usual_by_now_total)}`,
      "Budget for each category (spent so far, budget, usual month):",
      ...FLEXIBLE.filter(k => plan.budget[k] || plan.spent[k]).map(k => `- ${k}: ${$(plan.spent[k] || 0)}, ${$(plan.budget[k])}, ${$(plan.usual[k] || 0)}`)];
    if (plan.not_sorted) out.push(`- Not sorted yet: ${$(plan.spent["Not sorted"] || 0)} in ${plan.not_sorted} charges`);
    out.push("Next bills: " + (plan.payments.filter(p => p.next > plan.today).map(p => `${name(p)} on ${dayName(p.next)}`).join(", ") || "none found"));
    const changed = plan.payments.filter(p => p.change > 0), g = plan.settings;
    if (changed.length) out.push("Bills that went up: " + changed.map(p => `${niceName(p.store)} by ${$(p.change)}`).join(", "));
    if (plan.goal) out.push(`Goal: ${g.goal_name || "savings"}, ${$(g.goal_cents)} by ${dayName(g.goal_date)}, ${g.goal_date.slice(0, 4)}, ${$(g.goal_saved)} saved, ${$(plan.goal)} a month needed`);
    if (f) out.push(`Lowest point of the account in the next 30 days: ${$(f.low_usual[1])} on ${dayName(f.low_usual[0])}, with all bills, pay and the usual spending counted`);
    for (const [kind, cents, more] of waysToSave(rows, plan))
      out.push(kind === "subscriptions" ? `Subscriptions cost ${$(cents)} a month: ` + more.map(([s, c]) => `${niceName(s)} ${$(c)}`).join(", ")
        : kind === "delivery" ? `Food delivery last month: ${$(cents)} in ${more} orders` : kind === "fees" ? `Bank fees so far: ${$(more)}` : `${more} is ${$(cents)} above the usual amount for this day of the month`);
    if (price) { const a = afford(plan, price); out.push(`If the student spends ${$(price)} today: ${$(a.after)} left to spend` + (a.after > 0 ? `, which is ${$(a.per_day)} a day` : ", so it does not fit this month")); }
    return out.join("\n");
  }
  const askPrompt = (factsText, question) => RULES.askPrompt.split("{facts}").join(factsText).split("{question}").join(question);
  const amounts = t => new Set([...t.matchAll(/\$\s?(\d[\d,]*(?:\.\d{1,2})?)/g)].map(m => Math.round(parseFloat(m[1].replace(/,/g, "")) * 100)));
  function checkReply(reply, factsText, question) {
    const ok = new Set([...amounts(factsText), ...amounts(question)]);
    return !!reply.trim() && [...amounts(reply)].every(a => ok.has(a));
  }

  return { FLEXIBLE, SETTINGS, plusDays, daysBetween, monthPlus, monthOf, onDay, niceName, regularPayments, belongsTo, findPay, payDates, ownTransfers, moneyFromOthers, flexibleSpending, usualSpending,
    suggestBudget, goalPerMonth, makePlan, dayName, afford, mostVisited, waysToSave, money, facts, askPrompt, checkReply };
})(typeof Pipeline !== "undefined" ? Pipeline : require("./pipeline.js"), typeof RULES !== "undefined" ? RULES : require("./rules.js"));
if (typeof module !== "undefined") module.exports = Plan;
