"""Command line app.

    python -m spending_analyzer statement.csv --month 2026-10 --history answers.csv
    python -m spending_analyzer statement.csv --month 2026-10 --history answers.csv --ask     (answer the questions now)
"""

import argparse
import sys
from collections import Counter

from .categories import CATEGORIES
from .categorize import dollars
from .cleanup import store_key
from .history import answer_for, load_history, save_history
from .importer import ImportProblem, read_bank_csv
from .llm import NoSavedReply, live_model, saved_replies
from .pipeline import analyze


def show(report, notes):
    t, money = report["totals"], lambda c: dollars(c, sign=False)
    print(f"\n{report['month']}: {len(report['counted'])} charges counted")
    for note in notes:
        print("  note:", note)
    for c, why in report["left_out"]:
        print(f"  not counted: {c.date} {c.text[:40]} {dollars(c.cents)} ({why})")
    print(f"\n  Spending   {money(t['spending']):>11}\n  Income     {money(t['income']):>11}\n")
    for name, cents in t["by_category"].items():
        print(f"  {name:17} {money(cents):>11}")
    if report["bills"]:
        print("\n  Monthly bills: " + ", ".join(f"{s.title()} {money(v)}" for s, v in report["bills"].items()))
    who = Counter(d.by for d in report["decisions"])
    print("\n  Sorted by: " + ", ".join(f"{k} {v}" for k, v in who.items()))
    if report["open_questions"]:
        print(f"\n  {report['questions']} charges need your answer ({money(t['not_sorted'])} not in the totals yet):")
        by_line = {c.line: c for c in report["counted"]}
        for d in report["open_questions"]:
            c = by_line[d.line]
            guess = f" Maybe {d.suggestion}?" if d.suggestion else ""
            print(f"    {c.date} {store_key(c.text)[:28]:28} {dollars(c.cents):>9}  {d.reason}.{guess}")


def ask_student(report):
    by_line, answers = {c.line: c for c in report["counted"]}, {}
    menu = "  ".join(f"{n}={c}" for n, c in enumerate(CATEGORIES, 1))
    print(f"\nType a number, or press enter to use the guess.\n{menu}")
    for d in report["open_questions"]:
        c = by_line[d.line]
        while True:
            typed = input(f"{c.date} {store_key(c.text)} {dollars(c.cents)} [{d.suggestion or 'no guess'}]: ").strip()
            if typed.isdigit() and 1 <= int(typed) <= len(CATEGORIES):
                answers[d.line] = CATEGORIES[int(typed) - 1]
                break
            if not typed and d.suggestion:
                answers[d.line] = d.suggestion
                break
    return answers


def main(argv=None):
    p = argparse.ArgumentParser(prog="spending_analyzer", description="Sorts one month of a bank export and explains it.")
    p.add_argument("statement", help="CSV file from your bank")
    p.add_argument("--month", help="the month to look at, like 2026-10 (default: the newest month in the file)")
    p.add_argument("--history", help="CSV file with your saved answers")
    p.add_argument("--ask", action="store_true", help="answer the open questions now and save them to --history")
    p.add_argument("--model", choices=["off", "saved", "live"], default="off", help="how to reach the language model")
    p.add_argument("--model-name", default="claude-haiku-5-5")
    p.add_argument("--replies", default="experiments", help="folder with run_log.csv and replies, for --model saved")
    p.add_argument("--hide", default="", help="names to hide from the model, with commas between them")
    a = p.parse_args(argv)
    ask_model = {"off": lambda: None, "saved": lambda: saved_replies(a.replies), "live": lambda: live_model(a.model_name)}[a.model]()
    try:
        with open(a.statement, encoding="utf-8-sig") as f:
            charges, notes = read_bank_csv(f.read())
        month = a.month or max(c.month for c in charges)
        history = load_history(a.history)
        hide = [w.strip() for w in a.hide.split(",") if w.strip()]
        report = analyze(charges, month, history, ask_model, hide, write=False)
        show(report, notes)
        answers = ask_student(report) if a.ask and report["open_questions"] else {}
        if answers and a.history:
            by_line = {c.line: c for c in report["counted"]}
            save_history(a.history, history + [answer_for(by_line[n], cat) for n, cat in answers.items()])
            print(f"\nSaved {len(answers)} answers to {a.history}.")
        final = analyze(charges, month, history, ask_model, hide, answers)
        print(f"\n  Summary (written by {final['summary_by']}):\n  {final['summary']}\n")
    except (ImportProblem, NoSavedReply, FileNotFoundError) as problem:
        sys.exit(f"Stopped: {problem.args[0] if problem.args else problem}")


if __name__ == "__main__":
    main()
