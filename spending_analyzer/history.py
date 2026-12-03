"""The student's saved answers. Answers from the model are never saved here, only answers that the student gave."""

import csv
from pathlib import Path

from .categorize import PastAnswer, dollars
from .cleanup import store_key
from .importer import to_cents


def load_history(path):
    if not path or not Path(path).exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return [PastAnswer(r["date"], r["store"], to_cents(r["amount"]), r["category"]) for r in csv.DictReader(f)]


def save_history(path, history):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "store", "amount", "category"])
        w.writerows([p.date, p.store, dollars(p.cents), p.category] for p in history)


def answer_for(charge, category):
    return PastAnswer(charge.date, store_key(charge.text), charge.cents, category)
