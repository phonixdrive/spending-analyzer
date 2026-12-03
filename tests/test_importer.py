import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
from experiments.bank_layouts import layouts
from spending_analyzer.importer import Charge, ImportProblem, merge_exports, read_bank_csv, to_cents

ROWS = [Charge(1, "2026-10-02", "CHECKCARD 1001 TARGET T-1849 LATHAM NY", -2841, "2026-10"),
        Charge(2, "2026-10-05", "STARBUCKS STORE 08812 TROY, NY", -675, "2026-10"),
        Charge(3, "2026-10-09", "DIRECT DEP HUDSON DINING SVC PAYROLL", 34302, "2026-10"),
        Charge(4, "2026-10-14", "ACH DEBIT RIVERVIEW PROP MGMT RENT", -72500, "2026-10"),
        Charge(5, "2026-10-14", "AMAZON.COM REFUND", 4753, "2026-10"),
        Charge(6, "2026-10-23", "SQ *KOPI KOPI TROY NY", -775, "2026-10"),
        Charge(7, "2026-10-30", "CAPITAL ONE MOBILE PMT", -125982, "2026-10")]


@pytest.mark.parametrize("name", list(layouts(ROWS)))
def test_every_layout_gives_the_same_rows(name):
    got, _ = read_bank_csv(layouts(ROWS)[name])
    assert [(c.date, c.text, c.cents) for c in got] == [(c.date, c.text, c.cents) for c in ROWS]


@pytest.mark.parametrize("text,cents", [("$1,234.50", 123450), ("(12.34)", -1234), ("12.34-", -1234), ("-0.99", -99), (".5", 50),
                                        ("−12.00", -1200), ("12.34 CR", 1234), ("12.34 DR", -1234), ("abc", None), ("", None)])
def test_amounts(text, cents):
    assert to_cents(text) == cents


def test_stops_if_money_out_is_unclear():
    with pytest.raises(ImportProblem):
        read_bank_csv("Date,Description,Amount\n2026-10-01,A,5.00\n2026-10-02,B,6.00\n")


def test_stops_on_a_file_without_charges():
    for text in ("", "hello,world\n1,2\n", "Date,Description,Amount\n"):
        with pytest.raises(ImportProblem):
            read_bank_csv(text)


def test_pending_rows_are_marked():
    rows, _ = read_bank_csv("Date,Posted Date,Description,Debit,Credit\n2026-10-01,2026-10-02,A,5.00,\n2026-10-30,,B,6.00,\n")
    assert [c.status for c in rows] == ["posted", "pending"]


def test_overlapping_exports_count_each_charge_once():
    coffee = lambda n, d: Charge(n, d, "COFFEE", -500, "2026-10")
    first = [coffee(1, "2026-10-01"), coffee(2, "2026-10-01"), coffee(3, "2026-10-03")]
    second = [coffee(1, "2026-10-03"), coffee(2, "2026-10-04")]
    assert [c.date for c in merge_exports(first, second)] == ["2026-10-01", "2026-10-01", "2026-10-03", "2026-10-04"]
