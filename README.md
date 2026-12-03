# Spending Analyzer

A budgeting app for students. You add the file from your bank, and the app shows what you have left to spend this month, which bills are coming, where your money went and what a savings goal changes. You can also ask it questions, like if you can afford a $60 ticket.

**Try it:** https://phonixdrive.github.io/spending-analyzer/ (it runs in your browser, and your files are not sent to us)

This is our final project for CSCI 4150 Introduction to Artificial Intelligence at RPI, Fall 2026.

![The home page of the app with the example student](docs/screenshot.png)

## What it does

| Step | What happens | Who does it |
|---|---|---|
| 1. Read | Reads CSV exports and PDF card statements from one or more accounts. It leaves out pending charges and charges that are in two files. | Code |
| 2. Sort | Puts every charge in one of 11 categories. It uses your past answers first, then a language model for new stores, and it asks you about the rest. | Code, language model, you |
| 3. Money in and out | Adds everything up in whole cents. Payments between your own accounts are not counted twice. | Code |
| 4. Plan | Finds your monthly bills and paydays, suggests a budget, puts money aside for your goal and shows your account for the next 30 days. | Code, and you can change every amount |
| 5. Ask | Answers questions about your money. | Code works out the numbers, the language model writes the answer, and code checks every dollar amount in it |

## Use your own bank file

**On the website.** Open [the app](https://phonixdrive.github.io/spending-analyzer/), press "Add my file" and pick a CSV or PDF. Three months or more works best. The app shows its guess for each store and you correct what is wrong. Everything stays in your browser. There is no language model on the website. If you want one, the app can copy the charges or your numbers so that you can paste them into an AI chat that you already use.

**With an AI app.** The [connector](connector/README.md) is an MCP server for apps like Claude Desktop. The AI app can then open your bank file, sort it with you and answer questions about your budget. The numbers still come from our code.

**On the command line.** This only sorts and adds up one month. It needs Python 3.9 or newer and nothing else.

```
git clone https://github.com/phonixdrive/spending-analyzer.git
cd spending-analyzer
python3 -m spending_analyzer statement.csv --history my_answers.csv --ask
```

A live model is off unless you turn it on with `--model live`. This needs `pip install anthropic` and your own API key. Names of people can still get through our privacy filter, so please do not send your real statement to a model without reading it first.

## The example students

The website opens with an example student, so you can try everything without your own file. It is a changed copy of real card statements from one of us, with rent, pay and a checking account added. Student A and Student B are made up, and they are the ones we used for the tests in our paper. [data/README.md](data/README.md) says what we changed.

## Repeat our results

Every prompt and reply from our tests is saved, so this does not call a model and does not cost anything.

```
pip install -r requirements.txt
python3 experiments/run_all.py      # builds every prompt again, checks it and scores the saved replies (about a minute)
python3 experiments/plan_check.py   # checks the bills and the plan for the next month
python3 experiments/figures.py      # draws the figures of the paper
python3 -m pytest                   # 122 tests
node tests/test_demo.mjs            # sorting on the website gives the same answers as in Python (15,336 checks)
node tests/test_plan.mjs            # plans on the website are the same as in Python (1,455 checks)
```

`experiments/results/results.json` has the numbers. This is where the main ones in our paper come from.

| In the paper | Key in results.json | Code |
|---|---|---|
| Real store names (Q1) | `real_cards` | `experiments/real_cards.py` |
| The mistakes, sorted by reason | `real_cards.audit` | `experiments/real_cards_audit.csv` |
| Whole months (Q2) | `months`, `small_charges`, `bills` | `experiments/months.py` |
| Attack lines (Q3) | `attacks` | `experiments/attacks.py` |
| Bank files, records, privacy (Q3) | `code_only` | `experiments/no_model.py` |
| Summaries (Q3) | `summaries` | `experiments/summaries.py`, `experiments/summary_judgments.csv` |
| The plan | `plan_check.json` | `experiments/plan_check.py` |

`experiments/run_log.csv` lists the 87 model runs of the tests. 81 used Claude Haiku 5.5 and 6 used Claude Opus 5.5, both at medium effort. Each run was a new chat that only read the prompt. The example student on the website has seven more saved replies from Claude Haiku 5.5, one for sorting November and six for the questions. They are in `data/example/` and are not part of the results.

## What is in here

| Folder | What it has |
|---|---|
| `spending_analyzer/` | The Python code. `importer`, `cleanup`, `categories`, `categorize` and `compute` read, sort and add up. `plan` makes the plan, `ask` and `explain` use the language model for text |
| `docs/` | The website and the [system card](docs/system_card.md) |
| `connector/` | The MCP server for AI apps |
| `data/` | The students, the real store names, the attack lines and the private lines |
| `experiments/` | The tests of the paper, with every prompt, reply and result |
| `tests/` | Tests for the Python code, the website and the connector |

The version that we finished first only sorted and added up. It is still here under the tag [`v1`](https://github.com/phonixdrive/spending-analyzer/tree/v1).

## License

The code is under the MIT license. The real store names come from [Purchase Card Transactions](https://catalog.data.gov/dataset/purchase-card-transactions), District of Columbia Office of Contracting and Procurement, Open Data DC, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We cleaned and sampled them. PDF files are read with [PDF.js](https://mozilla.github.io/pdf.js/) by Mozilla, under the Apache 2.0 license.
