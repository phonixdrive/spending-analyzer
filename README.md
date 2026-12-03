# Spending Analyzer

Sorts one month of a student's bank statement into 11 categories, adds it up, finds the monthly bills and writes a short summary.

- **Code** does everything that can be checked: which rows count, totals in cents, past answers, monthly bills.
- **A language model** only reads the store names that code cannot settle, and it has to say if it is sure.
- **The student** answers what is left. Only these answers are saved and used again.

Final project for CSCI 4150 Introduction to Artificial Intelligence at RPI, Fall 2026.

**Demo:** https://phonixdrive.github.io/spending-analyzer/ (runs in your browser, nothing is sent anywhere)

![The demo asks about a Target charge](docs/screenshot.png)

## Use it

You only need Python 3.9 or newer. The app has no other requirements.

```
git clone https://github.com/phonixdrive/spending-analyzer.git
cd spending-analyzer
python3 -m spending_analyzer data/student_a/2026-10.csv --history data/student_a/answers_before_october.csv --model saved
```

This shows October of our made-up Student A with the reply of the model that we saved. Add `--ask` to answer the open questions.

With your own file, start without a model. The app asks you about every charge that it cannot settle, saves your answers, and uses them the next time.

```
python3 -m spending_analyzer statement.csv --history my_answers.csv --ask
```

A live model is off unless you turn it on with `--model live`, and `--hide "Maria,Lopez"` takes names out of everything that goes to it. This needs `pip install anthropic` and your own API key. **Do not use this with your real bank statement.** Our own test shows that names of people can still get through the privacy filter.

## Repeat our results

Every prompt and reply from our tests is saved, so this does not call a model and does not cost anything.

```
pip install -r requirements.txt
python3 experiments/run_all.py      # builds every prompt again, checks it, and scores the saved replies (about a minute)
python3 experiments/figures.py      # draws the figures of the paper
python3 -m pytest                   # 102 tests
node tests/test_demo.mjs            # the demo gives the same answers as the Python code on 15,336 checks
```

`experiments/results/results.json` has all numbers. This is where the main ones in our paper come from:

| In the paper | Key in results.json | Code |
|---|---|---|
| Real store names (Q1) | `real_cards` | `experiments/real_cards.py` |
| The mistakes, sorted by reason | `real_cards.audit` | `experiments/real_cards_audit.csv` |
| Whole months (Q2) | `months`, `small_charges`, `bills` | `experiments/months.py` |
| Attack lines (Q3) | `attacks` | `experiments/attacks.py` |
| Bank files, records, privacy (Q3) | `code_only` | `experiments/no_model.py` |
| Summaries (Q3) | `summaries` | `experiments/summaries.py`, `experiments/summary_judgments.csv` |

`experiments/run_log.csv` lists all 87 model runs with the model, the time and the length. 81 used Claude Haiku 5.5 and 6 used Claude Opus 5.5, both at medium effort. Each run was a new chat that only read the prompt. If you change a prompt, `run_all.py` writes it to `experiments/todo/` and says that its reply is missing.

## What is in here

| Folder | What it has |
|---|---|
| `spending_analyzer/` | The app: `importer`, `cleanup`, `categories`, `categorize`, `compute`, `explain`, `llm`, `history`, `pipeline` |
| `data/` | Two made-up students, the real store names, the attack lines and the private lines. See [data/README.md](data/README.md) |
| `experiments/` | The tests of the paper, with every prompt, reply and result |
| `docs/` | The demo and the [system card](docs/system_card.md) |
| `tests/` | Tests for the Python code and the demo |

## License

The code is under the MIT license. The real store names come from [Purchase Card Transactions](https://catalog.data.gov/dataset/purchase-card-transactions), District of Columbia Office of Contracting and Procurement, Open Data DC, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We cleaned and sampled them. Everything else in `data/` is made up.
