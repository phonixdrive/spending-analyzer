"""Writes one statement the way different banks export it. The importer has to read all of them into the same rows.

The layouts copy the columns, date order and sign rules that we have seen in exports from US banks and cards. The bank
names are left out because banks change these files from time to time.
"""

import csv
import io
from datetime import date


def _write(rows, header=None, before=(), quote_all=False):
    out = io.StringIO()
    w = csv.writer(out, quoting=csv.QUOTE_ALL if quote_all else csv.QUOTE_MINIMAL, lineterminator="\n")
    w.writerows(before)
    if header:
        w.writerow(header)
    w.writerows(rows)
    return out.getvalue()


def _money(cents, commas=False):
    s = f"{abs(cents) // 100:,}.{abs(cents) % 100:02d}" if commas else f"{abs(cents) // 100}.{abs(cents) % 100:02d}"
    return s


def layouts(charges):
    """charges: list of importer.Charge, all posted. Returns {layout name: file text}."""
    us = lambda d: date.fromisoformat(d).strftime("%m/%d/%Y")
    short = lambda d: date.fromisoformat(d).strftime("%-m/%-d/%y")
    sign = lambda c, commas=False: ("-" if c.cents < 0 else "") + _money(c.cents, commas)
    balance, running = 250000, []
    for c in charges:
        balance += c.cents
        running.append(balance)
    return {
        "plain": _write([[c.date, c.text, sign(c)] for c in charges], ["Date", "Description", "Amount"]),
        "debit and credit columns": _write(
            [[us(c.date), us(c.date), c.text, _money(c.cents) if c.cents < 0 else "", _money(c.cents) if c.cents >= 0 else ""]
             for c in charges], ["Transaction Date", "Posted Date", "Description", "Debit", "Credit"]),
        "checking with type and balance": _write(
            [["DEBIT" if c.cents < 0 else "CREDIT", us(c.date), c.text, sign(c), "DEBIT_CARD" if c.cents < 0 else "ACH_CREDIT",
              f"{b / 100:.2f}", ""] for c, b in zip(charges, running)],
            ["Details", "Posting Date", "Description", "Amount", "Type", "Balance", "Check or Slip #"]),
        "summary lines above the table": _write(
            [[us(charges[0].date), "Beginning balance", "", "2,500.00"]] +
            [[us(c.date), c.text, sign(c, True), f"{b / 100:,.2f}"] for c, b in zip(charges, running)],
            ["Date", "Description", "Amount", "Running Bal."],
            before=[["Description", "", "Summary Amt."], ["Beginning balance", "", "2,500.00"], ["Total credits", "", "1,000.00"], []]),
        "no header line": _write([[us(c.date), sign(c), "*", "", c.text] for c in charges], quote_all=True),
        "credit card, purchases are plus": _write(
            [[us(c.date), us(c.date), c.text, ("-" if c.cents > 0 else "") + _money(c.cents), "Purchases"] for c in charges],
            ["Trans. Date", "Post Date", "Description", "Amount", "Category"]),
        "no signs, only a type column": _write(
            [[short(c.date), "debit" if c.cents < 0 else "credit", c.text, "$" + _money(c.cents, True)] for c in charges],
            ["Date", "Transaction", "Name", "Amount"]),
        "brackets for money out, day first": _write(
            [[date.fromisoformat(c.date).strftime("%d/%m/%Y"), c.text,
              f"({_money(c.cents, True)})" if c.cents < 0 else _money(c.cents, True)] for c in charges],
            ["Booking Date", "Payee", "Value"]),
    }
