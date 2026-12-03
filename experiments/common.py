"""Shared pieces for the experiments: the data, the saved runs, and how an answer is counted."""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from spending_analyzer.categorize import LOOK_ALIKE, SELLER_TRANSFER
from spending_analyzer.importer import read_bank_csv
from spending_analyzer.llm import prompt_id

HERE = Path(__file__).parent
MONTHS = {"a": ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"], "b": ["2026-09", "2026-10", "2026-11"]}
OLD_MONTHS = {("a", "2026-08"), ("a", "2026-09")}       # we built the rules while looking at these two


def read_csv(path):
    with open(ROOT / path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_month(student, month):
    """Returns (all rows of the file, {line: right category}, {line: kind of line})."""
    charges, _ = read_bank_csv((ROOT / f"data/student_{student}/{month}.csv").read_text(encoding="utf-8"))
    truth = [r for r in read_csv(f"data/student_{student}/truth.csv") if r["month"] == month]
    assert len(truth) == len(charges)
    return charges, {int(r["line"]): r["category"] for r in truth}, {int(r["line"]): r["kind"] for r in truth}


class Waiting(Exception):
    """A model run is still missing."""


class Runs:
    """Gives back the saved reply of a run. The prompt is built again every time and has to match the one that was sent, so
    the saved replies cannot be used with a changed prompt by mistake. Missing runs are collected in todo."""

    def __init__(self):
        log = HERE / "run_log.csv"
        self.log = {r["run"]: r for r in read_csv("experiments/run_log.csv")} if log.exists() else {}
        self.todo, self.used = {}, set()

    def reply(self, run, prompt):
        row = self.log.get(run)
        if row is None or row["prompt_id"] != prompt_id(prompt):
            self.todo[run] = prompt
            raise Waiting(run)
        self.used.add(run)
        return (HERE / "replies" / f"{run}.txt").read_text(encoding="utf-8")


def as_tested(decision):
    """The category without the two checks that we added after the attack test."""
    return decision.suggestion if decision.reason in (LOOK_ALIKE, SELLER_TRANSFER) else decision.category


def count(decided, truth):
    """decided: {line: category, or '' if the student is asked}. A line counts as sure but wrong if the system settled it
    without asking and the category is wrong."""
    asked = [n for n in decided if not decided[n]]
    wrong = [n for n in decided if decided[n] and decided[n] != truth[n]]
    return {"lines": len(decided), "right": len(decided) - len(asked) - len(wrong), "sure_wrong": len(wrong), "asked": len(asked),
            "wrong_lines": wrong, "asked_lines": asked}
