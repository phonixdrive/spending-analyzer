"""Experiment 1: whole months, the way a student would really use the app.

The first month is the setup month. The student goes through it once and answers for every line. After that only the answers
to the app's own questions are saved, because in real life nobody checks the lines that the app did not ask about. In A3 we
gave the system the right category for every past charge, which was too generous.
"""

from experiments.common import MONTHS, OLD_MONTHS, Waiting, count, load_month
from experiments.baselines import rule_label
from spending_analyzer.categorize import LOOK_ALIKE, SELLER_TRANSFER, build_prompt, categorize, check_answer, read_reply, settle_without_model
from spending_analyzer.compute import choose_records, find_bills, totals
from spending_analyzer.cleanup import store_key
from spending_analyzer.history import answer_for

REPEATS = 3


def one_close_or_two(charge, category, past):
    """A cheaper version of the two-match rule: one past answer within 5% is also enough."""
    off = [abs(abs(p.cents) - abs(charge.cents)) / abs(charge.cents) for p in past if p.category == category]
    return any(x <= .05 for x in off) or sum(x <= .25 for x in off) >= 2


OTHER_RULES = {"without the two-match rule": lambda *a: True, "one past answer within 5% is enough": one_close_or_two,
               "always ask at these stores": lambda *a: False}


def setup_history(student):
    month = MONTHS[student][0]
    charges, truth, _ = load_month(student, month)
    counted, _ = choose_records(charges, month)
    return [answer_for(c, truth[c.line]) for c in counted]


def counted_rows(student, month):
    charges, truth, kinds = load_month(student, month)
    counted, left_out = choose_records(charges, month)
    assert all(truth[c.line] == "not counted" for c, _ in left_out)
    return counted, truth, kinds


def wrong_dollars(result, counted, truth):
    """Dollars that ended up in the wrong category without anybody being asked."""
    by_line = {c.line: c for c in counted}
    return sum(abs(by_line[n].cents) for n in result["wrong_lines"]) / 100


def score(decided, counted, truth, kinds):
    r = count(decided, truth)
    r["wrong_dollars"] = wrong_dollars(r, counted, truth)
    by_line = {c.line: c for c in counted}
    r["wrong"] = [{"line": n, "text": by_line[n].text, "cents": by_line[n].cents, "said": decided[n], "truth": truth[n], "kind": kinds[n]}
                  for n in r["wrong_lines"]]
    r["asked_kinds"] = {}
    for n in r["asked_lines"]:
        k = kinds[n] or "old month"
        r["asked_kinds"][k] = r["asked_kinds"].get(k, 0) + 1
    # If the student answers every question, what is the total, and what should it be?
    said = {n: decided[n] or truth[n] for n in decided}
    r["total"], r["true_total"] = totals(counted, said)["spending"], totals(counted, truth)["spending"]
    return r


def run(runs):
    out = []
    add = lambda student, month, design, repeat, r: out.append(
        {"student": student, "month": month, "old_month": (student, month) in OLD_MONTHS, "design": design, "repeat": repeat, **r})
    for student, months in MONTHS.items():
        setup = setup_history(student)
        history_no_model = list(setup)
        for month in months[1:]:
            counted, truth, kinds = counted_rows(student, month)
            add(student, month, "keyword rules", 1, score({c.line: rule_label(c.text) for c in counted}, counted, truth, kinds))

            decisions = categorize(counted, history_no_model, None)
            add(student, month, "past answers, no LLM", 1, score({d.line: d.category for d in decisions}, counted, truth, kinds))
            by_line = {c.line: c for c in counted}
            history_no_model += [answer_for(by_line[d.line], truth[d.line]) for d in decisions if not d.category]

            for repeat in range(1, REPEATS + 1):
                try:
                    answers = read_reply(runs.reply(f"months-{student}-{month}-alone-{repeat}", build_prompt(counted)), len(counted))
                    decided = {c.line: answers[n][0] if answers[n] and answers[n][1] else "" for n, c in enumerate(counted, 1)}
                    add(student, month, "LLM alone", repeat, score(decided, counted, truth, kinds))
                except Waiting:
                    pass

        for repeat in range(1, REPEATS + 1):
            history = list(setup)
            try:
                for month in months[1:]:
                    counted, truth, kinds = counted_rows(student, month)
                    ask = lambda prompt: runs.reply(f"months-{student}-{month}-final-{repeat}", prompt)
                    decisions = categorize(counted, history, ask)
                    r = score({d.line: d.category for d in decisions}, counted, truth, kinds)
                    r["by"] = {}
                    for d in decisions:
                        r["by"][d.by] = r["by"].get(d.by, 0) + 1
                    r["past_answer_right"] = sum(d.by == "past answer" and d.category == truth[d.line] for d in decisions)
                    r["sent_to_llm"] = sum(settle_without_model(c, history) is None for c in counted)
                    r["late_checks_used"] = sum(d.reason in (LOOK_ALIKE, SELLER_TRANSFER) for d in decisions)
                    by_line = {c.line: c for c in counted}
                    r["questions"] = [{"cents": abs(by_line[d.line].cents), "guess": d.suggestion, "truth": truth[d.line], "kind": kinds[d.line]}
                                      for d in decisions if not d.category]
                    r["why_asked"] = {}
                    for d in decisions:
                        if d.by == "ask":
                            r["why_asked"][d.reason.split(" back up ")[0]] = r["why_asked"].get(d.reason.split(" back up ")[0], 0) + 1
                    add(student, month, "final system", repeat, r)
                    # The same replies again, but with another rule for stores that sell many kinds of things.
                    left = [c for c in counted if settle_without_model(c, history) is None]
                    answers = read_reply(ask(build_prompt(left, history)), len(left))
                    base = {d.line: d.category for d in decisions}
                    for name, rule in OTHER_RULES.items():
                        other = {**base, **{c.line: check_answer(c, answers[n], history, rule).category for n, c in enumerate(left, 1)}}
                        add(student, month, name, repeat, score(other, counted, truth, kinds))
                    history += [answer_for(by_line[d.line], truth[d.line]) for d in decisions if not d.category]
            except Waiting:
                pass
    return out


def small_charges(rows, limits=(0, 5, 10, 15, 20, 30, 50, 10 ** 6)):
    """What if the app used the model's guess for small charges, and only asked about bigger ones? Worked out from the same replies.
    Lines without a guess (cash, checks, payments to people with a purpose) are always asked. Averages per month."""
    final = [r for r in rows if r["design"] == "final system"]
    out = []
    for limit in limits:
        asked = wrong = dollars = 0
        for r in final:
            for q in r["questions"]:
                if q["guess"] and q["cents"] < limit * 100:
                    if q["guess"] != q["truth"]:
                        wrong, dollars = wrong + 1, dollars + q["cents"] / 100
                else:
                    asked += 1
        n = len(final)
        out.append({"limit": limit, "asked": asked / n, "more_wrong": wrong / n, "more_wrong_dollars": dollars / n,
                    "sure_wrong": sum(r["sure_wrong"] for r in final) / n, "wrong_dollars": sum(r["wrong_dollars"] for r in final) / n,
                    "spending": sum(r["true_total"] for r in final) / n / 100, "lines": sum(r["lines"] for r in final) / n})
    return out


def bills():
    """Monthly bills found after each month, compared with the real list. Categories are the student's own."""
    out = []
    for student, months in MONTHS.items():
        rows, category_of, real = [], {}, set()
        for month in months:
            from experiments.common import read_csv
            counted, truth, _ = counted_rows(student, month)
            flags = {int(r["line"]): r["bill"] == "1" for r in read_csv(f"data/student_{student}/truth.csv") if r["month"] == month}
            for c in counted:
                n = len(rows) + 1
                rows.append(c.__class__(n, c.date, c.text, c.cents, c.month, c.status, c.source))
                category_of[n] = truth[c.line]
                if flags[c.line]:
                    real.add(store_key(c.text))
            if month != months[0]:
                found = set(find_bills(rows, category_of))
                seen_twice = {s for s in real if sum(store_key(c.text) == s for c in rows) >= 2}
                out.append({"student": student, "month": month, "real": len(seen_twice), "found": len(found & seen_twice),
                            "missed": sorted(seen_twice - found), "extra": sorted(found - real)})
    return out
