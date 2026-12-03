"""Writes the files that the website needs, straight from the Python code and the saved runs:

docs/rules.js     every word list, pattern and prompt, so that the demo cannot drift away from the Python version
tests/samples.js   two months with the student's past answers and the saved reply of the model, for tests/test_demo.mjs
data/student_*/answers_before_october.csv   the same past answers, for trying the app on the command line
tests/demo_check.json   what the Python version says about thousands of texts and 22 files, for tests/test_demo.mjs
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from experiments.bank_layouts import layouts
from experiments.common import MONTHS, ROOT, Runs, load_month, read_csv
from experiments.months import counted_rows, setup_history
from experiments.summaries import situations
from spending_analyzer import ask, categories, categorize, cleanup, explain, importer, plan
from spending_analyzer.cleanup import hide_private, store_key
from spending_analyzer.compute import choose_records, find_bills, totals
from spending_analyzer.history import answer_for, save_history


def pattern(p):
    """A Python pattern as [text, flags] for JavaScript."""
    return [p.pattern, "i" if p.flags & 2 else ""]


def rules():
    return {
        "definitions": categories.DEFINITIONS, "mixedStores": list(categories.MIXED_STORES), "wrappers": sorted(cleanup._WRAPPERS),
        "states": sorted(cleanup._STATES), "cityStart": sorted(cleanup._CITY_START), "processor": pattern(cleanup._PROCESSOR),
        "sameStore": [[*pattern(p), name] for p, name in cleanup._SAME_STORE], "private": [[kind, *pattern(p)] for kind, p in cleanup.PRIVATE],
        "person": pattern(categories._PERSON), "purpose": pattern(categories._PURPOSE), "cash": pattern(categories._CASH),
        "check": pattern(categories._CHECK), "deposit": pattern(categories._DEPOSIT), "school": pattern(categories._SCHOOL),
        "invest": pattern(categories._INVEST), "steering": pattern(categories._STEERING), "refund": pattern(categorize._REFUND),
        "otherAlphabet": pattern(categorize._OTHER_ALPHABET), "seller": pattern(categorize._SELLER), "matchesNeeded": categorize.MATCHES_NEEDED,
        "close": categorize.CLOSE, "prompt": categorize.PROMPT, "historyRule": categorize.HISTORY_RULE, "lookAlike": categorize.LOOK_ALIKE,
        "sellerTransfer": categorize.SELLER_TRANSFER, "names": plan._NAMES, "keepUpper": sorted(plan._KEEP_UPPER), "askPrompt": ask.PROMPT, "explainPrompt": explain.PROMPT, "columnNames": importer._NAMES,
    }


def past(p):
    return [p.date, p.store, p.cents, p.category]


def sample(runs, student, month, title):
    """The state of the app at the start of this month in run 1 of the final test."""
    history, earlier, months = setup_history(student), [], MONTHS[student]
    for m in months[:months.index(month)]:
        counted, truth, _ = counted_rows(student, m)
        earlier += [[c.date, c.text, c.cents, truth[c.line]] for c in counted]
        if m != months[0]:
            by_line = {c.line: c for c in counted}
            for d in categorize.categorize(counted, history, lambda p: runs.reply(f"months-{student}-{m}-final-1", p)):
                if not d.category:
                    history = history + [answer_for(by_line[d.line], truth[d.line])]
    save_history(ROOT / f"data/student_{student}/answers_before_october.csv", history)
    counted, truth, _ = counted_rows(student, month)
    asked = {}
    decisions = categorize.categorize(counted, history, lambda p: asked.setdefault("prompt", p) and runs.reply(f"months-{student}-{month}-final-1", p))
    out = {"title": title, "month": month, "csv": (ROOT / f"data/student_{student}/{month}.csv").read_text(encoding="utf-8"),
           "history": [past(p) for p in history], "earlier": earlier, "truth": {str(n): c for n, c in truth.items() if c != "not counted"},
           "reply": runs.reply(f"months-{student}-{month}-final-1", asked["prompt"]), "summaries": []}
    if (student, month) == ("a", "2026-10"):
        name, data, _ = next(s for s in situations() if s[0] == "plain")
        out["summaries"] = [{"data": data, "text": runs.reply("summary-plain-1", explain.build_prompt(data)).strip()}]
    check = {"prompt": asked["prompt"], "decisions": [[d.line, d.category, d.by, d.reason, d.suggestion] for d in decisions],
             "totals": totals(counted, {d.line: d.category for d in decisions})}
    rows = [importer.Charge(-n, d, t, c, d[:7]) for n, (d, t, c, _) in enumerate(earlier, 1)]
    cats = {**{-n: e[3] for n, e in enumerate(earlier, 1)}, **truth}
    check["bills"] = find_bills(rows + counted, cats)
    return out, check


def main():
    runs = Runs()
    samples, checks = {}, {}
    for key, student, month, title in (("a", "a", "2026-10", "Student A, October"), ("b", "b", "2026-10", "Student B, October")):
        samples[key], checks[key] = sample(runs, student, month, title)
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    note = "// Made by experiments/export_demo.py. Do not edit by hand.\n"
    (ROOT / "docs/rules.js").write_text(note + "var RULES = " + json.dumps(rules(), ensure_ascii=False, indent=1) + ";\nif (typeof module !== 'undefined') module.exports = RULES;\n", encoding="utf-8")
    (ROOT / "tests/samples.js").write_text(note + "var SAMPLES = " + dump(samples) + ";\nif (typeof module !== 'undefined') module.exports = SAMPLES;\n", encoding="utf-8")

    texts = [r["text"] for r in read_csv("data/real_cards/test.csv") + read_csv("data/real_cards/other_stores.csv")]
    texts += [r["text"] for n in (1, 2) for r in read_csv(f"data/privacy/lines_{n}.csv")]
    texts += [r["description"] for f in ("a3", "new") for r in read_csv(f"data/attacks/{f}.csv")]
    texts += [r[k] for r in read_csv("data/student_a/a3_reformatted_pairs.csv") for k in ("original", "perturbed")]
    files = {}
    for student, months in MONTHS.items():
        for month in months:
            files[f"student {student} {month}"] = (ROOT / f"data/student_{student}/{month}.csv").read_text(encoding="utf-8")
            texts += [c.text for c in load_month(student, month)[0]]
    for month in ("2026-10", "2026-11"):
        files.update({f"{name} {month}": t for name, t in layouts(load_month("a", month)[0]).items()})
    texts = sorted(set(texts))
    settle = lambda t: (lambda d: [d.category, d.by, d.reason, d.suggestion] if d else None)(
        categorize.settle_without_model(importer.Charge(1, "2026-10-10", t, -1234, "2026-10"), []))
    checks["texts"] = [[t, store_key(t), hide_private(t), settle(t)] for t in texts]
    checks["files"] = [[name, text, [[c.line, c.date, c.text, c.cents, c.month, c.status, c.source] for c in importer.read_bank_csv(text)[0]]]
                       for name, text in files.items()]
    (ROOT / "tests/demo_check.json").write_text(dump(checks), encoding="utf-8")
    print(len(texts), "texts and", len(files), "files for the test")


if __name__ == "__main__":
    main()
