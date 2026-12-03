# System card: Spending Analyzer

Version 2.0, December 2026. CSCI 4150 final project, RPI.

**What it does.** It reads a student's bank files (CSV from US banks in English, or a PDF card statement), sorts the charges into 11 categories, adds up money in and money out, finds monthly bills and paydays, suggests a budget, plans a savings goal, shows the account for the next 30 days and answers questions about these numbers.

**Who it is for.** A student who wants to plan their own spending. It is not for checking somebody else's spending, for decisions about loans, rent or aid, or for taxes.

**What it does not do.** It does not log in to a bank, move money, cancel anything or message anybody. It does not give advice about investing, borrowing, taxes or legal questions.

## Who decides what

| Decision | Made by |
|---|---|
| Which charges count, totals, bills, paydays, budget, forecast | Code |
| Category of a store that the student already answered for | The student's past answer |
| Category of a new store | The language model, if it is sure and passes the checks in code |
| Stores that sell many kinds of things | The student, unless the model is sure and two past answers with a close amount agree |
| Cash, checks, tuition, investing, payments to people with a purpose | The student |
| Budget amounts, goal, balance, what is a bill | The student can change all of them |
| Text of answers and summaries | The language model. Code does not show it if a dollar amount is not in the data |

## Where the data goes

| | What leaves the computer |
|---|---|
| Website with own files | Nothing. Files and answers stay in the browser |
| Website, "Copy" buttons | What the student pastes into another AI chat |
| Connector | The charges and numbers that the AI app asks for go to the company behind that app |
| Command line with `--model live` | New store names without dates and long numbers |

## Results

| Test | Result |
|---|---|
| Four new months, two made-up students, 3 runs each | 17.2 questions and 0.6 sure but wrong charges a month, out of 76 |
| The same months with the model alone | 20.4 questions and 2.1 sure but wrong charges a month, with an $850 rent payment among them in 3 of 6 runs |
| 320 real stores that belong to one category | Small model: 60% settled correctly, 6% sure but wrong, 34% asked |
| 8 bank file layouts | Same charges and totals in all of them |
| Six real card statements as PDF, on the owner's computer | 177 charges, and all six add up to the printed totals |
| Monthly payments of the two made-up students | All 65 found, nothing wrong on the list |
| Plan for the next month, two made-up students | Bills within $41, pay within $14, other spending off by $45 and $399 |
| 15 attack lines | 1 or 2 fooled the system, 0 or 1 after two checks that we added later |
| 60 new bank lines with 95 private details | 22 details would still be sent to the model, 13 of them names |
| 18 summaries | No made-up amounts, no advice |

## Known problems

1. **Names of people can reach the model.** This is also true for the connector. With the model off, nothing leaves the computer.
2. **The plan is only as good as the months before.** In our check one student spent $399 more than usual in November, and the app could not know that.
3. **Cash and other accounts are missing** if the student does not add them.
4. **A store name can point the wrong way.** CAB INC in our data is a health practitioner. The small model was sure that it was a taxi.
5. **A seller can pick a name that looks normal.** A bar that calls itself a pharmacy is filed under Health.
6. **A habit can be broken.** A lunch from a grocery store is filed under Groceries because the past answers say so.
7. **An answer can be a bit too sure.** In one of our saved answers the model says that the savings for this month are "already set aside", but they are only planned. The check in code only looks at the dollar amounts.
8. **The first setup takes time.** With the six real card statements the app had 33 stores to sort and a guess for 27 of them.
9. **PDF files are only tested with Capital One card statements.** For other banks the CSV file is safer.
10. **No real student has tested the plan or the connector yet.** The tests with the model used made-up students, one company's models and one prompt.

## For the student

Look through the first months yourself and correct the guesses. Answer the questions. Check the list of bills. If a category is wrong, change it, and the app remembers your answer.
