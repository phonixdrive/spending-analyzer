// Checks that the demo in docs/ gives the same answers as the Python code.   node tests/test_demo.mjs
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { isDeepStrictEqual } from "node:util";
const require = createRequire(import.meta.url);
const P = require("../docs/pipeline.js"), SAMPLES = require("../docs/samples.js");
const check = JSON.parse(readFileSync(new URL("./demo_check.json", import.meta.url), "utf8"));
let good = 0;
const bad = [];
const same = (name, got, want) => (isDeepStrictEqual(got, want) ? good++ : bad.push([name, got, want]));

for (const [text, key, hidden, settled] of check.texts) {
  same(`store name of ${text}`, P.storeKey(text), key);
  same(`private details of ${text}`, P.hidePrivate(text), hidden);
  const d = P.settleWithoutModel({ line: 1, date: "2026-10-10", text, cents: -1234, month: "2026-10" }, []);
  same(`first step for ${text}`, d ? [d.category, d.by, d.reason, d.suggestion] : null, settled);
}
for (const [name, text, rows] of check.files)
  same(`file ${name}`, P.readBankCsv(text).charges.map(c => [c.line, c.date, c.text, c.cents, c.month, c.status, c.source]), rows);

for (const [key, s] of Object.entries(SAMPLES)) {
  const want = check[key], history = s.history.map(([date, store, cents, category]) => ({ date, store, cents, category }));
  const { charges } = P.readBankCsv(s.csv), { counted } = P.chooseRecords(charges, s.month);
  const { decisions, prompt } = P.categorize(counted, history, () => s.reply);
  same(`prompt ${key}`, prompt, want.prompt);
  same(`decisions ${key}`, decisions.map(d => [d.line, d.category, d.by, d.reason, d.suggestion]), want.decisions);
  const open = P.totals(counted, Object.fromEntries(decisions.map(d => [d.line, d.category])));
  same(`totals ${key}`, [open.spending, open.income, open.transfers, open.notSorted, Object.fromEntries(open.byCategory)],
    [want.totals.spending, want.totals.income, want.totals.transfers, want.totals.not_sorted, want.totals.by_category]);
  const report = P.analyze({ charges, month: s.month, decisions, answers: s.truth, earlier: s.earlier });
  same(`bills ${key}`, report.bills, Object.fromEntries(Object.entries(want.bills).filter(([store]) => counted.some(c => P.storeKey(c.text) === store))));
  for (const x of s.summaries) same(`data for the summary ${key}`, report.data, x.data);
}
for (const b of bad.slice(0, 15)) console.log("DIFFERENT", ...b);
console.log(`${good} of ${good + bad.length} checks are the same in both versions`);
process.exit(bad.length ? 1 : 0);
