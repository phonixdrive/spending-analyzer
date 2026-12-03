"""A few more numbers that the paper mentions: how steady the model is, what it settles, and how long it takes."""

import statistics as st

from experiments.common import read_csv
from experiments.months import counted_rows


def wilson(k, n, z=1.96):
    """95% interval for a share, in percent."""
    p = k / n
    mid, half = (p + z * z / (2 * n)) / (1 + z * z / n), z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** .5) / (1 + z * z / n)
    return [round(100 * (mid - half), 1), round(100 * (mid + half), 1)]


def run(results):
    out = {}
    cards = results["real_cards"]["LLM"]
    small = [x["answers"] for x in cards if x["model"] == "haiku"]
    n = len(small[0])
    out["real cards, small LLM, 3 runs"] = {
        "lines": n, "same category in all runs": sum(len({a[i].split("|")[0] for a in small}) == 1 for i in range(n)),
        "same category and same sure/unsure in all runs": sum(len({a[i] for a in small}) == 1 for i in range(n))}
    for x in cards:
        out[f"real cards, {x['model']} {x['repeat']}"] = {
            "sure_wrong_share": round(100 * x["sure_wrong"] / 320, 1), "interval": wilson(x["sure_wrong"], 320),
            "wrong_share_of_sure": round(100 * x["sure_wrong"] / (x["sure_wrong"] + x["right"]), 1),
            "interval_of_sure": wilson(x["sure_wrong"], x["sure_wrong"] + x["right"])}
    curve = results["real_cards"]["classifier"]["curve"]
    for share in (.53, .67):
        p = min(curve, key=lambda p: abs(p[0] - share))
        out[f"classifier, wrong share if it answers {round(100 * share)}%"] = round(100 * p[1], 1)

    final = [x for x in results["months"] if x["design"] == "final system"]
    new = [x for x in final if not x["old_month"]]
    kinds = {}
    for x in new:
        _, _, k = counted_rows(x["student"], x["month"])
        counted, _, _ = counted_rows(x["student"], x["month"])
        for c in counted:
            d = kinds.setdefault(k[c.line], {"lines": 0, "asked": 0, "wrong": 0})
            d["lines"] += 1
        for name, v in x["asked_kinds"].items():
            kinds[name]["asked"] += v
        for w in x["wrong"]:
            kinds[w["kind"]]["wrong"] += 1
    out["new months, all 12 runs, by kind of line"] = kinds
    # Student A's new stores were invented by us, and Student B's are real card text.
    for student, name in (("a", "invented"), ("b", "real")):
        d = {"lines": 0, "asked": 0, "wrong": 0}
        for x in (x for x in new if x["student"] == student):
            counted, _, k = counted_rows(student, x["month"])
            d["lines"] += sum(k[c.line] == "new store" for c in counted)
            d["asked"] += x["asked_kinds"].get("new store", 0)
            d["wrong"] += sum(w["kind"] == "new store" for w in x["wrong"])
        out[f"new stores with {name} names"] = d
    out["past answers used"] = {"lines": sum(x["by"].get("past answer", 0) for x in final), "right": sum(x["past_answer_right"] for x in final)}
    out["lines that went to the LLM"] = {"sent": sum(x["sent_to_llm"] for x in final), "lines": sum(x["lines"] for x in final)}
    log = [r for r in read_csv("experiments/run_log.csv") if "-final-" in r["run"] and r["run"].startswith("months")]
    out["model runs for one month"] = {"runs": len(log), "seconds (median)": st.median(float(r["seconds"]) for r in log),
                                       "output tokens (median)": st.median(int(r["output_tokens"]) for r in log)}
    every = read_csv("experiments/run_log.csv")
    out["all runs"] = {m: sum(r["model"] == m for r in every) for m in sorted({r["model"] for r in every})}
    out["runs that used any other tool"] = sum(int(r["other_tool_use"]) for r in every)
    return out
