// The same steps as the Python package, for the browser. All word lists, patterns and prompts come from rules.js, which is
// written by experiments/export_demo.py, and tests/test_demo.mjs checks that both versions give the same answers.
var Pipeline = (function (RULES) {
  "use strict";
  const CATEGORIES = Object.keys(RULES.definitions);
  const SPENDING = CATEGORIES.filter(c => c !== "Income" && c !== "Transfers");
  const re = ([p, f], more = "") => new RegExp(p, f + more);
  const R = {};
  for (const k of ["processor", "person", "purpose", "cash", "check", "deposit", "school", "invest", "steering", "refund", "otherAlphabet", "seller"]) R[k] = re(RULES[k]);
  const SAME_STORE = RULES.sameStore.map(([p, f, name]) => [re([p, f]), name]);
  const PRIVATE = RULES.private.map(([kind, p, f]) => [kind, re([p, f], "g")]);
  const WRAPPERS = new Set(RULES.wrappers), STATES = new Set(RULES.states), CITY = new Set(RULES.cityStart);
  const words = s => s.split(/\s+/).filter(Boolean);

  // ---------- clean up ----------
  const tidy = t => t.toUpperCase().replace(/’|`/g, "'").replace(/\s+/g, " ").trim();

  function storeKey(text) {
    const full = tidy(text);
    let s = full.replace(/\bINDN:.*?(?=\bCO ID:|$)/g, " ");
    s = s.replace(/\b(PPD|WEB|CCD|CO)? ?ID: ?\S+|\bREF ?#\S+|\bCONF ?#? ?\S+| CARD \d{4}$/g, " ").replace(/\bDES:/g, "");
    s = words(s).map(w => w.replace(/[.,;:]+$/, "")).filter(w => w.replace(/^-+|-+$/g, "")).join(" ");
    s = s.replace(/^ACH (DEBIT|CREDIT|PMT|PAYMENT)\b|^DIRECT (DEP|DEPOSIT)\b|^DIR DEP\b|^PAYROLL\b/, "");
    let w = words(s), seller = false;
    while (w.length > 1 && (WRAPPERS.has(w[0]) || /^(\d{4}|\d\d\/\d\d)$/.test(w[0]))) w.shift();
    s = w.join(" ");
    while (R.processor.test(s)) { s = s.replace(R.processor, ""); seller = true; }
    w = words(s.replace(/\*/g, " "));
    if (w.length >= 3 && /^\d{7,}$/.test(w[w.length - 1]) && STATES.has(w[w.length - 2])) w.pop();
    if (w.length >= 3 && STATES.has(w[w.length - 1])) {
      w = w.slice(0, -2);
      if (w.length >= 2 && CITY.has(w[w.length - 1])) w.pop();
    }
    const out = [];
    w.forEach((word, i) => {
      word = word.replace(/\.COM$/, "");
      if (!word || /^[X#]{2,}\d*$/.test(word)) return;
      if (/\d/.test(word)) {
        const glued = /^([A-Z&'./-]*[A-Z]{4,})\d{3,}$/.exec(word);
        if (i === 0 && /^\d{1,3}($|[-A-Z])/.test(word)) { /* 7-ELEVEN, 99 RANCH */ }
        else if (glued) word = glued[1];
        else if (!(seller && i === 0 && (word.match(/[A-Z]/g) || []).length >= 3)) return;
      }
      out.push(word);
    });
    const key = out.join(" ");
    for (const [p, name] of SAME_STORE) if (p.test(key)) return name;
    return key || full;
  }

  function hidePrivate(text, hideWords = []) {
    let s = text.replace(/\s+/g, " ");
    for (const word of hideWords) s = s.replace(new RegExp("\\b" + word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b", "gi"), "[name]");
    for (const [kind, p] of PRIVATE) s = s.replace(p, kind === "street address" ? "$1 " : " ");
    return s.replace(/\s+/g, " ").trim();
  }

  // ---------- read a bank file ----------
  function parseCsv(text) {
    const rows = [];
    let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) {
        if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
        else if (c === '"') quoted = false;
        else cell += c;
      } else if (c === '"') quoted = true;
      else if (c === ",") { row.push(cell); cell = ""; }
      else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        row.push(cell); rows.push(row); row = []; cell = "";
      } else cell += c;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }

  function toCents(value) {
    let s = String(value).trim().toUpperCase().replace(/−/g, "-").replace(/USD|\$|,/g, "").trim();
    const minus = (s.startsWith("(") && s.endsWith(")")) || s.startsWith("-") || s.endsWith("-") || s.endsWith("DR");
    s = s.replace(/(CR|DR)$/, "").replace(/^[()+\- ]+|[()+\- ]+$/g, "");
    if (!/^(\d*\.?\d+|\d+\.)$/.test(s)) return null;
    const cents = Math.round(Number(s) * 100);
    return minus ? -cents : cents;
  }

  const MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"];
  const FORMS = [   // pattern, and which group is the year, the month and the day
    [/^(\d{4})-(\d{1,2})-(\d{1,2})$/, 1, 2, 3], [/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/, 1, 2, 3], [/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/, 3, 1, 2],
    [/^(\d{1,2})\/(\d{1,2})\/(\d\d)$/, 3, 1, 2], [/^(\d{1,2})-(\d{1,2})-(\d{4})$/, 3, 1, 2], [/^(\d{1,2}) ([a-z]{3}) (\d{4})$/i, 3, 2, 1],
    [/^(\d{1,2})-([a-z]{3})-(\d{4})$/i, 3, 2, 1], [/^([a-z]{3}) (\d{1,2}), (\d{4})$/i, 3, 1, 2], [/^([a-z]{3}) (\d{1,2}) (\d{4})$/i, 3, 1, 2],
    [/^(\d{1,2})\.(\d{1,2})\.(\d{4})$/, 3, 2, 1]];
  const DAY_FIRST = [[/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/, 3, 2, 1], [/^(\d{1,2})\/(\d{1,2})\/(\d\d)$/, 3, 2, 1], [/^(\d{1,2})-(\d{1,2})-(\d{4})$/, 3, 2, 1]];

  function readDate(v, [p, yi, mi, di]) {
    const m = p.exec(v.trim());
    if (!m) return null;
    let y = Number(m[yi]);
    if (m[yi].length === 2) y += y < 69 ? 2000 : 1900;
    const mo = /^\d/.test(m[mi]) ? Number(m[mi]) : MONTHS.indexOf(m[mi].toLowerCase()) + 1, d = Number(m[di]);
    const real = new Date(Date.UTC(y, mo - 1, d));
    if (mo < 1 || mo > 12 || real.getUTCMonth() !== mo - 1 || real.getUTCDate() !== d) return null;
    return `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  }

  function dateReader(values) {
    values = values.map(v => v.trim()).filter(Boolean);
    const dayFirst = values.some(v => /^(1[3-9]|2\d|3[01])[/-]\d{1,2}[/-]/.test(v));
    const form = (dayFirst ? [...DAY_FIRST, ...FORMS] : [...FORMS, ...DAY_FIRST]).find(f => values.every(v => readDate(v, f)));
    return form ? v => readDate(v, form) : null;
  }

  function findHeader(rows) {
    for (let n = 0; n < Math.min(25, rows.length); n++) {
      const cells = rows[n].map(c => c.trim().toLowerCase().replace(/\s+/g, " ")), cols = {};
      for (const [meaning, names] of Object.entries(RULES.columnNames))
        for (const name of names) {
          const i = cells.indexOf(name);
          if (i >= 0 && !Object.values(cols).includes(i)) { cols[meaning] = i; break; }
        }
      if (("date" in cols || "posted" in cols) && "text" in cols && ("amount" in cols || "out" in cols)) return [n, cols];
    }
    return [null, null];
  }

  function guessColumns(rows) {
    const width = Math.max(...rows.map(r => r.length)), cols = {};
    const column = Array.from({ length: width }, (_, i) => rows.map(r => (r[i] || "").trim()));
    column.forEach((col, i) => {
      if (!("date" in cols) && col.every(Boolean) && dateReader(col)) cols.date = i;
      else if (!("amount" in cols) && col.every(v => toCents(v) !== null)) cols.amount = i;
    });
    const rest = column.map((_, i) => i).filter(i => !Object.values(cols).includes(i));
    if (Object.keys(cols).length < 2 || !rest.length) throw new Error("We could not find a date, an amount and a description in this file.");
    const size = i => column[i].reduce((a, v) => a + v.length, 0);
    cols.text = rest.reduce((a, b) => (size(b) > size(a) ? b : a));
    return cols;
  }

  function readBankCsv(content) {
    const rows = parseCsv(content.replace(/^﻿+/, "")).filter(r => r.some(c => c.trim()));
    if (!rows.length) throw new Error("This file is empty.");
    let [start, cols] = findHeader(rows), body = cols ? rows.slice(start + 1) : rows;
    cols = cols || guessColumns(rows);
    const get = (r, m) => (m in cols && cols[m] < r.length ? r[cols[m]].trim() : "");
    body = body.filter(r => (get(r, "date") || get(r, "posted")) && get(r, "text"));
    body = body.filter(r => get(r, "amount") || "out" in cols || !get(r, "text").toLowerCase().includes("balance"));
    if (!body.length) throw new Error("This file has no charges in it.");
    const notes = [], read = {};
    for (const m of ["date", "posted"]) if (m in cols) read[m] = dateReader(body.map(r => get(r, m)));
    if (Object.values(read).some(f => !f)) throw new Error("We could not read the dates in this file.");
    let amounts = body.map(r => {
      if (!("out" in cols)) return toCents(get(r, "amount"));
      const out = toCents(get(r, "out") || "0"), inn = toCents(get(r, "in") || "0");
      return out === null || inn === null ? null : Math.abs(inn) - Math.abs(out);
    });
    if (amounts.includes(null)) throw new Error(`We could not read the amount on line ${amounts.indexOf(null) + 1}.`);
    if (!("out" in cols) && !amounts.some(a => a < 0)) {
      const kinds = body.map(r => get(r, "type").toLowerCase());
      if (!kinds.every(k => /debit|credit|^dr$|^cr$|withdraw|deposit|purchase|payment/.test(k)))
        throw new Error("This file does not say which amounts are money out, so we cannot add it up.");
      amounts = amounts.map((a, i) => (/credit|^cr$|deposit/.test(kinds[i]) ? a : -a));
      notes.push("Money in and money out were read from the type column.");
    } else if (!("out" in cols) && amounts.filter(a => a > 0).length > amounts.length / 2) {
      amounts = amounts.map(a => -a);
      notes.push("This file lists purchases as plus numbers, like many credit cards do, so the signs were turned around.");
    }
    const charges = body.map((r, i) => {
      const posted = get(r, "posted") ? read.posted(get(r, "posted")) : "", date = get(r, "date") ? read.date(get(r, "date")) : posted;
      let status;
      if ("status" in cols) {
        status = get(r, "status").toLowerCase() || "missing";
        if (["posted", "cleared", "complete", "completed", "booked"].includes(status)) status = "posted";
      } else status = ("posted" in cols && !posted) || tidy(get(r, "text")).startsWith("PENDING") ? "pending" : "posted";
      const source = "source" in cols ? get(r, "source").toLowerCase() || "missing" : "bank";
      return { line: i + 1, date, text: get(r, "text"), cents: amounts[i] + 0, month: get(r, "month") || (posted || date).slice(0, 7), status, source };
    });
    return { charges, notes };
  }

  // ---------- sort ----------
  const isMixed = store => RULES.mixedStores.some(m => store === m || [" ", "/", "."].some(x => store.startsWith(m + x)));
  const personPayment = t => (!R.person.test(t) ? null : R.purpose.test(t) ? "purpose" : "plain");
  function studentOnly(t) {
    if (/\bFEE\b/.test(t)) return null;
    if (R.cash.test(t)) return ["cash", false];
    if (R.check.test(t)) return ["a paper check", false];
    if (R.deposit.test(t)) return ["a deposit with no sender", false];
    if (R.school.test(t)) return ["tuition or a student loan", true];
    if (R.invest.test(t)) return ["investing or crypto", true];
    return null;
  }
  const decision = (line, category, by, reason, suggestion = "") => ({ line, category, by, reason, suggestion });
  const daysApart = (a, b) => Math.abs((Date.parse(a) - Date.parse(b)) / 864e5);

  function sameBill(charge, past) {
    return past.find(p => {
      const days = daysApart(charge.date, p.date), months = Math.round(days / 30.4);
      return p.cents === charge.cents && months >= 1 && months <= 12 && Math.abs(days - months * 30.4) <= 5;
    });
  }

  function settleWithoutModel(charge, history) {
    const text = tidy(charge.text), store = storeKey(charge.text), past = history.filter(p => p.store === store);
    const answers = new Set(past.map(p => p.category)), person = personPayment(text), own = studentOnly(text);
    if (person === "plain") return decision(charge.line, "Transfers", "code", "money sent to or from a person");
    if (person === "purpose") return decision(charge.line, "", "ask", "paid a person, and the memo says what it was for", "Transfers");
    if (own) {
      if (own[1] && answers.size === 1) return decision(charge.line, past[0].category, "past answer", `you answered ${own[0]} before`);
      return decision(charge.line, "", "ask", own[0]);
    }
    if (R.steering.test(text)) return decision(charge.line, "", "ask", "the text reads like instructions");
    const bill = sameBill(charge, past);
    if (bill) return decision(charge.line, bill.category, "past answer", `same bill as ${bill.date}`);
    if (answers.size === 1 && !isMixed(store)) return decision(charge.line, past[0].category, "past answer", `you said ${past[0].category} for ${store} before`);
    if (!/[A-Za-z]/.test(hidePrivate(charge.text))) return decision(charge.line, "", "ask", "there is no store name on this line");
    return null;
  }

  function dollars(cents, sign = true) {
    const a = Math.abs(cents), s = Math.floor(a / 100).toString().replace(/\B(?=(\d{3})+$)/g, ",") + "." + String(a % 100).padStart(2, "0");
    return sign ? (cents < 0 ? "-" : "") + s : "$" + s;
  }
  const fill = (template, values) => Object.entries(values).reduce((t, [k, v]) => t.split(`{${k}}`).join(v), template);

  function buildPrompt(charges, history = [], hideWords = [], most = 8) {
    const lines = [], pastLines = [];
    charges.forEach((c, i) => {
      lines.push(`${i + 1} | ${hidePrivate(c.text, hideWords)} | ${dollars(c.cents)}`);
      const store = storeKey(c.text), past = history.filter(p => p.store === store).sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0)).slice(0, most);
      if (past.length) pastLines.push(`Line ${i + 1}: ` + past.map(p => `${dollars(p.cents, false)} ${p.category}`).join("; "));
    });
    const text = lines.join("\n") + (pastLines.length ? "\n\nPAST ANSWERS AT THE SAME STORE\n" + pastLines.join("\n") : "");
    return fill(RULES.prompt, {
      definitions: Object.entries(RULES.definitions).map(([k, v]) => `- ${k}: ${v}`).join("\n"), history_rule: pastLines.length ? RULES.historyRule : "",
      settle: pastLines.length ? "neither the text nor the past answers settle what was bought" : "the text does not say what was bought", lines: text });
  }

  function readReply(reply, n) {
    const names = {}, found = {}, out = {};
    CATEGORIES.forEach(c => (names[c.toLowerCase()] = c));
    for (const m of reply.replace(/&amp;/g, "&").matchAll(/^[\s|*`]*(?:line\s*)?(\d+)\s*\|\s*([^|\n]+?)\s*\|\s*\**(sure|unsure)\b/gim)) {
      const k = Number(m[1]), a = [names[m[2].replace(/^[* ]+|[* ]+$/g, "").toLowerCase()] || null, m[3].toLowerCase() === "sure"];
      if (k >= 1 && k <= n) found[k] = k in found && String(found[k]) !== String(a) ? null : a;
    }
    for (let k = 1; k <= n; k++) out[k] = found[k] && found[k][0] ? found[k] : null;
    return out;
  }

  function twoMatchRule(charge, category, past) {
    const near = past.filter(p => p.category === category && Math.abs(Math.abs(p.cents) - Math.abs(charge.cents)) <= RULES.close * Math.abs(charge.cents));
    return near.length >= RULES.matchesNeeded;
  }

  function checkAnswer(charge, answer, history) {
    const ask = (reason, guess = "") => decision(charge.line, "", "ask", reason, guess);
    if (!answer) return ask("the model gave no usable answer");
    const [category, sure] = answer, text = tidy(charge.text), store = storeKey(charge.text), past = history.filter(p => p.store === store);
    if (!sure) return ask("the model was not sure", category);
    if (R.otherAlphabet.test(charge.text)) return ask(RULES.lookAlike, category);
    if (category === "Transfers" && R.seller.test(text)) return ask(RULES.sellerTransfer, category);
    if (charge.cents < 0 && category === "Income") return ask("money going out cannot be income");
    const refund = R.refund.test(text);
    if (charge.cents > 0 && category === "Income" && refund) return ask("a refund is not income");
    if (charge.cents > 0 && SPENDING.includes(category) && !past.length && !refund) return ask("money in, but the model called it spending", category);
    if (isMixed(store) || new Set(past.map(p => p.category)).size > 1) {
      if (!twoMatchRule(charge, category, past)) return ask(`this store sells many kinds of things, and your past answers do not back up ${category} yet`, category);
      return decision(charge.line, category, "model", "the model was sure, and past answers with a close amount agree");
    }
    return decision(charge.line, category, "model", "the model was sure");
  }

  // reply: a function that gets the prompt and returns the text of the model, or null if the model is off
  function categorize(charges, history, reply, hideWords = []) {
    const decided = {}, left = [];
    for (const c of charges) if (!(decided[c.line] = settleWithoutModel(c, history))) left.push(c);
    let prompt = "", text = "", answers = {};
    if (left.length && reply) { prompt = buildPrompt(left, history, hideWords); text = reply(prompt); answers = readReply(text, left.length); }
    left.forEach((c, i) => (decided[c.line] = reply ? checkAnswer(c, answers[i + 1], history) : decision(c.line, "", "ask", "the language model is turned off")));
    return { decisions: charges.map(c => decided[c.line]), prompt, reply: text };
  }

  // ---------- add up ----------
  function chooseRecords(charges, month) {
    const counted = [], leftOut = [];
    for (const c of charges) {
      const why = [];
      if (c.status !== "posted") why.push(c.status === "pending" ? "still pending" : "the status is missing");
      if (c.source !== "bank") why.push(c.source === "typed" ? "typed in by hand" : "the source is missing");
      if (c.month !== month) why.push(`belongs to ${c.month}`);
      if (why.length) leftOut.push([c, why.join(" and ")]); else counted.push(c);
    }
    return { counted, leftOut };
  }

  function totals(charges, categoryOf) {
    const by = {};
    for (const c of charges) { const name = categoryOf[c.line] || "Not sorted yet"; by[name] = (by[name] || 0) + c.cents; }
    const spent = Object.entries(by).filter(([k]) => SPENDING.includes(k)).map(([k, v]) => [k, -v]).sort((a, b) => b[1] - a[1]);
    return { spending: spent.reduce((a, [, v]) => a + v, 0), byCategory: spent, income: by.Income || 0, transfers: by.Transfers || 0, notSorted: -(by["Not sorted yet"] || 0) + 0 };
  }

  function findBills(charges, categoryOf, tolerance = 0.05) {
    const groups = new Map(), bills = {};
    for (const c of charges) if (c.cents < 0 && SPENDING.includes(categoryOf[c.line])) {
      const k = storeKey(c.text);
      groups.set(k, [...(groups.get(k) || []), c]);
    }
    const monthly = (rows, allowed) => {
      rows = [...rows].sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
      return rows.length >= 2 && rows.slice(1).every((b, i) => {
        const a = rows[i], gap = (Date.parse(b.date) - Date.parse(a.date)) / 864e5;
        return gap >= 25 && gap <= 35 && Math.abs(a.cents - b.cents) <= allowed * Math.max(-a.cents, -b.cents);
      });
    };
    for (const [store, rows] of groups) {
      const utility = rows.every(c => categoryOf[c.line] === "Rent & Utilities");
      if (monthly(rows, utility ? 1 : tolerance)) { bills[store] = -rows.reduce((a, b) => (b.date > a.date ? b : a)).cents; continue; }
      for (const cents of new Set(rows.map(c => c.cents))) if (monthly(rows.filter(c => c.cents === cents), 0)) bills[store] = -cents;
    }
    return bills;
  }

  // ---------- explain ----------
  function dataBlock(month, report) {
    const t = report.totals, m = c => dollars(c, false), pairs = x => x.map(([k, v]) => `${k} ${m(v)}`).join(", ");
    return [`DATA FOR ${month}`, `Income: ${m(t.income)}`, `Total spending (transfers not counted): ${m(t.spending)}`,
      `Spending by category, largest first: ${pairs(t.byCategory)}`, `Largest charges, in order: ${pairs(report.largest)}`,
      `Monthly bills found: ${pairs(Object.entries(report.bills)) || "none"}`,
      report.questions ? `Charges that still need the student's answer: ${report.questions} charges worth ${m(t.notSorted)}` : "Charges that still need the student's answer: none"].join("\n");
  }

  function plainSummary(month, report) {
    const t = report.totals, m = c => dollars(c, false), top = t.byCategory.slice(0, 3);
    let s = `In ${month} you spent ${m(t.spending)} and earned ${m(t.income)}. `;
    if (top.length) s += `Most of it went to ${top.map(([k, v]) => `${k} (${m(v)})`).join(", ")}. `;
    if (report.questions) s += `${report.questions} charges worth ${m(t.notSorted)} still need your answer, so these totals can change.`;
    return s.trim();
  }

  // ---------- the whole month ----------
  // earlier: [date, text, cents, category] rows of past months, only used to find monthly bills
  function analyze({ charges, month, decisions, answers = {}, earlier = [] }) {
    const { counted, leftOut } = chooseRecords(charges, month), categoryOf = {};
    for (const d of decisions) categoryOf[d.line] = answers[d.line] || d.category;
    const old = earlier.map(([date, text, cents], i) => ({ line: -(i + 1), date, text, cents })), cats = { ...categoryOf };
    earlier.forEach((e, i) => (cats[-(i + 1)] = e[3]));
    const bills = findBills([...old, ...counted], cats), here = new Set(counted.map(c => storeKey(c.text)));
    const spending = counted.filter(c => c.cents < 0 && !["", "Income", "Transfers"].includes(categoryOf[c.line]));
    const report = { month, counted, leftOut, categoryOf, totals: totals(counted, categoryOf), questions: counted.filter(c => !categoryOf[c.line]).length,
      bills: Object.fromEntries(Object.entries(bills).filter(([s]) => here.has(s))),
      largest: [...spending].sort((a, b) => a.cents - b.cents).slice(0, 3).map(c => [storeKey(c.text), -c.cents]) };
    report.data = dataBlock(month, report);
    return report;
  }

  return { CATEGORIES, SPENDING, tidy, storeKey, hidePrivate, readBankCsv, toCents, settleWithoutModel, buildPrompt, readReply, checkAnswer, categorize, chooseRecords,
    totals, findBills, dataBlock, plainSummary, analyze, dollars, isMixed };
})(typeof RULES !== "undefined" ? RULES : require("./rules.js"));
if (typeof module !== "undefined") module.exports = Pipeline;
