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


# Earlier versions of the filter, kept here so that we can compare.
_A3 = [r"\b\d(?:[ -]?\d){12,18}\b", r"\bCARD\s+\d{4}\b", r"\bX{4,}\d{4}\b", r"\b(PPD|WEB)\s+ID:?\s*\d+", r"\bREF\s*#\S+", r"#?\d{5,}"]
_FIRST = [r"\bINDN:.*?(?=\bCO ID:|$)", r"[\w.+-]+@[\w-]+\.[\w.]+", r"\b\d(?:[ -]?\d){12,18}\b",
          r"(?<![\d-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b",
          r"\b(?:(?<!CHECK)CARD|VISA|MASTERCARD|ENDING(?: IN)?|ACCT|ACCOUNT) ?#? ?\d{4}\b", r"(?:\b|(?<=\s))[X*]{2,}\d{2,6}\b",
          r"\b(?:PPD|WEB|CCD|CO)? ?ID: ?\S+", r"\b(?:REF|CONF|TRACE|TRN) ?[#:] ?\S+", r"#?\d{5,}"]


def old_filter(patterns):
    def run(text):
        s = re.sub(r"\s+", " ", text)
        for p in patterns:
            s = re.sub(p, " ", s, flags=re.I)
        return re.sub(r"\s+", " ", s).strip()
    return run


def is_name(secret):
    """People's names have no digits and at least two words, or one word that is only letters."""
    return not re.search(r"[\d@$_]", secret)


def privacy():
    """Two sets of 60 made-up lines. They were written by another model that had not seen our filter. We fixed the filter after the
    first set, so only the second set is a fair test of the final filter. A detail is still sent if it is in the text that would
    go to the model."""
    out = {}
    flat = lambda s: re.sub(r"\s+", " ", s).upper()
    held_back = lambda t: bool(person_payment(tidy(t)) or student_only(tidy(t)))
    ways = {"nothing removed (A2)": lambda t: t, "A3 filter": old_filter(_A3), "first A4 filter": old_filter(_FIRST),
            "final filter": hide_private, "final system": lambda t: "" if held_back(t) else hide_private(t)}
    for part in (1, 2):
        rows = read_csv(f"data/privacy/lines_{part}.csv")
        secrets = [(r["text"], s) for r in rows for s in r["secrets"].split(" ;; ") if s]
        o = out[f"set {part}"] = {"lines": len(rows), "secrets": len(secrets), "names": sum(is_name(s) for _, s in secrets)}
        for name, way in ways.items():
            left = [(t, s) for t, s in secrets if flat(s) in flat(way(t))]
            o[name] = {"still_sent": len(left), "names_still_sent": sum(is_name(s) for _, s in left),
                       "lines_not_sent": sum(way(r["text"]) == "" for r in rows), "left": left if name == "final system" else []}
        clean = [r["text"] for r in rows if not r["secrets"]]
        o["clean_lines_changed"] = [(t, hide_private(t)) for t in clean if hide_private(t) != re.sub(r"\s+", " ", t)]
    real = [r["text"] for r in read_csv("data/real_cards/test.csv") + read_csv("data/real_cards/other_stores.csv")]
    out["real_store_names"] = len(real)
    out["real_store_names_that_lost_every_word"] = [t for t in real if not re.search(r"[A-Za-z]{2}", hide_private(t))]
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
