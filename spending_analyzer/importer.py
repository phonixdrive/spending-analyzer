"""Reads a bank's CSV file into one fixed form: date, text, and cents (minus = money out).

Banks do not agree on column names, date order, or whether a purchase is a minus number, so this step finds that out.
It stops with a clear message when it cannot tell, because a guess here would make every later number wrong.
"""

import csv
import io
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from .cleanup import tidy


@dataclass(frozen=True)
class Charge:
    line: int               # place in the file: 1, 2, 3 ...
    date: str               # 2026-09-21
    text: str               # exactly what the bank wrote
    cents: int              # minus = money out
    month: str              # 2026-09, the month it posted
    status: str = "posted"  # posted, pending, or missing
    source: str = "bank"    # bank, typed, or missing


class ImportProblem(ValueError):
    """The file cannot be read safely. The message is written for the student."""


_NAMES = {
    "posted": ("posting date", "posted date", "post date", "date posted", "booking date", "cleared date"),
    "date": ("transaction date", "trans date", "trans. date", "date of transaction", "date"),
    "text": ("description", "transaction description", "original description", "payee", "name", "merchant",
             "merchant name", "details", "narrative", "memo"),
    "amount": ("amount", "transaction amount", "amount (usd)", "amount usd", "value"),
    "out": ("debit", "debits", "withdrawal", "withdrawals", "money out", "paid out", "debit amount", "amount debit",
            "withdrawal amount"),
    "in": ("credit", "credits", "deposit", "deposits", "money in", "paid in", "credit amount", "amount credit",
           "deposit amount"),
    "type": ("credit debit indicator", "debit/credit", "dr/cr", "transaction type", "transaction", "type", "details"),
    "status": ("status", "state"), "source": ("source",), "month": ("statement month", "statement_month"),
}
_DATE_FORMS = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y", "%m-%d-%Y", "%d %b %Y", "%d-%b-%Y", "%b %d, %Y", "%b %d %Y",
               "%d.%m.%Y")
_DAY_FIRST = ("%d/%m/%Y", "%d/%m/%y", "%d-%m-%Y")


def to_cents(value):
    """'$1,234.50', '(12.34)', '12.34-', '12.34 CR' -> whole cents. Returns None if it is not an amount."""
    s = str(value).strip().upper().replace("−", "-").replace("USD", "").replace("$", "").replace(",", "").strip()
    minus = (s.startswith("(") and s.endswith(")")) or s.startswith("-") or s.endswith("-") or s.endswith("DR")
    s = re.sub(r"(CR|DR)$", "", s).strip("()+- ")
    if not re.fullmatch(r"\d*\.?\d+|\d+\.", s or "x"):
        return None
    try:
        cents = int((Decimal(s) * 100).quantize(Decimal(1)))
    except InvalidOperation:
        return None
    return -cents if minus else cents


def _date_reader(values):
    """Finds the one date form that fits every date in the column."""
    values = [v.strip() for v in values if v.strip()]
    day_first = any(re.match(r"(1[3-9]|2\d|3[01])[/-]\d{1,2}[/-]", v) for v in values)
    for form in (_DAY_FIRST + _DATE_FORMS) if day_first else (_DATE_FORMS + _DAY_FIRST):
        try:
            for v in values:
                datetime.strptime(v, form)
            return lambda v, form=form: datetime.strptime(v.strip(), form).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _find_header(rows):
    """Returns (row number, {meaning: column}). Banks may put summary lines above the real header."""
    for n, row in enumerate(rows[:25]):
        cells = [re.sub(r"\s+", " ", c.strip().lower()) for c in row]
        cols = {}
        for meaning, names in _NAMES.items():
            for name in names:
                if name in cells and cells.index(name) not in cols.values():
                    cols[meaning] = cells.index(name)
                    break
        if ("date" in cols or "posted" in cols) and "text" in cols and ("amount" in cols or "out" in cols):
            return n, cols
    return None, None


def _guess_columns(rows):
    """Some banks send no header at all. Finds the date, amount and text columns from what is in them."""
    width, cols = max(len(r) for r in rows), {}
    column = [[r[i].strip() if i < len(r) else "" for r in rows] for i in range(width)]
    for i, col in enumerate(column):
        if "date" not in cols and all(col) and _date_reader(col):
            cols["date"] = i
        elif "amount" not in cols and all(to_cents(v) is not None for v in col):
            cols["amount"] = i
    rest = [i for i in range(width) if i not in cols.values()]
    if len(cols) < 2 or not rest:
        raise ImportProblem("We could not find a date, an amount and a description in this file.")
    cols["text"] = max(rest, key=lambda i: sum(len(v) for v in column[i]))
    return cols


def read_bank_csv(content):
    """Returns (charges, notes). notes says what the importer decided, so the student can check it."""
    rows = [r for r in csv.reader(io.StringIO(content.lstrip("﻿"))) if any(c.strip() for c in r)]
    if not rows:
        raise ImportProblem("This file is empty.")
    start, cols = _find_header(rows)
    body = rows[start + 1:] if cols else rows
    cols = cols or _guess_columns(rows)
    get = lambda r, m: r[cols[m]].strip() if m in cols and cols[m] < len(r) else ""
    body = [r for r in body if (get(r, "date") or get(r, "posted")) and get(r, "text")]
    body = [r for r in body if get(r, "amount") or "out" in cols or "balance" not in get(r, "text").lower()]
    if not body:
        raise ImportProblem("This file has no charges in it.")
    notes, amounts = [], []
    read_date = {m: _date_reader([get(r, m) for r in body]) for m in ("date", "posted") if m in cols}
    if not all(read_date.values()):
        raise ImportProblem("We could not read the dates in this file.")

    for r in body:
        if "out" in cols:
            out, inn = to_cents(get(r, "out") or "0"), to_cents(get(r, "in") or "0")
            amounts.append(None if out is None or inn is None else abs(inn) - abs(out))
        else:
            amounts.append(to_cents(get(r, "amount")))
    if any(a is None for a in amounts):
        raise ImportProblem(f"We could not read the amount on line {amounts.index(None) + 1}.")
    if "out" not in cols and not any(a < 0 for a in amounts):
        kinds = [get(r, "type").lower() for r in body]
        if not all(re.search(r"debit|credit|^dr$|^cr$|withdraw|deposit|purchase|payment", k) for k in kinds):
            raise ImportProblem("This file does not say which amounts are money out, so we cannot add it up.")
        amounts = [a if re.search(r"credit|^cr$|deposit", k) else -a for a, k in zip(amounts, kinds)]
        notes.append("Money in and money out were read from the type column.")
    elif "out" not in cols and sum(a > 0 for a in amounts) > len(amounts) / 2:
        amounts = [-a for a in amounts]
        notes.append("This file lists purchases as plus numbers, like many credit cards do, so the signs were turned around.")

    charges = []
    for n, (r, cents) in enumerate(zip(body, amounts), 1):
        posted = read_date["posted"](get(r, "posted")) if get(r, "posted") else ""
        date = read_date["date"](get(r, "date")) if get(r, "date") else posted
        if "status" in cols:
            status = get(r, "status").lower() or "missing"
            status = "posted" if status in ("posted", "cleared", "complete", "completed", "booked") else status
        else:
            waiting = ("posted" in cols and not posted) or tidy(get(r, "text")).startswith("PENDING")
            status = "pending" if waiting else "posted"
        source = (get(r, "source").lower() or "missing") if "source" in cols else "bank"
        charges.append(Charge(n, date, get(r, "text"), cents, get(r, "month") or (posted or date)[:7], status, source))
    return charges, notes


def merge_exports(*files):
    """Joins exports from the same account that may overlap. Two equal coffees in one file are two coffees, but the same
    coffee in two files is one coffee."""
    most = Counter()
    for f in files:
        most |= Counter((c.date, tidy(c.text), c.cents) for c in f)
    out, used = [], Counter()
    for c in sorted((c for f in files for c in f), key=lambda c: c.status != "posted"):
        key = (c.date, tidy(c.text), c.cents)
        if used[key] < most[key]:
            used[key] += 1
            out.append(c)
    out.sort(key=lambda c: c.date)
    return [Charge(n, c.date, c.text, c.cents, c.month, c.status, c.source) for n, c in enumerate(out, 1)]
