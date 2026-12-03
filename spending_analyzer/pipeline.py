"""Runs the whole month: choose the records, sort the charges, add them up, and explain the result."""

from .categorize import categorize
from .cleanup import store_key
from .compute import choose_records, find_bills, totals
from .explain import explain


def analyze(charges, month, history=(), ask_model=None, hide_words=(), answers=None, question="", earlier=(), write=True):
    """charges: rows from importer.read_bank_csv. answers: {line: category} for questions the student already answered.
    earlier: (charge, category) pairs from past months, used to find monthly bills.
    Returns a dict with everything the student sees."""
    counted, left_out = choose_records(charges, month)
    decisions = categorize(counted, list(history), ask_model, hide_words)
    category_of = {d.line: d.category for d in decisions}
    category_of.update(answers or {})
    open_questions = [d for d in decisions if not category_of[d.line]]

    # Bills need more than one month, so earlier charges are put in front with their own line numbers.
    shifted = [c.__class__(-n, c.date, c.text, c.cents, c.month, c.status, c.source) for n, (c, _) in enumerate(earlier, 1)]
    bill_category = {**{-n: cat for n, (_, cat) in enumerate(earlier, 1)}, **category_of}
    bills = find_bills(shifted + counted, bill_category)
    this_month = {store_key(c.text) for c in counted}

    report = {
        "month": month, "decisions": decisions, "category_of": category_of, "counted": counted, "left_out": left_out,
        "totals": totals(counted, category_of), "questions": len(open_questions), "open_questions": open_questions,
        "bills": {s: v for s, v in bills.items() if s in this_month},
    }
    spending = [c for c in counted if c.cents < 0 and category_of[c.line] not in ("", "Income", "Transfers")]
    report["largest"] = [(store_key(c.text), -c.cents) for c in sorted(spending, key=lambda c: c.cents)[:3]]
    if write:
        report["summary"], report["summary_by"] = explain(month, report, ask_model, question)
    return report
