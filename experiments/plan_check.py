"""A code-only check of the planning part with the two made-up students. No model is used and every category is the right one, because this is
only about the planning.

1. Monthly payments: what the app finds at the end of each month, compared with the payments that we marked in truth.csv.
2. One month ahead: on October 31 the app says what November will look like. We compare it with the real November of the student.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from experiments.common import MONTHS, ROOT, read_csv
from experiments.months import counted_rows
from spending_analyzer.cleanup import store_key
from spending_analyzer.plan import Row, Settings, belongs_to, find_pay, make_plan, on_day, own_transfers, pay_dates, regular_payments


def rows_of(student):
    rows, marked = [], set()
    flags = {(r["month"], int(r["line"])) for r in read_csv(f"data/student_{student}/truth.csv") if r["bill"] == "1"}
    for m in MONTHS[student]:
        counted, truth, _ = counted_rows(student, m)
        for c in counted:
            rows.append(Row(c.date, store_key(c.text), c.cents, truth[c.line]))
            if (m, c.line) in flags:
                marked.add((m, store_key(c.text)))
    return rows, marked


def main():
    out = {"bills": [], "november": {}}
    for s in "ab":
        rows, marked = rows_of(s)
        for m in MONTHS[s][1:]:
            end, before = on_day(m, 31), {x for k, x in marked if k < m}
            found = {p.store for p in regular_payments(rows, end) if p.last[:7] == m}
            right = {x for k, x in marked if k == m and x in before and any(r.store == x and r.category in ("Rent & Utilities", "Subscriptions", "Health", "Fees", "Transfers") for r in rows)}
            out["bills"].append({"student": s, "month": m, "marked": len(right), "found": len(found & right), "missed": sorted(right - found), "extra": sorted(found - right)})
        old, nov = [r for r in rows if r.date <= "2026-10-31"], [r for r in rows if r.date[:7] == "2026-11"]
        p = make_plan(old, Settings(), "2026-10-31")
        bills = {x.store: x.cents for x in p["payments"] if x.next[:7] == "2026-11"}
        real = {}
        for r in nov:
            if belongs_to(r, p["payments"]):
                real[r.store] = real.get(r.store, 0) - r.cents
        pay = sum(x.cents * len(pay_dates(x, "2026-11-01", "2026-11-30")) for x in find_pay(old, "2026-10-31"))
        flexible = sum(-r.cents for r in own_transfers(nov) if r.category not in ("Income", "Transfers") and not belongs_to(r, p["payments"]))
        days = {x.store: x.next for x in p["payments"]}
        off = [min(abs(int(r.date[8:]) - int(days[r.store][8:])) for r in nov if r.store == x) for x in bills if any(r.store == x for r in nov)]
        out["november"][s] = {"bills expected": sum(bills.values()), "bills real": sum(real.values()), "bills that came": len([x for x in bills if x in real]), "bills expected count": len(bills),
                              "most days off": max(off), "pay expected": pay, "pay real": sum(r.cents for r in nov if r.category == "Income"),
                              "other spending expected": p["usual_total"], "other spending real": flexible}
    (ROOT / "experiments/results/plan_check.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
