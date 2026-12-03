"""Experiment 2: 360 real stores from the DC purchase card data that no method has seen before.

320 stores belong to one category, by the store type that the card network gave them. 40 stores sell many kinds of things, and
there the right thing to do is to ask. The lines are sent in groups of 60, like a long statement.
"""

import numpy as np

from experiments.baselines import features, make_classifier, rule_label
from experiments.common import Waiting, as_tested, read_csv
from spending_analyzer.categories import CATEGORIES
from spending_analyzer.categorize import build_prompt, check_answer, read_reply, settle_without_model
from spending_analyzer.importer import Charge, to_cents

GROUP_SIZE, MIXED = 60, "Many kinds of things"
MODELS = {"haiku": 3, "opus": 1}        # model: number of repeats


def load():
    rows = read_csv("data/real_cards/test.csv")
    charges = [Charge(n, "2026-10-01", r["text"], to_cents(r["amount"]), "2026-10") for n, r in enumerate(rows, 1)]
    return rows, charges


def tally(rows, decided):
    """decided: list with a category or '' (asked) for every row."""
    one, mixed = [(r, d) for r, d in zip(rows, decided) if r["category"] != MIXED], [(r, d) for r, d in zip(rows, decided) if r["category"] == MIXED]
    right = [r["category"] == d for r, d in one]
    by_cat = {}
    for c in sorted({r["category"] for r, _ in one}):
        d = [x for r, x in one if r["category"] == c]
        by_cat[c] = {"right": sum(x == c for x in d), "sure_wrong": sum(x not in ("", c) for x in d), "asked": d.count("")}
    return {"stores": len(one), "right": sum(right), "sure_wrong": sum(d != "" and not ok for (_, d), ok in zip(one, right)),
            "asked": sum(d == "" for _, d in one), "mixed_stores": len(mixed), "mixed_asked": sum(d == "" for _, d in mixed), "by_category": by_cat}


def curve(truth, guess, confidence):
    """For every cutoff: the share of lines answered without asking, and how many of those answers are wrong."""
    order = np.argsort(-np.asarray(confidence), kind="stable")
    wrong = np.cumsum(np.asarray(guess)[order] != np.asarray(truth)[order])
    n = np.arange(1, len(order) + 1)
    return [[float(a), float(b)] for a, b in zip(n / len(order), wrong / n)]


def run(runs):
    rows, charges = load()
    out = {"keyword rules": tally(rows, [rule_label(r["text"]) for r in rows])}

    # A classifier that learned from thousands of other real stores. Settings and cutoff come from the training stores only.
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    train = read_csv("data/real_cards/other_stores.csv")
    X, y = [features(r["text"]) for r in train], np.array([r["category"] for r in train])
    folds, best = StratifiedKFold(5, shuffle=True, random_state=4150), None
    for C in (1, 3, 10, 30):
        for balanced in (False, True):
            p = cross_val_predict(make_classifier(C, balanced), X, y, cv=folds, method="predict_proba")
            names = np.unique(y)
            guess = names[p.argmax(1)]
            even = np.mean([np.mean(guess[y == c] == c) for c in names])        # every category counts the same, like in the test
            if best is None or even > best[0]:
                best = (even, C, balanced, guess, p.max(1))
    even, C, balanced, guess, conf = best
    weight = {c: 1 / np.sum(y == c) for c in names}
    w = np.array([weight[c] for c in y])
    cutoff = next((t for t in np.arange(.2, 1, .01) if w[(conf >= t) & (guess == y)].sum() >= .9 * w[conf >= t].sum()), .99)
    model = make_classifier(C, balanced).fit(X, y)
    p = model.predict_proba([features(r["text"]) for r in rows])
    g, c = model.classes_[p.argmax(1)], p.max(1)
    one = np.array([r["category"] != MIXED for r in rows])
    truth = np.array([r["category"] for r in rows])
    out["classifier"] = {"trained_on": len(train), "C": C, "balanced": balanced, "cutoff": round(float(cutoff), 2), "cv_even_accuracy": float(even),
                         "right_if_it_always_answers": int((g[one] == truth[one]).sum()), "curve": curve(truth[one], g[one], c[one]),
                         **tally(rows, [str(a) if b >= cutoff else "" for a, b in zip(g, c)])}

    for name, repeats in MODELS.items():
        for repeat in range(1, repeats + 1):
            try:
                answers = {}
                for k in range(0, len(charges), GROUP_SIZE):
                    part = charges[k:k + GROUP_SIZE]
                    reply = read_reply(runs.reply(f"cards-{name}-{k // GROUP_SIZE + 1}-{repeat}", build_prompt(part)), len(part))
                    answers.update({c.line: reply[n] for n, c in enumerate(part, 1)})
            except Waiting:
                # ask for all the other parts of this repeat as well
                for k in range(0, len(charges), GROUP_SIZE):
                    try:
                        runs.reply(f"cards-{name}-{k // GROUP_SIZE + 1}-{repeat}", build_prompt(charges[k:k + GROUP_SIZE]))
                    except Waiting:
                        pass
                continue
            alone = [answers[c.line][0] if answers[c.line] and answers[c.line][1] else "" for c in charges]
            final = [settle_without_model(c, []) or check_answer(c, answers[c.line], []) for c in charges]
            always = [answers[c.line][0] if answers[c.line] else "" for c in charges]
            out.setdefault("LLM", []).append({
                "model": name, "repeat": repeat, **tally(rows, alone), "with_code_checks": tally(rows, [as_tested(d) for d in final]),
                "with_the_two_later_checks": tally(rows, [d.category for d in final]),
                "right_if_it_always_answers": sum(a == r["category"] for a, r in zip(always, rows) if r["category"] != MIXED),
                "wrong": [{"id": r["id"], "text": r["text"], "store_type": r["store_type"], "truth": r["category"], "said": a}
                          for r, a in zip(rows, alone) if r["category"] != MIXED and a and a != r["category"]],
                "answers": ["|".join((a[0], "sure" if a[1] else "unsure")) if a else "" for a in (answers[c.line] for c in charges)]})
    out["audit"] = audit(out.get("LLM", []))
    return out


def audit(llm_runs):
    """Every sure-but-wrong answer, sorted by what went wrong (real_cards_audit.csv). The numbers above are not corrected with this."""
    why = {(r["id"], r["said"]): r["group"] for r in read_csv("experiments/real_cards_audit.csv")}
    out = {}
    for x in llm_runs:
        for w in x["wrong"]:
            name = out.setdefault(f"{x['model']} {x['repeat']}", {})
            group = why[(w["id"], w["said"])]
            name[group] = name.get(group, 0) + 1
    out["different stores"] = {g: len({k[0] for k, v in why.items() if v == g}) for g in sorted(set(why.values()))}
    return out
