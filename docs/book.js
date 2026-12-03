// The student's own "book": bank files, answers and settings in one object. The website keeps it in the browser and the connector keeps it in a
// file on the computer. Both use this code, so a book that is saved in one can be opened in the other.
var Book = (function (P, Plan) {
  "use strict";
  const cmp = (a, b) => (a < b ? -1 : a > b ? 1 : 0), MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split(" ");
  // accounts: {name: [[date, bank text, cents], ...]}   answers: {charge id: category}, only what the student said
  // model: {charge id: [category, sure]}, what a language model said. It still has to pass the checks in pipeline.js.
  const empty = () => ({ app: "spending-analyzer", version: 2, accounts: {}, answers: {}, model: {}, settings: {}, ask_from: 0 });

  // ---------- PDF statements ----------
  // pages: the text pieces of every page as [text, x, y, width]. Puts them back into lines.
  function linesFromPdf(pages) {
    const out = [];
    for (const items of pages) {
      const rows = [];
      for (const [text, x, y, w] of items) {
        if (!text.trim()) continue;
        const row = rows.find(r => Math.abs(r.y - y) < 3);
        if (row) row.items.push([x, text, w]); else rows.push({ y, items: [[x, text, w]] });
      }
      rows.sort((a, b) => b.y - a.y);
      for (const r of rows) out.push(r.items.sort((a, b) => a[0] - b[0]).map(i => i[1].trim()).join(" ").replace(/\s+/g, " "));
    }
    return out.join("\n");
  }

  // Reads the rows "Nov 24 Nov 25 STORE CITY NY $20.39" or "11/24 STORE -20.39" and compares them with the totals that the statement prints.
  function readStatement(text) {
    const period = /([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4}) ?(?:-|–|to|through) ?([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})/.exec(text) || /(\d{1,2}\/\d{1,2}\/\d{2,4}) ?(?:-|–|to|through) ?(\d{1,2}\/\d{1,2}\/\d{2,4})/.exec(text);
    if (!period) throw new Error("We could not find the dates of this statement. Please download the CSV file from your bank and add that.");
    const day = s => {
      const a = /^([A-Za-z]{3})[a-z]*\.? (\d{1,2}), (\d{4})$/.exec(s), b = /^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/.exec(s);
      const [y, m, d] = a ? [+a[3], MONTHS.indexOf(a[1].toLowerCase()) + 1, +a[2]] : [+b[3] < 100 ? 2000 + +b[3] : +b[3], +b[1], +b[2]];
      return `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    };
    const start = day(period[1]), end = day(period[2]), card = /credit card|minimum payment/i.test(text), rows = [];
    const D = "([A-Z][a-z]{2} \\d{1,2}|\\d{1,2}/\\d{1,2})(?:/\\d{2,4})?", line = new RegExp(`^${D}\\s+(?:${D}\\s+)?(\\S.*?)\\s+((?:[-+−]\\s*)?\\$?\\s*(?:[-−]\\s*)?[\\d,]*\\.\\d\\d-?)$`);
    for (const l of text.split("\n")) {
      const m = line.exec(l.trim());
      if (!m || /^(total|balance|beginning balance|ending balance)/i.test(m[3])) continue;
      const a = /([A-Za-z]{3}) (\d{1,2})/.exec(m[1]), [mo, d] = a ? [MONTHS.indexOf(a[1].toLowerCase()) + 1, +a[2]] : m[1].split("/").map(Number);
      if (mo < 1 || mo > 12) continue;
      const md = `${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`, year = md > end.slice(5) ? +end.slice(0, 4) - 1 : +end.slice(0, 4);
      const minus = /[-−]/.test(m[4]), cents = Math.round(parseFloat(m[4].replace(/[^\d.]/g, "")) * 100);
      rows.push([`${year}-${md}`, m[3], (card ? !minus : minus) ? -cents : cents]);
    }
    if (!rows.length) throw new Error("We could not find any charges in this PDF. Please download the CSV file from your bank and add that.");
    if (!card && !rows.some(r => r[2] < 0)) throw new Error("This statement does not show which amounts are money out. Please download the CSV file from your bank and add that.");
    const printed = re => { const m = re.exec(text); return m ? Math.round(parseFloat(m[1].replace(/,/g, "")) * 100) : null; };
    const outTotal = printed(/Total Transactions for This Period\s+\$([\d,]+\.\d\d)/), inTotals = [printed(/\bPayments\s+-\s*\$([\d,]+\.\d\d)/), printed(/Other Credits\s+-?\s*\$([\d,]+\.\d\d)/)];
    const sum = s => rows.filter(r => r[2] * s > 0).reduce((t, r) => t + Math.abs(r[2]), 0);
    let checked = false;
    if (outTotal !== null) {
      if (sum(-1) !== outTotal) throw new Error(`The charges we read add up to ${P.dollars(sum(-1), false)}, but the statement says ${P.dollars(outTotal, false)}. Please add the CSV file from your bank.`);
      if (inTotals[0] !== null && sum(1) !== inTotals[0] + (inTotals[1] || 0)) throw new Error("The payments we read do not match the total on the statement. Please add the CSV file from your bank.");
      checked = true;
    }
    return { rows, start, end, checked, notes: [checked ? "The charges add up to the totals that the statement prints." : "This statement prints no total that we can compare with, so please check the list."] };
  }

  // ---------- files ----------
  // Joins a new file with what is already there. Two equal coffees in one file are two coffees, but the same coffee in two files is one coffee.
  function addRows(book, account, rows) {
    const old = book.accounts[account] || [], key = r => [r[0], P.tidy(r[1]), r[2]].join("|"), count = a => a.reduce((m, r) => m.set(key(r), (m.get(key(r)) || 0) + 1), new Map());
    const have = count(old), used = new Map(), fresh = [];
    for (const r of rows) {
      const k = key(r), n = (used.get(k) || 0) + 1;
      used.set(k, n);
      if (n > (have.get(k) || 0)) fresh.push(r);
    }
    book.accounts[account] = [...old, ...fresh].sort((a, b) => cmp(a[0], b[0]));
    return fresh.length;
  }
  function addCsv(book, account, text) {
    const { charges, notes } = P.readBankCsv(text), posted = charges.filter(c => c.status === "posted");
    const added = addRows(book, account, posted.map(c => [c.date, c.text, c.cents]));
    if (posted.length < charges.length) notes.push(`${charges.length - posted.length} charges are still pending and are not counted yet.`);
    return { found: posted.length, added, notes };
  }
  function addPdf(book, account, text) {
    const { rows, notes } = readStatement(text);
    return { found: rows.length, added: addRows(book, account, rows), notes };
  }

  // ---------- sort ----------
  const GUESSES = [
    ["Rent & Utilities", /\bRENT\b|APARTMENT|PROP(ERTY)? M|REALTY|ELECTRIC|NATIONAL GRID|CON ?ED|PG&E|EVERSOURCE|PEPCO|WATER (DEPT|BILL)|SPECTRUM|COMCAST|XFINITY|VERIZON|T-?MOBILE|AT&T|MINT MOBILE|VISIBLE|CRICKET/],
    ["Subscriptions", /NETFLIX|SPOTIFY|HULU|DISNEY|YOUTUBE ?PREM|YOUTUBE TV|HBO|\bMAX\b|PARAMOUNT|PEACOCK|CHATGPT|OPENAI|ANTHROPIC|CLAUDE|ICLOUD|GOOGLE (ONE|STORAGE)|DROPBOX|ADOBE|NOTION|PATREON|SUBSCR|MEMBERSHIP|AMAZON PRIME|WALMART PLUS|DASHPASS|UBER ONE|AUDIBLE|NYTIMES|PLUS\b/],
    ["Dining", /RESTAURANT|CAFE|COFFEE|PIZZ|GRILL|KITCHEN|SUSHI|RAMEN|TACO|BURGER|BAGEL|BAKERY|DELI\b|DINER|\bBAR\b|\bPUB\b|GYRO|PANCAKE|NOODLE|BOBA|\bTEA\b|DONUT|ICE CREAM|CRUMBL|CHIPOTLE|MCDONALD|STARBUCKS|DUNKIN|WENDY|SUBWAY|CHICK-FIL|PANERA|FIVE GUYS|DOMINO|KFC|POPEYES|PANDA EX|SWEETGREEN|CAVA|DOORDASH|GRUBHUB|UBER EATS|SHAKE SHACK/],
    ["Groceries", /GROCER|MARKET\b|SUPERMARKET|ALDI|TRADER JOE|WHOLE FOODS|HANNAFORD|PRICE CHOPPER|KROGER|SAFEWAY|PUBLIX|WEGMANS|SHOPRITE|STOP & SHOP|FOOD LION|GIANT|H MART|INSTACART|AMAZON FRESH|WALMART|COSTCO|TOPS/],
    ["Transport", /UBER TRIP|LYFT|PARKING|TRANSIT|CDTA|\bMTA\b|METRO|AMTRAK|GREYHOUND|\bBUS\b|TRAIN|TOLL|E-?ZPASS|SHELL|EXXON|MOBIL\b|SUNOCO|CHEVRON|\bBP\b|CITGO|GULF|STEWARTS|\bGAS\b|AIRLINE|DELTA AIR|UNITED AIR|JETBLUE/],
    ["Health", /PHARMACY|\bCVS\b|WALGREENS|RITE AID|DENTAL|DENTIST|\bMD\b|MEDICAL|HEALTH|CLINIC|OPTIC|VISION|FITNESS|\bGYM\b|YMCA|DOCTOR/],
    ["Entertainment", /ROBLOX|RBLX|STEAM|PLAYSTATION|XBOX|NINTENDO|EPIC GAMES|TWITCH|CINEMA|THEATRE|THEATER|\bAMC\b|REGAL|TICKETMASTER|STUBHUB|EVENTBRITE|BOWL|ARCADE|MUSEUM|CONCERT|SUNO|APPLE\.COM\/BILL/],
    ["Fees", /\bFEE\b|OVERDRAFT|INTEREST CHARGE|LATE CHARGE|\bFINE\b|VIOLATION/],
    ["Income", /PAYROLL|DIRECT DEP|SALARY|\bWAGES\b/],
    ["Transfers", /TRANSFER|CAPITAL ONE (MOBILE|AUTOPAY)|PYMT|AUTOPAY|E-?PAYMENT|THANK YOU|VENMO|ZELLE|CASH APP|\bSAV/],
    ["Shopping", /AMAZON|TARGET|BEST BUY|APPLE\.COM\/US|APPLE STORE|TIKTOK SHOP|TEMU|SHEIN|EBAY|ETSY|IKEA|NIKE|H&M|UNIQLO|OLD NAVY|MARSHALLS|TJ ?MAXX|ROSS|HOME DEPOT|LOWES|STAPLES|BOOK|GREAT CLIPS/]];
  // Only a suggestion. The student always confirms it.
  function guess(store, text, cents) {
    const t = P.tidy(text), hit = GUESSES.find(([c, re]) => (re.test(store) || re.test(t)) && !(c === "Income" && cents < 0));
    return hit ? hit[0] : cents > 0 ? "Transfers" : "";
  }

  const open = book => {
    const charges = [];
    for (const [account, rows] of Object.entries(book.accounts)) {
      const seen = {};
      for (const [date, text, cents] of rows) {
        const k = [account, date, text, cents].join("|"), n = (seen[k] = (seen[k] || 0) + 1);
        charges.push({ id: `${k}|${n}`, account, date, text, cents, store: P.storeKey(text), month: date.slice(0, 7) });
      }
    }
    charges.sort((a, b) => cmp(a.date, b.date));
    charges.forEach((c, i) => (c.line = i + 1));
    const history = charges.filter(c => book.answers[c.id]).map(c => ({ date: c.date, store: c.store, cents: c.cents, category: book.answers[c.id] })), left = [];
    for (const c of charges) {
      const own = book.answers[c.id], d = own ? null : P.settleWithoutModel(c, history);
      if (own) Object.assign(c, { category: own, by: "you", reason: "You picked this." });
      else if (d) Object.assign(c, { category: d.category, by: d.by, reason: d.reason, suggestion: d.suggestion });
      else if (book.model[c.id]) { const m = P.checkAnswer(c, book.model[c.id], history); Object.assign(c, { category: m.category, by: m.by, reason: m.reason, suggestion: m.suggestion }); }
      else { left.push(c); Object.assign(c, { category: "", by: "ask", reason: "new for the app", suggestion: "" }); }
      if (!c.category) {
        const past = history.filter(p => p.store === c.store).sort((a, b) => Math.abs(a.cents - c.cents) - Math.abs(b.cents - c.cents))[0];
        c.suggestion = c.suggestion || (past && past.category) || guess(c.store, c.text, c.cents);
        if (c.suggestion && Math.abs(c.cents) < (book.ask_from || 0)) Object.assign(c, { category: c.suggestion, by: "small", reason: `Below ${P.dollars(book.ask_from, false)}, so the app used its best guess, like you asked.` });
      }
    }
    const today = charges.length ? charges[charges.length - 1].date : "", rows = charges.map(c => ({ date: c.date, store: c.store, cents: c.cents, category: c.category }));
    return { charges, history, left, today, rows, questions: charges.filter(c => !c.category).reverse(), plan: charges.length ? Plan.makePlan(rows, book.settings, today) : null };
  };

  // Stores that still need a category, with the best guess, for the first setup. Stores with many kinds of things are listed charge by charge later.
  function storesToSort(view) {
    const g = new Map();
    for (const c of view.charges) if (!c.category) g.set(c.store, [...(g.get(c.store) || []), c]);
    return [...g].map(([store, list]) => ({ store, name: Plan.niceName(store), charges: list, count: list.length, cents: list.reduce((t, c) => t + c.cents, 0), guess: list[0].suggestion, mixed: P.isMixed(store) }))
      .sort((a, b) => Math.abs(b.cents) - Math.abs(a.cents) || cmp(a.store, b.store));
  }
  function answer(book, ids, category) {
    if (category && !P.CATEGORIES.includes(category)) throw new Error(`${category} is not one of the categories: ${P.CATEGORIES.join(", ")}`);
    for (const id of ids) if (category) book.answers[id] = category; else delete book.answers[id];
  }

  // The prompt for a language model, and what comes back. This is the same prompt that we tested.
  const sortPrompt = (view, hide = []) => P.buildPrompt(view.left, view.history, hide);
  function saveReply(book, view, reply) {
    const a = P.readReply(reply, view.left.length);
    view.left.forEach((c, i) => { if (a[i + 1]) book.model[c.id] = a[i + 1]; });
    return Object.values(a).filter(Boolean).length;
  }

  // ---------- questions in words, answered by code ----------
  const when = d => new Date(d + "T00:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", timeZone: "UTC" });
  const priceIn = q => { const m = /\$\s?(\d[\d,]*(?:\.\d{1,2})?)/.exec(q) || /\b(\d[\d,]*(?:\.\d{1,2})?)\s*(?:dollars|bucks)\b/i.exec(q) || /\b(?:afford|buy|spend|for|costs?)\s+(?:an?\s+)?(\d[\d,]*(?:\.\d{1,2})?)\b/i.exec(q); return m ? Math.round(parseFloat(m[1].replace(/,/g, "")) * 100) : 0; };
  function reply(view, question) {
    const p = view.plan, q = question.toLowerCase(), $ = Plan.money, price = priceIn(question), month = new Date(p.month + "-01T00:00:00Z").toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
    if (/invest|crypto|bitcoin|stock|loan|borrow|payday|tax(es)?\b/.test(q)) return "The app cannot give advice about investing, borrowing or taxes. The campus financial aid office or a licensed advisor can help with that.";
    const last = Plan.monthPlus(p.month, -1), lastName = new Date(last + "-01T00:00:00Z").toLocaleDateString("en-US", { month: "long", timeZone: "UTC" });
    if (price && /afford|buy|spend|get|okay|ok |can i|costs?/.test(q)) {
      const a = Plan.afford(p, price);
      return a.after < 0 ? `Not this month. You have ${$(a.left)} left until ${when(p.end)}, so ${$(price)} would put you ${$(-a.after)} over your budget.`
        : `${a.answer === "tight" ? "You can, but it will be tight" : "Yes"}. You have ${$(a.left)} left until ${when(p.end)}. After ${$(price)} you would have ${$(a.after)}${a.per_day ? `, which is ${$(a.per_day)} a day for ${a.days} days` : ""}.`;
    }
    if (/subscription|cancel/.test(q)) {
      const subs = p.payments.filter(x => x.kind === "subscription"), t = subs.reduce((s, x) => s + x.cents, 0);
      return subs.length ? `You pay ${$(t)} a month for ${subs.length} subscriptions, which is ${$(t * 12)} a year: ${subs.sort((a, b) => b.cents - a.cents).map(x => `${Plan.niceName(x.store)} ${$(x.cents)}`).join(", ")}.` : "We found no subscriptions in your files.";
    }
    if (/\bbills?\b|\brent\b|\bdue\b/.test(q)) {
      const next = p.payments.filter(x => x.next > p.today).slice(0, 6);
      return next.length ? `Your next payments are ${next.map(x => `${Plan.niceName(x.store)} ${$(x.cents)} on ${when(x.next)}`).join(", ")}.` : "We found no monthly payments in your files yet. We need at least two months to see them.";
    }
    if (/goal|trip|save up|saving for/.test(q)) return p.goal ? `You need ${$(p.goal)} a month for ${p.settings.goal_name || "your goal"}. You have ${$(p.settings.goal_saved)} of ${$(p.settings.goal_cents)}. This month's budget already puts ${$(p.saving)} aside.` : "You have not set a goal yet. You can add one on the Budget page.";
    if (/run out|lowest|overdra|enough|balance|until pay/.test(q)) return p.forecast ? `With your usual spending the lowest point in the next 30 days is ${$(p.forecast.low_usual[1])} on ${when(p.forecast.low_usual[0])}. If you stay in your budget it is ${$(p.forecast.low_budget[1])}.` : "We need to know what is in your account today. You can type it in on the Bills page.";
    if (/cut|save|less|spend too much|where can/.test(q)) {
      const w = Plan.waysToSave(view.rows, p).slice(0, 3).map(([k, c, more]) => (k === "subscriptions" ? `your subscriptions cost ${$(c)} a month` : k === "delivery" ? `you spent ${$(c)} on ${more} food deliveries last month` : k === "fees" ? `you paid ${$(more)} in bank fees` : `${more} is ${$(c)} above what you usually spend by this day`));
      return w.length ? `These are the biggest things we see: ${w.join(", ")}.` : "We do not see anything that stands out this month.";
    }
    const words = q.replace(/[^a-z0-9&' -]/g, " ").split(/\s+/).filter(w => w.length > 2), spentIn = (test, m) => view.charges.filter(c => c.month === m && c.cents < 0 && test(c)), total = a => -a.reduce((t, c) => t + c.cents, 0);
    const cat = P.CATEGORIES.find(c => q.includes(c.toLowerCase())) || (/food|eat|restaurant/.test(q) ? "Dining" : /grocer/.test(q) ? "Groceries" : /bus|gas|uber|ride/.test(q) ? "Transport" : null);
    const store = [...new Set(view.charges.map(c => c.store))].find(s => { const n = Plan.niceName(s).toLowerCase().split(" ")[0]; return n.length > 2 && words.includes(n); });
    if (store || cat) {
      const test = store ? c => Plan.niceName(c.store).split(" ")[0] === Plan.niceName(store).split(" ")[0] : c => c.category === cat, a = spentIn(test, p.month), b = spentIn(test, last), name = store ? Plan.niceName(store).split(" ")[0] : cat;
      const b2 = !store && p.budget[cat] ? ` Your budget for it is ${$(p.budget[cat])}.` : "";
      return `You spent ${$(total(a))} on ${name} in ${month} so far, in ${a.length} charge${a.length === 1 ? "" : "s"}. In ${lastName} it was ${$(total(b))} in ${b.length}.${b2}`;
    }
    if (/left|how much|budget|how am i|doing/.test(q)) return `You have ${$(p.left)} left to spend until ${when(p.end)}${p.left > 0 ? `, which is ${$(p.left_per_day)} a day` : ""}. You spent ${$(p.spent_total)} so far without bills. Usually it is ${$(p.usual_by_now_total)} by now.`;
    return null;
  }

  return { empty, linesFromPdf, readStatement, addRows, addCsv, addPdf, guess, open, storesToSort, answer, sortPrompt, saveReply, reply, priceIn, when };
})(typeof Pipeline !== "undefined" ? Pipeline : require("./pipeline.js"), typeof Plan !== "undefined" ? Plan : require("./plan.js"));
if (typeof module !== "undefined") module.exports = Book;
