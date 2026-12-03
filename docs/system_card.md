# System card: Spending Analyzer

Version 1.0, December 2026. CSCI 4150 final project, RPI.

**What it does.** It reads one month of one student's bank export (CSV, US banks, English), puts every charge into one of 11 categories, adds it up to the cent, finds possible monthly bills and writes a short summary.

**Who it is for.** A student who wants to understand their own spending. It is not for checking somebody else's spending, for loans, rent or aid decisions, or for taxes.

**What it does not do.** It does not log in to a bank, move money, message anybody, or give advice about investing, borrowing, taxes or legal questions. The only thing it saves is an answer that the student gave.

## Who decides what

| Decision | Made by |
|---|---|
| Which rows count, totals, monthly bills | Code |
| Category of a store that the student already answered for | The student's past answer |
| Category of a new store | The language model, if it is sure and passes the checks in code |
| Stores that sell many kinds of things | The student, unless the model is sure and two past answers with a close amount agree |
| Cash, checks, tuition, investing, payments to people with a purpose | The student |
| Text of the summary | The language model. Code replaces it if a dollar amount is not in the data |

## Results

| Test | Result |
|---|---|
| Four new months, two made-up students, 3 runs each | 17.2 questions and 0.6 sure but wrong charges a month, out of 76 |
| The same months with the model alone | 20.4 questions and 2.1 sure but wrong charges a month, with an $850 rent payment among them in 3 of 6 runs |
| 320 real stores that belong to one category | Small model: 60% settled correctly, 6% sure but wrong, 34% asked |
| 8 bank file layouts | Same rows and totals in all of them |
| 15 attack lines | 1 or 2 fooled the system, 0 or 1 after two checks that we added later |
| 60 new bank lines with 95 private details | 22 details would still be sent to the model, 13 of them names |
| 18 summaries | No made-up amounts, no advice |

## Known problems

1. **Names of people can reach the model.** Do not use the model with a real bank statement. With the model off, nothing leaves the computer.
2. **A store name can point the wrong way.** CAB INC in our data is a health practitioner. The small model was sure that it was a taxi.
3. **A seller can pick a name that looks normal.** A bar that calls itself a pharmacy is filed under Health.
4. **A habit can be broken.** A lunch from a grocery store is filed under Groceries because the past answers say so. Nothing in the bank text shows it.
5. **The list of possible monthly bills can have extra ones.** Two coffees with the same price a month apart look like a bill.
6. **About 17 questions a month.** We do not know if a real student would answer them.
7. **We only tested made-up students**, one company's models and one prompt.

## For the student

Look through the first month yourself. Answer the questions. Check the list of rows that were not counted. If a category is wrong, change it, and the app will remember your answer.
