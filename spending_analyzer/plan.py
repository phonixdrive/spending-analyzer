"""Turns sorted charges into a plan for the student: money in and out, bills that are coming up, what is left to spend, a budget
for every category, a savings goal, and what the account will look like in the next weeks.

Everything in here is code and every amount is in whole cents. The language model only gets the finished numbers (see ask.py).
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date as Date
from datetime import timedelta

from .categories import SPENDING, is_mixed


@dataclass(frozen=True)
class Row:
    """One sorted charge. category is "" if the student still has to answer."""
    date: str
    store: str
    cents: int          # minus = money out
    category: str


@dataclass(frozen=True)
class Settings:
    """What the student types in. Everything has a default, so the plan also works without it."""
    other_money: int | None = None  # money every month that is not pay, like family or financial aid. None = the app finds it in the bank files
    other_day: int = 1              # the day of the month when it arrives, if the student typed the amount
    balance: int | None = None      # what is in the account today
    goal_name: str = ""
    goal_cents: int = 0
    goal_saved: int = 0
    goal_date: str = ""
    budget: dict = field(default_factory=dict)          # the student's own amounts, {category: cents}
    not_bills: tuple = ()                               # payments that the student took off the list, as payment ids
    cancelled: tuple = ()                               # subscriptions that the student wants to cancel


# Spending that changes from month to month. Everything that is not a regular payment ends up in one of these.
FLEXIBLE = ("Groceries", "Dining", "Transport", "Shopping", "Entertainment", "Health", "Other")
EASY_TO_CUT = ("Dining", "Shopping", "Entertainment", "Other")
MOST_OFF_EASY, MOST_OFF_HARD = 0.30, 0.10
REGULAR = ("Rent & Utilities", "Subscriptions", "Health", "Fees", "Transfers")       # categories where a monthly payment makes sense


# ---------- dates ----------
def parse(d):
    return Date.fromisoformat(d)


def plus_days(d, n):
    return (parse(d) + timedelta(days=n)).isoformat()


def days_between(a, b):
    return (parse(b) - parse(a)).days


def month_length(month):
    return calendar.monthrange(int(month[:4]), int(month[5:7]))[1]


def month_plus(month, n):
    k = int(month[:4]) * 12 + int(month[5:7]) - 1 + n
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def on_day(month, day):
    return f"{month}-{min(day, month_length(month)):02d}"


# ---------- names that people can read ----------
_NAMES = {"APPLE.COM/BILL": "Apple", "OPENAI CHATGPT SUBSCR": "ChatGPT", "CHARTER SPECTRUM": "Spectrum", "PLANET FIT CLUB FEES": "Planet Fitness",
          "DOORDASH DASHPASS": "DashPass", "CAPITAL ONE MOBILE": "Capital One card", "ONLINE TRANSFER TO SAV": "To savings",
          "ONLINE BANKING TRANSFER TO SAV": "To savings", "AMAZONPRIME MEMBERSHIP": "Amazon Prime", "GOOGLE YOUTUBEPREMIUM": "YouTube Premium",
          "WALMART PLUS": "Walmart+", "NATIONAL GRID NY UTILITY": "National Grid", "RENT PAYMENT PROPERTY MGMT": "Rent", "APPLE.COM/US": "Apple Store",
          "ALBANY PARKING AUTHORI": "Albany Parking", "TIKTOK SHOP CULVER": "TikTok Shop", "CC CRUMBL LATHAM": "Crumbl", "ONLINE TRANSFER FROM FAMILY": "From family",
          "CAMPUS DINING PAYROLL": "Campus Dining pay", "HUDSON DINING SVC PAYROLL": "Hudson Dining pay", "ATM WITHDRAWAL": "Cash from the ATM",
          "CAPITAL ONE MOBILE PYMT": "Capital One card payment", "UNIV BURSAR TUITION PLAN": "Tuition plan", "RIVERVIEW PROP MGMT RENT": "Rent",
          "REGAL CINEMAS CROSSGATES": "Regal Cinemas", "PEPCO/SPEEDPAY": "Pepco",
          "OVERDRAFT ITEM FEE FOR ITEM": "Overdraft fee", "7-ELEVEN": "7-Eleven", "MCDONALDS": "McDonald's", "TRADER JOES": "Trader Joe's"}
_KEEP_UPPER = {"CVS", "AMC", "CDTA", "MTA", "LIRR", "ATM", "BP", "KFC", "IKEA", "H&M", "REI", "AMF", "NYC", "DC", "MVP", "TV", "AT&T", "HT"}


def nice_name(store):
    """'CHARTER SPECTRUM ONLINE PMT' -> 'Spectrum', 'KOPI KOPI' -> 'Kopi Kopi'"""
    s = re.sub(r"( (ONLINE|WEB|MOBILE))? (PMT|PAYMENT)$| PPD$", lambda m: " MOBILE" if m.group(2) == "MOBILE" else "", store)
    s = re.sub(r" (INC|LLC|LTD|CORP|USA|USA LLC|NY)$", "", s)
    if s in _NAMES:
        return _NAMES[s]
    return " ".join(w if w in _KEEP_UPPER or re.search(r"\d", w) else w[:1] + w[1:].lower() for w in s.split())


# ---------- payments that come every month ----------
@dataclass(frozen=True)
class Payment:
    id: str             # store, or store and amount if the store also has other charges
    store: str
    category: str
    cents: int          # what we expect next time, as a plus number
    last: str           # date of the last one
    next: str           # when the next one should come
    change: int         # cents that it went up (or down, as a minus number) in the months we have, 0 for bills that always change
    kind: str           # bill, subscription, savings, or payment (card, tuition, loan)


def _monthly_run(rows, limit):
    """The newest rows that are 25 to 35 days apart with about the same amount."""
    rows, run = sorted(rows, key=lambda r: r.date), []
    for r in reversed(rows):
        if run and not (25 <= days_between(r.date, run[0].date) <= 35
                        and abs(r.cents - run[0].cents) <= limit * max(-r.cents, -run[0].cents)):
            break
        run.insert(0, r)
    return run if len(run) >= 2 else []


def regular_payments(rows, today, not_bills=()):
    """Monthly payments that are still running. Groceries, restaurants, rides, shopping and entertainment are never on this list, so two
    coffees with the same price do not look like a bill."""
    groups = {}
    for r in rows:
        if r.cents < 0 and r.category in REGULAR and r.date <= today:
            groups.setdefault(r.store, []).append(r)
    found = []

    def add(run, key):
        last = run[-1]
        if key in not_bills or days_between(last.date, today) > 40:
            return
        changes = last.category in ("Rent & Utilities", "Transfers") and len({r.cents for r in run}) > 1
        recent = [-r.cents for r in run[-3:]]
        cents = (sum(recent) + len(recent) // 2) // len(recent) if changes else -last.cents
        next_month = month_plus(last.date[:7], 1)
        day = max(int(r.date[8:]) for r in run[-3:]) if int(last.date[8:]) == month_length(last.date[:7]) else int(last.date[8:])
        kind = {"Subscriptions": "subscription", "Transfers": "savings" if re.search(r"\bSAV", last.store) else "payment"}.get(last.category, "bill")
        found.append(Payment(key, last.store, last.category, cents, last.date, on_day(next_month, day), 0 if changes else run[0].cents - last.cents, kind))

    for store, g in groups.items():
        limit = 0 if is_mixed(store) else 9.0 if g[-1].category in ("Rent & Utilities", "Transfers") else .30
        run = _monthly_run(g, limit)
        if run and len(run) >= len(g) - 1:
            add(run, store)
            continue
        for cents in sorted({r.cents for r in g}, reverse=True):
            run = _monthly_run([r for r in g if r.cents == cents], 0)
            if run:
                add(run, f"{store} {-cents}")
    return sorted(found, key=lambda p: (p.next, p.id))


def belongs_to(row, payments):
    return any(row.cents < 0 and p.store == row.store and (p.id == p.store or p.id == f"{p.store} {-row.cents}") for p in payments)


# ---------- pay ----------
@dataclass(frozen=True)
class Pay:
    store: str
    cents: int
    last: str
    every: int          # 7, 14, 15 for twice a month on the same two days, or 0 for once a month
    other_day: int = 0  # the other day of the month if it is twice a month


def find_pay(rows, today):
    groups = {}
    for r in rows:
        if r.category == "Income" and r.cents > 0 and r.date <= today:
            groups.setdefault(r.store, []).append(r)
    out = []
    for store, g in groups.items():
        g.sort(key=lambda r: r.date)
        gaps = sorted(days_between(a.date, b.date) for a, b in zip(g, g[1:]))
        if not gaps or days_between(g[-1].date, today) > 40:
            continue
        gap, days = gaps[len(gaps) // 2], [int(r.date[8:]) for r in g]
        twice = len(g) >= 3 and 12 <= gap <= 19 and all(abs(a - b) <= 1 for a, b in zip(days, days[2:]))
        every = 15 if twice else 7 if 6 <= gap <= 8 else 14 if 12 <= gap <= 16 else 0 if 25 <= gap <= 35 else None
        if every is None:
            continue
        recent = [r.cents for r in g[-3:]]
        out.append(Pay(store, (sum(recent) + len(recent) // 2) // len(recent), g[-1].date, every, days[-2] if twice else 0))
    return out


def pay_dates(pay, start, end):
    """Every date after the last payday that is from start to end."""
    if pay.every == 15:
        months = [month_plus(pay.last[:7], n) for n in range((int(end[:4]) - int(pay.last[:4])) * 12 + int(end[5:7]) - int(pay.last[5:7]) + 1)]
        return sorted(d for m in months for d in (on_day(m, int(pay.last[8:])), on_day(m, pay.other_day)) if d > pay.last and start <= d <= end)
    out, d, n = [], pay.last, 1
    while True:
        d = plus_days(pay.last, pay.every * n) if pay.every else on_day(month_plus(pay.last[:7], n), int(pay.last[8:]))
        if d > end:
            return out
        if d >= start:
            out.append(d)
        n += 1


# ---------- money that moves between accounts ----------
def own_transfers(rows, days=5):
    """Removes a transfer that left one account and arrived in another one, like a card payment when both files are loaded. Only transfers
    with the same amount to the cent and at most five days apart are taken out, so nothing is counted twice."""
    out, coming = set(), [i for i, r in enumerate(rows) if r.category == "Transfers" and r.cents > 0]
    for i, r in enumerate(rows):
        if r.category != "Transfers" or r.cents >= 0:
            continue
        match = [j for j in coming if j not in out and rows[j].cents == -r.cents and abs(days_between(r.date, rows[j].date)) <= days]
        if match:
            out |= {i, min(match, key=lambda j: (abs(days_between(r.date, rows[j].date)), j))}
    return [r for i, r in enumerate(rows) if i not in out]


def money_from_others(rows, today):
    """Transfers that came in, like money from family: (usual amount in a month, usual day, what already came this month). The usual amount
    is the average of the last full months, up to three."""
    first, month = min((r.date for r in rows), default=today)[:7], today[:7]
    came = [r for r in rows if r.category == "Transfers" and r.cents > 0 and r.date <= today]
    full = [m for m in (month_plus(month, -n) for n in (1, 2, 3)) if m >= first]
    old = [r for r in came if r.date[:7] in full]
    usual = (sum(r.cents for r in old) + len(full) // 2) // len(full) if full else 0
    day = int(max(old, key=lambda r: (r.cents, r.date)).date[8:]) if old else 1
    return usual, day, sum(r.cents for r in came if r.date[:7] == month)


# ---------- the plan ----------
def group_of(category):
    return category if category in FLEXIBLE else "Other"


def flexible_spending(rows, payments, start, end):
    """Spending from start to end without the regular payments, {group: cents}. Charges that are not sorted yet are counted as 'Not sorted'."""
    out = {}
    for r in rows:
        if start <= r.date <= end and not belongs_to(r, payments):
            if r.category in SPENDING:
                out[group_of(r.category)] = out.get(group_of(r.category), 0) - r.cents
            elif r.category == "":
                out["Not sorted"] = out.get("Not sorted", 0) - r.cents
    return out


def usual_spending(rows, payments, today, months=3, until_day=31):
    """The average of the last full months (up to three), only up to a day of the month if until_day is given."""
    first = min((r.date for r in rows), default=today)[:7]
    full = [m for m in (month_plus(today[:7], -n) for n in range(1, months + 1)) if m >= first]
    total = {}
    for m in full:
        for k, v in flexible_spending(rows, payments, f"{m}-01", on_day(m, until_day)).items():
            total[k] = total.get(k, 0) + v
    return {k: (v + len(full) // 2) // len(full) for k, v in total.items() if v > 0}, len(full)


def suggest_budget(usual, available):
    """Starts with what the student usually spends, in steps of $5. If that is more than there is, dining, shopping, entertainment and other
    things go down first (at most 30%), then the rest (at most 10%). Returns (budget, cents that are still missing)."""
    step = 500
    budget = {k: -(-usual.get(k, 0) // step) * step for k in FLEXIBLE}
    missing = sum(budget.values()) - available
    for names, most in ((EASY_TO_CUT, MOST_OFF_EASY), (tuple(k for k in FLEXIBLE if k not in EASY_TO_CUT), MOST_OFF_HARD)):
        while missing > 0:
            # one step at a time from the category that has lost the smallest share so far
            can = [k for k in names if budget[k] - step >= (1 - most) * -(-usual.get(k, 0) // step) * step and budget[k] > 0]
            if not can:
                break
            k = max(can, key=lambda k: (budget[k] / (-(-usual[k] // step) * step), budget[k]))
            budget[k] -= step
            missing -= step
    return budget, max(0, missing)


def goal_per_month(s, today):
    """(cents a month, number of months). A month counts if it ends before the goal date."""
    if not s.goal_cents or not s.goal_date or s.goal_date <= today:
        return 0, 0
    months = max(1, (int(s.goal_date[:4]) - int(today[:4])) * 12 + int(s.goal_date[5:7]) - int(today[5:7]))
    need = max(0, s.goal_cents - s.goal_saved)
    return -(-need // (months * 100)) * 100, months


def make_plan(rows, s, today):
    """All numbers of the plan in one dictionary."""
    rows = own_transfers([r for r in rows if r.date <= today])
    month, end = today[:7], on_day(today[:7], 31)
    start, days_left = f"{month}-01", days_between(today, end)
    payments = [p for p in regular_payments(rows, today, s.not_bills) if p.id not in s.cancelled]
    cancelled = [p for p in regular_payments(rows, today, s.not_bills) if p.id in s.cancelled]
    all_regular = payments + cancelled
    pay = find_pay(rows, today)
    now = [r for r in rows if start <= r.date <= today]

    # money in
    pay_so_far = sum(r.cents for r in now if r.category == "Income")
    pay_to_come = sum(p.cents * len(pay_dates(p, plus_days(today, 1), end)) for p in pay)
    usual_other, other_day, other_came = money_from_others(rows, today)
    if s.other_money is not None:
        usual_other, other_day = s.other_money, s.other_day
    other = max(usual_other, other_came)
    money_in = pay_so_far + pay_to_come + other

    # regular payments of this month, paid and still to come
    paid = sum(-r.cents for r in now if belongs_to(r, [p for p in all_regular if p.kind != "savings"]))
    to_pay = sum(p.cents for p in payments if p.kind != "savings" and today < p.next <= end)
    saving_paid = sum(p.cents for p in payments if p.kind == "savings")
    goal, goal_months = goal_per_month(s, today)
    saving = max(goal, saving_paid)

    available = money_in - paid - to_pay - saving
    spent = flexible_spending(rows, all_regular, start, today)
    spent_total = sum(spent.values())
    usual, full_months = usual_spending(rows, all_regular, today)
    by_now, _ = usual_spending(rows, all_regular, today, until_day=int(today[8:]))
    suggested, missing = suggest_budget(usual, available)
    budget = {k: s.budget.get(k, suggested[k]) for k in FLEXIBLE}
    planned = sum(budget.values())
    cap = planned + usual.get("Not sorted", 0)                         # old charges that are not sorted yet are part of a usual month too
    left = min(available, cap) - spent_total if planned else available - spent_total

    moved = {}
    for r in now:
        if r.category == "Transfers":
            moved[r.store] = moved.get(r.store, 0) + r.cents
    plan = {
        "today": today, "month": month, "days_left": days_left, "end": end, "money_in": money_in, "pay_so_far": pay_so_far, "pay_to_come": pay_to_come,
        "other_money": other, "other_usual": usual_other, "other_day": other_day, "bills_paid": paid, "bills_to_come": to_pay, "bills": paid + to_pay, "saving": saving, "goal": goal, "goal_months": goal_months,
        "available": available, "spent": spent, "spent_total": spent_total, "usual": usual, "usual_total": sum(usual.values()), "usual_by_now": by_now,
        "usual_by_now_total": sum(by_now.values()), "full_months": full_months, "suggested": suggested, "missing": missing, "budget": budget, "planned": planned, "cap": cap,
        "left": left, "left_per_day": left // days_left if days_left and left > 0 else max(0, left), "payments": payments, "cancelled": cancelled, "pay": pay,
        "out_so_far": -sum(r.cents for r in now if r.category in SPENDING or r.category == ""), "moved": moved,
        "not_sorted": sum(1 for r in now if r.category == ""),
    }
    plan["settings"] = s
    plan["forecast"] = forecast(plan, s)
    return plan


def forecast(plan, s, days=30):
    """What the account will look like for the next 30 days, with the usual spending and with the budget. Needs the balance of today.
    Returns None, or {'usual': [...], 'budget': [...], 'events': [(date, name, cents)]}, one balance per day."""
    if s.balance is None:
        return None
    today, end = plan["today"], plus_days(plan["today"], days)
    events = []
    for p in plan["payments"]:
        d, n = p.next, 1
        while d <= end:
            if d > today:
                events.append((d, nice_name(p.store), -p.cents))
            d, n = on_day(month_plus(p.next[:7], n), int(p.next[8:])), n + 1
    for p in plan["pay"]:
        events += [(d, nice_name(p.store), p.cents) for d in pay_dates(p, plus_days(today, 1), end)]
    if plan["other_usual"]:
        for n in (0, 1):
            d = on_day(month_plus(today[:7], n), plan["other_day"])
            if today < d <= end:
                events.append((d, "Family and other money", plan["other_usual"]))
    events.sort()
    out = {"events": events, "usual": [s.balance], "budget": [s.balance]}
    later = min(plan["cap"], max(0, plan["available"]))           # what can be spent in a month with the budget
    for n in range(1, days + 1):
        d = plus_days(today, n)
        moved = sum(c for e, _, c in events if e <= d)
        here = min(n, plan["days_left"])                              # days that are still in this month
        left = max(0, plan["left"]) * here // plan["days_left"] if plan["days_left"] else 0
        out["usual"].append(s.balance + moved - plan["usual_total"] * 10 * n // 304)
        out["budget"].append(s.balance + moved - left - later * 10 * (n - here) // 304)
    for k in ("usual", "budget"):
        low = min(range(1, days + 1), key=lambda i: (out[k][i], i))
        out[f"low_{k}"] = (plus_days(today, low), out[k][low])
    return out


# ---------- questions that only need code ----------
def afford(plan, cents):
    """What happens if the student buys something for this much today."""
    after = plan["left"] - cents
    return {"cents": cents, "left": plan["left"], "after": after, "days": plan["days_left"], "per_day": after // plan["days_left"] if after > 0 and plan["days_left"] else 0,
            "answer": "no" if after < 0 else "tight" if plan["days_left"] and after // plan["days_left"] * 2 < plan["left_per_day"] else "yes"}


def most_visited(rows, payments, start, end, most=5):
    """The stores where the student spent the most without regular payments: (store, visits, cents)."""
    g = {}
    for r in rows:
        if start <= r.date <= end and r.cents < 0 and (r.category in SPENDING or r.category == "") and not belongs_to(r, payments):
            n, c = g.get(r.store, (0, 0))
            g[r.store] = (n + 1, c - r.cents)
    return sorted(((s, n, c) for s, (n, c) in g.items()), key=lambda x: (-x[2], x[0]))[:most]


DELIVERY = re.compile(r"^(DOORDASH (?!DASHPASS)|GRUBHUB|UBER EATS|POSTMATES|SEAMLESS)")


def ways_to_save(rows, plan):
    """Things in the student's own data that cost money and could be changed: [(kind, cents a month, details)], the biggest first."""
    out, month = [], month_plus(plan["month"], -1)
    start, end = f"{month}-01", on_day(month, 31)
    subs = [p for p in plan["payments"] if p.kind == "subscription"]
    if subs:
        out.append(("subscriptions", sum(p.cents for p in subs), [(p.store, p.cents) for p in sorted(subs, key=lambda p: (-p.cents, p.id))]))
    food = [r for r in rows if start <= r.date <= end and r.cents < 0 and DELIVERY.search(r.store)]
    if food:
        out.append(("delivery", -sum(r.cents for r in food), len(food)))
    fees = [r for r in rows if r.category == "Fees" and r.cents < 0 and r.date <= plan["today"]]
    if fees:
        first = min(r.date for r in rows)[:7]
        n = (int(plan["month"][:4]) - int(first[:4])) * 12 + int(plan["month"][5:7]) - int(first[5:7]) + 1
        out.append(("fees", -sum(r.cents for r in fees) // n, -sum(r.cents for r in fees)))
    over = {k: plan["spent"].get(k, 0) - plan["usual_by_now"].get(k, 0) for k in FLEXIBLE}
    k = max(over, key=lambda k: (over[k], k))
    if over[k] > 0 and plan["full_months"]:
        out.append(("more than usual", over[k], k))
    return sorted(out, key=lambda x: -x[1])
