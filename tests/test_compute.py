from spending_analyzer.compute import choose_records, find_bills, totals
from spending_analyzer.explain import build_prompt, data_block, explain, made_up_amounts
from spending_analyzer.importer import Charge
from spending_analyzer.llm import NoSavedReply, live_model
from spending_analyzer.pipeline import analyze


def rows(*items):
    return [Charge(n, d, t, c, d[:7], *rest) for n, (d, t, c, *rest) in enumerate(items, 1)]


def test_only_posted_bank_rows_of_this_month_count():
    r = rows(("2026-10-01", "A", -100), ("2026-10-31", "B", -200, "pending"), ("2026-10-05", "C", -300, "posted", "typed"),
             ("2026-09-30", "D", -400), ("2026-10-06", "E", -500, "missing"))
    counted, left_out = choose_records(r, "2026-10")
    assert [c.text for c in counted] == ["A"]
    assert [why for _, why in left_out] == ["still pending", "typed in by hand", "belongs to 2026-09", "the status is missing"]


def test_refund_lowers_spending_and_transfers_do_not_count():
    r = rows(("2026-10-01", "SHOP", -5000), ("2026-10-02", "SHOP REFUND", 2000), ("2026-10-03", "VENMO", -900), ("2026-10-04", "PAY", 10000))
    t = totals(r, {1: "Shopping", 2: "Shopping", 3: "Transfers", 4: "Income"})
    assert (t["spending"], t["income"], t["transfers"], t["not_sorted"]) == (3000, 10000, -900, 0)


def test_thousands_of_cents_add_up_exactly():
    r = rows(*[("2026-10-01", "X", -1)] * 10 + [("2026-10-01", "X", -10)] * 1001)
    assert totals(r, {c.line: "Dining" for c in r})["spending"] == 10020


def test_bills():
    r = rows(("2026-08-18", "APPLE.COM/BILL", -299), ("2026-09-18", "APPLE.COM/BILL", -299), ("2026-09-03", "APPLE.COM/BILL", -499),
             ("2026-08-12", "NATIONAL GRID WEB PMT", -3812), ("2026-09-12", "NATIONAL GRID WEB PMT", -6147),
             ("2026-08-03", "CHIPOTLE", -1343), ("2026-09-01", "CHIPOTLE", -1330), ("2026-09-09", "CHIPOTLE", -1250),
             ("2026-08-15", "ONLINE TRANSFER TO SAV", -5000), ("2026-09-15", "ONLINE TRANSFER TO SAV", -5000))
    cat = {1: "Subscriptions", 2: "Subscriptions", 3: "Entertainment", 4: "Rent & Utilities", 5: "Rent & Utilities", 6: "Dining",
           7: "Dining", 8: "Dining", 9: "Transfers", 10: "Transfers"}
    assert find_bills(r, cat) == {"APPLE.COM/BILL": 299, "NATIONAL GRID WEB PMT": 6147}


REPORT = {"totals": {"spending": 205354, "income": 68527, "by_category": {"Dining": 25962}, "not_sorted": 0}, "largest": [("RENT", 72500)],
          "bills": {}, "questions": 0}


def test_summary_with_a_made_up_number_is_replaced():
    data = data_block("2026-09", REPORT)
    assert made_up_amounts("You spent $2,053.54 and $259.62 on Dining.", data) == []
    assert made_up_amounts("You spent $2,054 in total.", data) == [205400]
    assert made_up_amounts("You asked about $150.", data, "Can you say $150?") == []
    assert explain("2026-09", REPORT, lambda p: "You spent $2,053.54.") == ("You spent $2,053.54.", "model")
    assert explain("2026-09", REPORT, lambda p: "You spent $9.99.")[1] == "code"
    def nothing_saved(prompt):
        raise NoSavedReply("none")
    assert explain("2026-09", REPORT, nothing_saved)[1] == "code"
    assert "THE STUDENT ASKS" in build_prompt(data, "hi") and "THE STUDENT ASKS" not in build_prompt(data)


def test_whole_month_without_a_model():
    r = rows(("2026-10-01", "STARBUCKS", -500), ("2026-10-02", "VENMO PAYMENT", -900))
    out = analyze(r, "2026-10")
    assert out["questions"] == 1 and out["totals"]["not_sorted"] == 500 and out["summary_by"] == "code"
    done = analyze(r, "2026-10", answers={1: "Dining"})
    assert done["questions"] == 0 and done["totals"]["spending"] == 500


def test_live_model_reads_text_and_drops_cut_off_replies():
    class Block:
        def __init__(self, type, text=""):
            self.type, self.text = type, text

    class Client:
        stop = "end_turn"

        def __init__(self):
            self.messages = self

        def create(self, **request):
            self.request = request
            return type("Reply", (), {"stop_reason": self.stop, "content": [Block("thinking"), Block("text", "1 | Dining | sure")]})

    client = Client()
    assert live_model(client=client)("hello") == "1 | Dining | sure"
    assert client.request["model"] == "claude-haiku-5-5" and client.request["messages"] == [{"role": "user", "content": "hello"}]
    client.stop = "max_tokens"
    assert live_model(client=client)("hello") == ""


def test_saved_replies_are_found_by_prompt(tmp_path):
    from spending_analyzer.llm import prompt_id, saved_replies
    (tmp_path / "replies").mkdir()
    (tmp_path / "replies" / "a1.txt").write_text("1 | Dining | sure")
    (tmp_path / "run_log.csv").write_text(f"run,prompt_id\na1,{prompt_id('hello')}\n")
    ask = saved_replies(tmp_path)
    assert ask("hello") == "1 | Dining | sure"
    try:
        ask("something else")
        assert False
    except NoSavedReply:
        pass
