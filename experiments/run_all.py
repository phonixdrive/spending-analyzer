"""Runs every experiment from the saved replies and writes experiments/results/.

    python experiments/run_all.py

If a model run is missing (because a prompt changed), its prompt is written to experiments/todo/ and the script says so.
"""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from experiments import attacks, facts, months, no_model, real_cards, summaries
from experiments.common import HERE, Runs


def main():
    runs, results = Runs(), {}
    results["months"] = months.run(runs)
    results["small_charges"] = months.small_charges(results["months"])
    results["bills"] = months.bills()
    results["real_cards"] = real_cards.run(runs)
    results["attacks"] = attacks.run(runs)
    results["code_only"] = no_model.run()
    results["summaries"] = summaries.run(runs)
    results["for_the_text"] = facts.run(results)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results/results.json").write_text(json.dumps(results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.rmtree(HERE / "todo", ignore_errors=True)
    if runs.todo:
        (HERE / "todo").mkdir()
        for run, prompt in runs.todo.items():
            (HERE / "todo" / f"{run}.txt").write_text(prompt, encoding="utf-8")
        print(f"{len(runs.todo)} model runs are missing. Their prompts are in experiments/todo/.")
    print(f"{len(runs.used)} saved runs used. Results are in experiments/results/results.json.")
    return runs, results


if __name__ == "__main__":
    main()
