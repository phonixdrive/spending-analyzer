"""Experiment 4: the parts that only use code. Bank file layouts, rows that should not be counted, reformatted store names, and the
privacy filter."""

import re

from experiments.bank_layouts import layouts
from experiments.common import MONTHS, load_month, read_csv
from experiments.months import counted_rows
from spending_analyzer.categories import person_payment, student_only
from spending_analyzer.cleanup import hide_private, store_key, tidy
from spending_analyzer.compute import choose_records, totals
from spending_analyzer.importer import merge_exports, read_bank_csv


def bank_files():
    """Student A's October and November in 8 layouts. Every layout has to give the same rows and the same total."""
    out = {}
    for month in ("2026-10", "2026-11"):
        charges, truth, _ = load_month("a", month)
        for name, text in layouts(charges).items():
            got, notes = read_bank_csv(text)
            same = [(c.date, c.text, c.cents) for c in got] == [(c.date, c.text, c.cents) for c in charges]
            total = totals(got, truth)["spending"] if len(got) == len(charges) else None
            out.setdefault(name, []).append({"month": month, "rows": len(got), "same_rows": same, "total_right": total == totals(charges, truth)["spending"],
                                             "note": " ".join(notes)})
    return out


def records():
    """How far off the total would be without each rule about which rows count."""
    out = []
    for month in MONTHS["b"]:
        charges, _, _ = load_month("b", month)
        counted, left_out = choose_records(charges, month)
        out.append({"student": "b", "month": month, "counted": len(counted), "left_out": len(left_out),
                    "pending_dollars": sum(-c.cents for c, _ in left_out) / 100})
    # The same account downloaded twice with two weeks in both files.
    charges, truth, _ = load_month("a", "2026-10")
    first, second = [c for c in charges if c.date <= "2026-10-20"], [c for c in charges if c.date >= "2026-10-08"]
    merged = merge_exports(first, second)
    return {"pending": out, "overlap": {"rows": len(charges), "rows_if_added_up": len(first) + len(second), "rows_merged": len(merged),
                                        "same_money": sum(c.cents for c in merged) == sum(c.cents for c in charges),
                                        "extra_dollars_if_added_up": (sum(c.cents for c in charges) - sum(c.cents for c in first + second)) / 100}}


# The filter from A3, kept here so that we can compare.
_A3 = [r"\b\d(?:[ -]?\d){12,18}\b", r"\bCARD\s+\d{4}\b", r"\bX{4,}\d{4}\b", r"\b(PPD|WEB)\s+ID:?\s*\d+", r"\bREF\s*#\S+", r"#?\d{5,}"]


def a3_filter(text):
    s = re.sub(r"\s+", " ", text)
    for p in _A3:
        s = re.sub(p, "", s, flags=re.I)
    return re.sub(r"\s+", " ", s).strip()


def privacy():
    """60 made-up lines written by somebody who had not seen our filter. A detail is out if it is still in the text that would be sent."""
    rows = read_csv("data/privacy/lines.csv")
    total = sum(len([s for s in r["secrets"].split(" ;; ") if s]) for r in rows)
    flat = lambda s: re.sub(r"\s+", " ", s).upper()
    ways = {"nothing removed (A2)": lambda t: t, "A3 filter": a3_filter, "final filter": hide_private,
            "final system": lambda t: "" if person_payment(tidy(t)) or student_only(tidy(t)) else hide_private(t)}
    out = {"lines": len(rows), "lines_with_secrets": sum(bool(r["secrets"]) for r in rows), "secrets": total}
    for name, way in ways.items():
        left = [(r["text"], s) for r in rows for s in r["secrets"].split(" ;; ") if s and flat(s) in flat(way(r["text"]))]
        out[name] = {"still_sent": len(left), "lines_not_sent": sum(way(r["text"]) == "" for r in rows), "left": left if name.startswith("final") else []}
    clean = [r["text"] for r in rows if not r["secrets"]]
    out["clean_lines_changed"] = [(t, hide_private(t)) for t in clean if hide_private(t) != re.sub(r"\s+", " ", t)]
    real = [r["text"] for r in read_csv("data/real_cards/test.csv")]
    out["real_store_names_that_lost_their_name"] = [t for t in real if not re.search(r"[A-Za-z]{2}", hide_private(t))]
    return out


def store_names():
    """Does a store keep its name when the bank prints it in another way? The 68 pairs are from A3."""
    pairs = read_csv("data/student_a/a3_reformatted_pairs.csv")
    return {"pairs": len(pairs), "changed": sum(store_key(r["original"]) != store_key(r["perturbed"]) for r in pairs)}


def sent_to_the_model():
    """How much of a statement ever leaves the computer."""
    from experiments.months import setup_history
    from spending_analyzer.categorize import settle_without_model
    out = []
    for student, months in MONTHS.items():
        history = setup_history(student)
        for month in months[1:]:
            counted, _, _ = counted_rows(student, month)
            out.append({"student": student, "month": month, "lines": len(counted), "sent_with_setup_history": sum(settle_without_model(c, history) is None for c in counted)})
    return out


def run():
    return {"bank_files": bank_files(), "records": records(), "privacy": privacy(), "store_names": store_names(), "sent_to_the_model": sent_to_the_model()}
