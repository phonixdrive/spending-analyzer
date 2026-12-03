"""The planning part. Every expected number here was worked out by hand."""

from spending_analyzer.ask import ask, build_prompt, check, facts
from spending_analyzer.plan import (Row, Settings, afford, find_pay, make_plan, month_plus, nice_name, on_day, own_transfers, pay_dates, regular_payments,
                                    suggest_budget, usual_spending, ways_to_save)

TODAY = "2026-11-10"


def month_rows(m, groceries, netflix=-799):
    """One simple month: pay 2 x $500, rent $600, Netflix, groceries on the 8th and the 20th, $20 of dining on the 15th."""
    return [Row(f"{m}-01", "RENT", -60000, "Rent & Utilities"), Row(f"{m}-05", "NETFLIX", netflix, "Subscriptions"), Row(f"{m}-08", "ALDI", -groceries, "Groceries"),
            Row(f"{m}-15", "CHIPOTLE", -2000, "Dining"), Row(f"{m}-20", "ALDI", -groceries - 1, "Groceries")]


ROWS = month_rows("2026-09", 5000) + month_rows("2026-10", 7000, -899) + [
    Row("2026-11-01", "RENT", -60000, "Rent & Utilities"), Row("2026-11-05", "NETFLIX", -899, "Subscriptions"), Row("2026-11-08", "ALDI", -4000, "Groceries"),
    Row("2026-11-09", "NEW PLACE", -1500, "")] + [
    Row(d, "JOB", 50000, "Income") for d in ("2026-09-04", "2026-09-18", "2026-10-02", "2026-10-16", "2026-10-30")]


def test_dates():
    assert (month_plus("2026-11", 2), month_plus("2026-01", -1), on_day("2027-02", 31)) == ("2027-01", "2025-12", "2027-02-28")


def test_regular_payments_next_date_and_price_change():
    found = {p.store: p for p in regular_payments(ROWS, TODAY)}
    assert set(found) == {"RENT", "NETFLIX"}
    assert (found["RENT"].cents, found["RENT"].next, found["RENT"].change, found["RENT"].kind) == (60000, "2026-12-01", 0, "bill")
    assert (found["NETFLIX"].cents, found["NETFLIX"].next, found["NETFLIX"].change, found["NETFLIX"].kind) == (899, "2026-12-05", 100, "subscription")


def test_two_equal_coffees_are_not_a_bill():
    coffee = [Row("2026-09-10", "STARBUCKS", -585, "Dining"), Row("2026-10-10", "STARBUCKS", -585, "Dining")]
    assert regular_payments(coffee, "2026-10-20") == []


def test_a_plan_at_a_store_with_other_charges():
    rows = [Row("2026-09-18", "APPLE", -299, "Subscriptions"), Row("2026-10-18", "APPLE", -299, "Subscriptions"), Row("2026-10-02", "APPLE", -1999, "Subscriptions"),
            Row("2026-10-09", "APPLE", -499, "Subscriptions")]
    assert [(p.id, p.next) for p in regular_payments(rows, "2026-10-20")] == [("APPLE 299", "2026-11-18")]


def test_a_payment_that_stopped_is_gone_and_the_student_can_remove_one():
    assert [p.store for p in regular_payments(ROWS, "2026-12-20")] == []
    assert [p.store for p in regular_payments(ROWS, TODAY, not_bills=("NETFLIX",))] == ["RENT"]


def test_pay_every_two_weeks():
    [pay] = find_pay(ROWS, TODAY)
    assert (pay.cents, pay.every, pay_dates(pay, "2026-11-11", "2026-12-12")) == (50000, 14, ["2026-11-13", "2026-11-27", "2026-12-11"])


def test_pay_on_the_same_two_days():
    [pay] = find_pay([Row(d, "LIBRARY", 45000, "Income") for d in ("2026-09-04", "2026-09-18", "2026-10-02", "2026-10-18")], "2026-10-20")
    assert pay.every == 14                                                             # 2 is not 4, so this is not on the same days
    [pay] = find_pay([Row(d, "LIBRARY", 45000, "Income") for d in ("2026-09-04", "2026-09-18", "2026-10-04", "2026-10-19")], "2026-10-20")
    assert (pay.every, pay_dates(pay, "2026-10-21", "2026-12-10")) == (15, ["2026-11-04", "2026-11-19", "2026-12-04"])


def test_two_charges_at_a_store_with_many_things_are_not_a_bill():
    target = [Row("2026-09-10", "TARGET", -2000, "Health"), Row("2026-10-10", "TARGET", -2300, "Health")]
    assert regular_payments(target, "2026-10-20") == []


def test_card_payment_between_own_accounts_is_not_counted():
    card = [Row("2026-11-03", "CARD PAYMENT", -8000, "Transfers"), Row("2026-11-04", "CARD PAYMENT", 8000, "Transfers"), Row("2026-11-04", "VENMO", -8000, "Transfers")]
    assert own_transfers(card) == [card[2]]
    assert own_transfers([card[0]]) == [card[0]]


def test_left_to_spend():
    """In: 2 x 500 = 1000. Bills: 600 + 8.99. Usual groceries: (100.01 + 140.01) / 2 = 120.01, so the budget is 125. Dining 20. Planned: 145.
    Spent: 40 + 15 that is not sorted. Left: 145 - 55 = 90 for 20 days."""
    p = make_plan(ROWS, Settings(), TODAY)
    assert (p["money_in"], p["pay_so_far"], p["pay_to_come"], p["bills_paid"], p["bills_to_come"]) == (100000, 0, 100000, 60899, 0)
    assert (p["available"], p["budget"]["Groceries"], p["budget"]["Dining"], p["planned"]) == (39101, 12500, 2000, 14500)
    assert (p["spent_total"], p["not_sorted"], p["left"], p["days_left"], p["left_per_day"]) == (5500, 1, 9000, 20, 450)


def test_usual_spending_up_to_a_day():
    """Groceries on the 8th: (50 + 70) / 2 = 60."""
    assert usual_spending(ROWS, regular_payments(ROWS, TODAY), TODAY, until_day=10) == ({"Groceries": 6000}, 2)


def test_goal_lowers_what_is_left():
    """$600 until March with $200 saved is $400 in 4 months. 391.01 - 100 = 291.01 is still more than the planned 145, so a second goal has to cut."""
    p = make_plan(ROWS, Settings(goal_cents=60000, goal_saved=20000, goal_date="2027-03-12"), TODAY)
    assert (p["goal"], p["goal_months"], p["available"], p["left"]) == (10000, 4, 29101, 9000)
    p = make_plan(ROWS, Settings(goal_cents=100000, goal_date="2027-01-12"), TODAY)
    assert (p["goal"], p["available"], p["missing"] > 0, p["left"]) == (50000, -10899, True, -10899 - 5500)


def test_money_from_family_is_found():
    rows = ROWS + [Row("2026-09-03", "FAMILY", 20000, "Transfers"), Row("2026-10-03", "FAMILY", 30000, "Transfers")]
    p = make_plan(rows, Settings(), TODAY)
    assert (p["other_money"], p["money_in"]) == (25000, 125000)
    assert make_plan(rows, Settings(other_money=10000), TODAY)["money_in"] == 110000


def test_budget_cuts_easy_things_first():
    usual = {"Groceries": 20000, "Dining": 10000, "Shopping": 10000}
    assert suggest_budget(usual, 50000) == ({**dict.fromkeys(("Transport", "Entertainment", "Health", "Other"), 0), **usual}, 0)
    b, missing = suggest_budget(usual, 36000)
    assert (b["Groceries"], b["Dining"], b["Shopping"], missing) == (20000, 8000, 8000, 0)
    b, missing = suggest_budget(usual, 30000)
    assert (b["Groceries"], b["Dining"], b["Shopping"], missing) == (18000, 7000, 7000, 2000)


def test_afford():
    p = {"left": 9000, "days_left": 20, "left_per_day": 450}
    assert [afford(p, c)["answer"] for c in (2000, 6000, 9500)] == ["yes", "tight", "no"]
    assert (afford(p, 2000)["after"], afford(p, 2000)["per_day"]) == (7000, 350)


def test_forecast():
    """From Nov 10 with $300: pay 500 on the 13th and 27th and Dec 11 is after day 30, rent 600 on Dec 1, Netflix 8.99 on Dec 5."""
    f = make_plan(ROWS, Settings(balance=30000), TODAY)["forecast"]
    assert [(d, c) for d, _, c in f["events"]] == [("2026-11-13", 50000), ("2026-11-27", 50000), ("2026-12-01", -60000), ("2026-12-05", -899)]
    assert len(f["usual"]) == 31 and f["budget"][20] == 30000 + 100000 - 9000
    assert f["usual"][30] == 30000 + 100000 - 60899 - 14001 * 300 // 304
    assert make_plan(ROWS, Settings(), TODAY)["forecast"] is None


def test_ways_to_save_and_cancel():
    p = make_plan(ROWS, Settings(), TODAY)
    assert ways_to_save(ROWS, p)[0] == ("subscriptions", 899, [("NETFLIX", 899)])
    assert "NETFLIX" not in [x.store for x in make_plan(ROWS, Settings(cancelled=("NETFLIX",)), TODAY)["payments"]]


def test_names():
    assert [nice_name(s) for s in ("CHARTER SPECTRUM", "KOPI KOPI", "CVS", "7-ELEVEN", "WALMART")] == ["Spectrum", "Kopi Kopi", "CVS", "7-Eleven", "Walmart"]


def test_answers_only_use_the_facts():
    p = make_plan(ROWS, Settings(), TODAY)
    text = facts(p, ROWS, 2000)
    assert "Left to spend until November 30: $90.00, which is $4.50 a day" in text and "$70.00 left to spend" in text
    assert check("You have $90.00 left.", text, "") and not check("You have $95.00 left.", text, "")
    assert ask(p, ROWS, "Can I?", lambda prompt: "Yes, you have $1,234.00.") == (facts(p, ROWS), "code")
    assert ask(p, ROWS, "Can I?", lambda prompt: "You have $90.00 left.") == ("You have $90.00 left.", "model")
    assert "Can I?" in build_prompt(text, "Can I?")
