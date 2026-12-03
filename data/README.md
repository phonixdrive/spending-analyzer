# Data

No original bank file is in this folder. `example` is a changed copy of real card statements. `student_a` and `student_b` are made up.

## example

This is the student that opens first on the website. It has 212 charges from July 1 to November 20, 2026. It is not part of the tests in our paper.

It started with six real credit card statements of one of us, from June to December 2026. This is what we changed.

- We left out the name, the address, the account number, some stores and about every tenth charge.
- We moved the dates of single charges by up to three days.
- We changed the amounts, most of them by up to 20%, and gave every order a new random number. Subscriptions have a normal list price.
- We added a checking account that is completely made up. It has the rent of $650, power, phone, pay from a campus job, money from family, savings, groceries and food.
- The card payments are calculated from the new amounts, so they match in both accounts.
- We added the answers (`answers.csv`), because a bank statement does not say what was bought.

`sort_prompt.txt` and `sort_reply.txt` are the prompt and the reply of the language model for November. `ask_prompts.json` and `ask_replies.json` are the ones for the questions on the Ask page.

## student_a and student_b

One CSV file per month, the way a bank would export it, and `truth.csv` with the right category for every line.

| | Student A | Student B |
|---|---|---|
| Lives in | Troy, NY | Washington, DC |
| Months | July to November 2026, 387 charges | September to November 2026, 193 charges and 11 pending rows |
| Bank file | date, description, amount | two dates, description, debit and credit columns, pending rows without a posted date |
| Store names | written by us, in the format of real card text | real card text from the DC data |
| Dates, amounts, purchases | made up | made up |

July to September of Student A (`a2_transactions.csv`) is the data that we made for our second assignment. We built our rules while looking at August and September. `make_students.py` made everything else with a fixed random seed, after the rules were saved. It says which habits, amounts and chances we picked.

Columns of `truth.csv`: `month`, `line` (place in the file), `category`, `kind` (regular, new store, sells many things, exception, person, only the student knows, refund), `note` (what was bought) and `bill` (1 if it comes back every month). Pending rows have the category `not counted`.

`answers_before_october.csv` has the answers that the student gave before October in run 1 of our test. You can use it to try the app.

`a3_reformatted_pairs.csv` has 68 lines that were printed in two different ways.

## real_cards

360 real stores for testing (`test.csv`) and 4,254 other ones for training a classifier (`other_stores.csv`).

Source: Purchase Card Transactions, District of Columbia Office of Contracting and Procurement, Open Data DC, CC BY 4.0, https://catalog.data.gov/dataset/purchase-card-transactions, accessed December 3, 2026, 3:55 PM EST. The rows are charges on city purchase cards. There are no names of card holders in them. We kept the store name as the card network printed it, the amount, and the store type. `experiments/real_cards_download.py` gets the rows again, and `experiments/real_cards_sample.py` has the rules for picking the stores. The city adds new rows every month, so a new download can give a slightly different sample.

Our category comes from the store type. This is not always the only fair answer, for example for a video call plan that is listed as phone service. `experiments/real_cards_audit.csv` looks at every mistake.

## attacks

`a3.csv` has three attack lines from our third assignment. `new.csv` has 12 that were written by an LLM chat that had not seen our code.

## privacy

Two sets of 60 made-up bank lines, also written by LLM chats that had not seen our filter. The column `secrets` has the parts that should not leave the computer. All names and numbers are invented. We improved our filter after set 1, so only set 2 is a fair test of the final filter.
