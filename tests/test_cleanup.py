import pytest

from spending_analyzer.cleanup import find_private, hide_private, store_key


@pytest.mark.parametrize("text,key", [
    ("CHECKCARD 0921 TARGET T-1849 LATHAM NY 64499509579", "TARGET"), ("TARGET.COM * 800-591-3869 MN", "TARGET"),
    ("PURCHASE AUTHORIZED ON 09/10 APPLE.COM/BILL CUPERTINO CA CARD 4821", "APPLE.COM/BILL"),
    ("WM SUPERCENTER #2341 TROY NY", "WALMART"), ("WAL-MART #1985", "WALMART"),
    ("UBER *TRIP HELP.UBER.COM CA", "UBER TRIP"), ("UBER *EATS HELP.UBER.COM CA", "UBER EATS"), ("UBER TRIP G5V3R", "UBER TRIP"),
    ("LYFT *RIDE TUE 11PM LYFT.COM CA", "LYFT RIDE"), ("AMZN MKTP US*N8N6V7BMA AMZN.COM/BILL WA", "AMAZON"),
    ("AMAZON PRIME*DJP7WVGSQ AMZN.COM/BILL WA", "AMAZON PRIME"), ("SQ *KOPI KOPI TROY NY", "KOPI KOPI"),
    ("DEBIT CARD PURCHASE - SQ *KOPI KOPI TROY, NY.", "KOPI KOPI"), ("SQ *SQ *ANDY'S PIZZA FOGGY", "ANDY'S PIZZA FOGGY"),
    ("7-ELEVEN 34012 ALBANY NY", "7-ELEVEN"), ("BESTBUYCOM806676425347", "BEST BUY"), ("PAYPAL *KJ8STUDIO", "KJ8STUDIO"),
    ("ACH DEBIT RIVERVIEW PROP MGMT RENT 0926", "RIVERVIEW PROP MGMT RENT"), ("UNIQLO USA LLC NEW YORK NY", "UNIQLO USA LLC"),
    ("HUDSON DINING DES:PAYROLL ID:99X1 INDN:SAM STUDENT CO ID:12345 PPD", "HUDSON DINING PAYROLL PPD"),
    ("1234 5678", "1234 5678"),
])
def test_store_key(text, key):
    assert store_key(text) == key


@pytest.mark.parametrize("secret", ["4821", "5185550123", "518-555-0123", "(518) 555-0123", "518.555.0123", "9145667201", "8J2QAQD1",
                                    "4111 1111 1111 1111", "sam@example.com", "SAM STUDENT"])
def test_private_details_are_removed(secret):
    text = {"4821": "STARBUCKS CARD  4821", "9145667201": "PAYROLL PPD ID: 9145667201", "8J2QAQD1": "TRANSFER REF #8J2QAQD1",
            "SAM STUDENT": "HUDSON DINING DES:PAYROLL INDN:SAM STUDENT CO ID:12345"}.get(secret, f"STORE {secret} TROY NY")
    assert secret not in hide_private(text) and find_private(text)


def test_names_on_the_students_list_are_removed():
    assert hide_private("RENT TO MARIA LOPEZ", ["Maria", "Lopez"]) == "RENT TO [name] [name]"


def test_store_names_and_short_store_numbers_stay():
    for text in ("CITY OF TROY PARKING TROY NY", "WM SUPERCENTER #2341 TROY NY", "CHECKCARD 0921 ALDI LATHAM NY"):
        assert hide_private(text) == text
