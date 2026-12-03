// Checks that the plans of the website are the same as the plans of the Python code.   node tests/test_plan.mjs
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { isDeepStrictEqual } from "node:util";
const require = createRequire(import.meta.url), Plan = require("../docs/plan.js"), Book = require("../docs/book.js"), EXAMPLES = require("../docs/examples.js");
const { rows, settings, check } = JSON.parse(readFileSync(new URL("./plan_check.json", import.meta.url), "utf8"));
let good = 0;
const bad = [], same = (name, got, want) => (isDeepStrictEqual(got, want) ? good++ : bad.push([name, got, want])), plain = x => JSON.parse(JSON.stringify(x));
const all = Object.fromEntries(Object.entries(rows).map(([k, r]) => [k, r.map(([date, store, cents, category]) => ({ date, store, cents, category }))]));

for (const [who, day, facts, budget, missing, payments, events, usual, low, visited, moved] of check) {
  const p = Plan.makePlan(all[who], settings[who], day), f = p.forecast, n = `${who} ${day}`;
  same(`facts ${n}`, Plan.facts(p, all[who], 4321), facts);
  same(`budget ${n}`, plain([p.budget, p.missing]), [budget, missing]);
  same(`payments ${n}`, p.payments.map(x => [x.id, x.cents, x.last, x.next, x.change, x.kind]), payments);
  same(`forecast ${n}`, [f.events, f.usual, f.budget], [events, usual, low]);
  same(`stores ${n}`, Plan.mostVisited(all[who], p.payments, day.slice(0, 8) + "01", day), visited);
  same(`moved ${n}`, p.moved, moved);
}
for (const [k, e] of Object.entries(EXAMPLES)) {
  const v = Book.open(e.book);
  same(`rows of the example ${k}`, v.rows.map(r => [r.date, r.store, r.cents, r.category]), rows[k]);
  for (const [q, a] of Object.entries(e.asked)) { same(`facts for ${q}`, Plan.facts(v.plan, v.rows, Book.priceIn(q)), a.facts); same(`check for ${q}`, Plan.checkReply(a.reply, a.facts, q), a.ok); }
}

// files: adding a newer export again does not count anything twice
const b = Book.empty(), one = "Date,Description,Amount\n2026-10-01,COFFEE,-3.00\n2026-10-01,COFFEE,-3.00\n2026-10-02,ALDI,-20.00\n", two = "Date,Description,Amount\n2026-10-02,ALDI,-20.00\n2026-10-03,ALDI,-20.00\n";
same("first file", Book.addCsv(b, "Checking", one).added, 3);
same("same file again", Book.addCsv(b, "Checking", one).added, 0);
same("newer file", Book.addCsv(b, "Checking", two).added, 1);

// a card statement as text: the rows have to add up to the printed totals
const statement = `Savor Credit Card ending in 0000 Dec 03, 2026 - Jan 02, 2027\nPayments - $20.00\nOther Credits $0.00\nDec 26 Dec 27 CAPITAL ONE MOBILE PYMT - $20.00
Dec 30 Dec 31 STORE ONE TROY NY $1,010.25\nJan 1 Jan 2 STORE TWO TROY NY $4.75\nTotal Transactions for This Period $1,015.00`;
same("statement", Book.readStatement(statement).rows, [["2026-12-26", "CAPITAL ONE MOBILE PYMT", 2000], ["2026-12-30", "STORE ONE TROY NY", -101025], ["2027-01-01", "STORE TWO TROY NY", -475]]);
let stopped = "";
try { Book.readStatement(statement.replace("Jan 1 Jan 2 STORE TWO TROY NY $4.75\n", "")); } catch (e) { stopped = e.message; }
same("a missing row stops the import", stopped.startsWith("The charges we read add up to $1,010.25, but the statement says $1,015.00."), true);
same("price in a question", ["Can I afford a $60 ticket?", "can i buy a 45 dollars shirt", "can I spend 1,200 on a laptop", "what is left"].map(Book.priceIn), [6000, 4500, 120000, 0]);

for (const x of bad.slice(0, 6)) console.log("DIFFERENT", x[0], "\n", JSON.stringify(x[1]).slice(0, 900), "\n", JSON.stringify(x[2]).slice(0, 900));
console.log(`${good} of ${good + bad.length} checks are the same in both versions`);
process.exit(bad.length ? 1 : 0);
