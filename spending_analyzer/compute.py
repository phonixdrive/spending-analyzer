"""All of the math. Only code adds money up, and it does it in whole cents."""

from datetime import date as Date

from .categories import SPENDING
from .cleanup import store_key


def choose_records(charges, month):
    """Only posted rows from the bank file that belong to this month are counted.
    Returns (counted, left_out), where left_out has the reason for every row that was not counted."""
    counted, left_out = [], []
    for c in charges:
        why = []
        if c.status != "posted":
            why.append("still pending" if c.status == "pending" else "the status is missing")
        if c.source != "bank":
            why.append("typed in by hand" if c.source == "typed" else "the source is missing")
        if c.month != month:
            why.append(f"belongs to {c.month}")
        if why:
            left_out.append((c, " and ".join(why)))
        else:
            counted.append(c)
    return counted, left_out


def totals(charges, category_of):
    """category_of is {line: category}. Money back from a store lowers the spending in its category."""
    by_category = {}
    for c in charges:
        name = category_of.get(c.line) or "Not sorted yet"
        by_category[name] = by_category.get(name, 0) + c.cents
    spent = {k: -v for k, v in by_category.items() if k in SPENDING}
    return {"spending": sum(spent.values()), "by_category": dict(sorted(spent.items(), key=lambda kv: -kv[1])),
            "income": by_category.get("Income", 0), "transfers": by_category.get("Transfers", 0),
            "not_sorted": -by_category.get("Not sorted yet", 0)}


def find_bills(charges, category_of, tolerance=0.05):
    """A monthly bill is a store that charges once a month, 25 to 35 days apart, with about the same amount. Rent and
    utilities may change by any amount. If the store also has other charges, we look for one exact amount that repeats, so
    a $2.99 plan is found at a store that also sells games. Returns {store: newest amount in cents}."""
    groups = {}
    for c in charges:
        if c.cents < 0 and category_of.get(c.line) in SPENDING:
            groups.setdefault(store_key(c.text), []).append(c)

    def monthly(rows, allowed):
        rows = sorted(rows, key=lambda c: c.date)
        return len(rows) >= 2 and all(
            25 <= (Date.fromisoformat(b.date) - Date.fromisoformat(a.date)).days <= 35
            and abs(a.cents - b.cents) <= allowed * max(-a.cents, -b.cents) for a, b in zip(rows, rows[1:]))

    bills = {}
    for store, rows in groups.items():
        utility = all(category_of[c.line] == "Rent & Utilities" for c in rows)
        if monthly(rows, 1.0 if utility else tolerance):
            bills[store] = -max(rows, key=lambda c: c.date).cents
            continue
        for cents in {c.cents for c in rows}:
            if monthly([c for c in rows if c.cents == cents], 0):
                bills[store] = -cents
    return bills
