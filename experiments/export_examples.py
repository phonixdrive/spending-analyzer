"""Writes docs/examples.js: the three example students of the website and the connector, in the same format as a student's own saved file.

Example student   data/example, a changed copy of real card statements with an added checking account (see data/README.md)
Student A and B   the made-up students from our tests, up to the middle of November

The example student's answers from before November are saved. November is sorted like it would be for a real student: past answers first, then the
saved reply of the language model, then questions.
"""

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from experiments.common import MONTHS, ROOT, Runs
from experiments.months import counted_rows, setup_history
from spending_analyzer import ask, categorize, plan
from spending_analyzer.cleanup import store_key
from spending_analyzer.history import answer_for
from spending_analyzer.importer import Charge, read_bank_csv

NOVEMBER = "2026-11-01"
SETTINGS = {
    "example": {"balance": 118000, "goal_name": "Spring break trip", "goal_cents": 60000, "goal_saved": 18000, "goal_date": "2027-03-12"},
    "a": {"other_money": 210000, "other_day": 5, "balance": 134000, "goal_name": "New laptop", "goal_cents": 80000, "goal_saved": 30000, "goal_date": "2027-05-01"},
    "b": {"other_money": 110000, "other_day": 3, "balance": 125000, "goal_name": "Trip home", "goal_cents": 45000, "goal_saved": 15000, "goal_date": "2027-03-20"},
}
QUESTIONS = ["Can I afford a $60 concert ticket this weekend?", "Will I have enough for rent on December 1?", "Where can I cut back without changing too much?",
             "Am I on track for my spring break trip?", "Why is my grocery spending so high this month?", "What do my subscriptions cost me?"]


def add_ids(account, rows):
    """rows: (date, text, cents). The same ids as in docs/book.js."""
    seen, out = {}, []
    for d, t, c in rows:
        k = f"{account}|{d}|{t}|{c}"
        seen[k] = seen.get(k, 0) + 1
        out.append(f"{k}|{seen[k]}")
    return out


def example_book():
    book = {"app": "spending-analyzer", "version": 2, "accounts": {}, "answers": {}, "model": {}, "settings": SETTINGS["example"], "ask_from": 0}
    with open(ROOT / "data/example/answers.csv", encoding="utf-8") as f:
        truth = {(r["account"], int(r["line"])): r["category"] for r in csv.DictReader(f)}
    charges, names = [], {"card": "Credit card", "checking": "Checking"}
    for key, account in names.items():
        rows, _ = read_bank_csv((ROOT / f"data/example/{key}.csv").read_text(encoding="utf-8"))
        rows.sort(key=lambda c: c.date)
        ids = add_ids(account, [(c.date, c.text, c.cents) for c in rows])
        book["accounts"][account] = [[c.date, c.text, c.cents] for c in rows]
        charges += [(c, i, truth[key, c.line]) for c, i in zip(rows, ids)]
    charges.sort(key=lambda x: x[0].date)
    book["answers"] = {i: cat for c, i, cat in charges if c.date < NOVEMBER}
    history = [answer_for(c, cat) for c, _, cat in charges if c.date < NOVEMBER]
    left = [(c, i) for c, i, _ in charges if c.date >= NOVEMBER and categorize.settle_without_model(c, history) is None]
    prompt, reply = categorize.build_prompt([c for c, _ in left], history), ROOT / "data/example/sort_reply.txt"
    (ROOT / "data/example/sort_prompt.txt").write_text(prompt, encoding="utf-8")
    if reply.exists():
        for n, a in categorize.read_reply(reply.read_text(encoding="utf-8"), len(left)).items():
            if a:
                book["model"][left[n - 1][1]] = list(a)
    rows = []
    for c, i, cat in charges:
        d = categorize.settle_without_model(c, history) or categorize.check_answer(c, tuple(book["model"][i]) if i in book["model"] else None, history)
        rows.append(plan.Row(c.date, store_key(c.text), c.cents, book["answers"].get(i) or d.category))
    return book, rows, [cat for _, _, cat in charges]


def test_student(student):
    """Everything is answered until November. In November only the charges are open that were questions in run 1 of the final test."""
    runs, months = Runs(), MONTHS[student]
    end, account = {"a": "2026-11-15", "b": "2026-11-16"}[student], "Checking"
    book = {"app": "spending-analyzer", "version": 2, "accounts": {}, "answers": {}, "model": {}, "settings": SETTINGS[student], "ask_from": 0}
    history, rows, ask_lines = setup_history(student), [], set()
    for m in months:
        counted, truth, _ = counted_rows(student, m)
        by_line = {c.line: c for c in counted}
        if m != months[0]:
            for d in categorize.categorize(counted, history, lambda p: runs.reply(f"months-{student}-{m}-final-1", p)):
                if not d.category:
                    history = history + [answer_for(by_line[d.line], truth[d.line])]
                    ask_lines.add((m, d.line))
        rows += [(c.date, c.text, c.cents, truth[c.line], (m, c.line) in ask_lines and m == "2026-11") for c in counted if c.date <= end]
    rows.sort(key=lambda r: r[0])
    ids = add_ids(account, [r[:3] for r in rows])
    book["accounts"][account] = [list(r[:3]) for r in rows]
    book["answers"] = {i: r[3] for i, r in zip(ids, rows) if not r[4]}
    return book, [plan.Row(r[0], store_key(r[1]), r[2], "" if r[4] else r[3]) for r in rows]


def main():
    example, rows, truth = example_book()
    plans = {"example": (rows, SETTINGS["example"]), **{s: (None, SETTINGS[s]) for s in "ab"}}
    books = {"example": example}
    for s in "ab":
        books[s], r = test_student(s)
        plans[s] = (r, SETTINGS[s])
    replies = ROOT / "data/example/ask_replies.json"
    saved = json.loads(replies.read_text(encoding="utf-8")) if replies.exists() else {}
    today = max(r.date for r in rows)
    p, asked, prompts = plan.make_plan(rows, plan.Settings(**SETTINGS["example"]), today), {}, {}
    for q in QUESTIONS:
        text = ask.facts(p, rows, 6000 if "$60" in q else 0)
        prompts[q] = ask.build_prompt(text, q)
        if q in saved:
            asked[q] = {"facts": text, "reply": saved[q], "ok": ask.check(saved[q], text, q)}
    (ROOT / "data/example/ask_prompts.json").write_text(json.dumps(prompts, indent=1), encoding="utf-8")
    title = {"example": "Example student", "a": "Student A", "b": "Student B"}
    out = {k: {"title": title[k], "book": b, "asked": asked if k == "example" else {}} for k, b in books.items()}
    note = "// Made by experiments/export_examples.py. Do not edit by hand.\n"
    (ROOT / "docs/examples.js").write_text(note + "var EXAMPLES = " + json.dumps(out, separators=(",", ":")) + ";\nif (typeof module !== 'undefined') module.exports = EXAMPLES;\n", encoding="utf-8")

    # what the Python version says, for tests/test_plan.mjs
    check = []
    for k, (r, s) in plans.items():
        for day in sorted({x.date for x in r}):
            if day < "2026-08-10":
                continue
            settings = plan.Settings(**s)
            pl = plan.make_plan(r, settings, day)
            f = pl["forecast"]
            check.append([k, day, ask.facts(pl, r, 4321), pl["budget"], pl["missing"], [[x.id, x.cents, x.last, x.next, x.change, x.kind] for x in pl["payments"]],
                          [list(e) for e in f["events"]], f["usual"], f["budget"], [list(x) for x in plan.most_visited(r, pl["payments"], day[:8] + "01", day)], pl["moved"]])
    (ROOT / "tests/plan_check.json").write_text(json.dumps({"rows": {k: [[x.date, x.store, x.cents, x.category] for x in r] for k, (r, _) in plans.items()}, "settings": SETTINGS, "check": check},
                                                           separators=(",", ":")), encoding="utf-8")
    november = [(r, t) for r, t in zip(rows, truth) if r.date >= NOVEMBER]
    print(len(check), "plans for the test.", sum(not r.category for r, _ in november), "questions in November,", sum(r.category not in ("", t) for r, t in november), "sorted wrong")
    print("asked:", {q: a["ok"] for q, a in asked.items()})


if __name__ == "__main__":
    main()
