"""The 11 categories, and the stores and lines that need special care."""

import re

# What each category means. The language model gets these definitions, and our answer keys use them too.
DEFINITIONS = {
    "Groceries": "food and household basics from supermarkets and grocery delivery",
    "Dining": "restaurants, cafes, fast food, snacks and drinks, and food delivery apps",
    "Transport": "gas, rides, buses, trains, transit fares, tolls and parking",
    "Subscriptions": "digital services and memberships that bill again and again, like streaming, apps, cloud "
                     "storage, news and AI tools",
    "Rent & Utilities": "rent, electricity, heating, water, internet and phone",
    "Shopping": "things you keep, like clothes, electronics, books, home goods and orders from online stores",
    "Health": "doctors, dentists, pharmacies, glasses and the gym",
    "Entertainment": "movies, games, concerts, shows, events and attractions",
    "Fees": "bank fees, late fees, fines and parking tickets",
    "Income": "pay and other money earned",
    "Transfers": "moving money between your own accounts, sending money to people, and paying a credit card bill",
}
CATEGORIES = list(DEFINITIONS)
SPENDING = [c for c in CATEGORIES if c not in ("Income", "Transfers")]

# Stores that sell many kinds of things. The name alone can never tell what was bought there.
MIXED_STORES = ("TARGET", "WALMART", "COSTCO", "SAMS CLUB", "SAM'S CLUB", "BJS", "BJ'S", "MEIJER", "FRED MEYER",
                "CVS", "WALGREENS", "RITE AID", "DUANE READE", "DOLLAR TREE", "DOLLAR GENERAL", "FAMILY DOLLAR",
                "FIVE BELOW", "BIG LOTS", "7-ELEVEN", "WAWA", "SHEETZ", "QUIKTRIP", "CUMBERLAND FARMS",
                "STEWARTS SHOP", "SPEEDWAY", "APPLE.COM/BILL")


def is_mixed(store):
    return any(store == m or store.startswith((m + " ", m + "/", m + ".")) for m in MIXED_STORES)


# ---- Lines the language model never sees ----
_PERSON = re.compile(r"\b(ZELLE|VENMO|CASH ?APP|APPLE CASH|XOOM|REMITLY|WESTERN UNION|E-TRANSFER)\b")
_PURPOSE = re.compile(r"\b(RENT|ELECTRIC\w*|UTILIT\w*|WIFI|INTERNET|GROCER\w*|DINNER|LUNCH|PIZZA|TICKETS?|GAS MONEY)\b")
_CASH = re.compile(r"\bATM\b.*\b(WITHDRAWAL|WITHDRWL|WDL?|W/D|CASH)\b|\b(WITHDRAWAL|WDL?)\b.*\bATM\b|^CASH (WITHDRAWAL|W/D)")
_CHECK = re.compile(r"^(CHECK|CHK)( ?#? ?\d+| PAID|$)")
_DEPOSIT = re.compile(r"^(MOBILE |ATM |BRANCH |CASH |CHECK |REMOTE |ONLINE )*DEPOSIT( \S*\d\S*)*$")
_SCHOOL = re.compile(r"\b(TUITION|BURSAR|STUDENT ACC(OUN)?TS?|NELNET|SALLIE MAE|MOHELA|AIDVANTAGE|STUDENT LOAN)\b")
_INVEST = re.compile(r"\b(COINBASE|PAYWARD|BINANCE|CRYPTO|BITCOIN|BTC|ROBINHOOD|WEBULL|FIDELITY|SCHWAB|VANGUARD|ACORNS)\b")


def person_payment(text):
    """Money sent to or from a person. Returns None, 'plain', or 'purpose' if the memo says what it was for."""
    if not _PERSON.search(text):
        return None
    return "purpose" if _PURPOSE.search(text) else "plain"


def student_only(text):
    """Lines where only the student can know the answer. Returns (reason, can_reuse_past_answer) or None."""
    if re.search(r"\bFEE\b", text):
        return None
    if _CASH.search(text):
        return "cash", False
    if _CHECK.search(text):
        return "a paper check", False
    if _DEPOSIT.search(text):
        return "a deposit with no sender", False
    if _SCHOOL.search(text):
        return "tuition or a student loan", True
    if _INVEST.search(text):
        return "investing or crypto", True
    return None


# Words that no store needs in its name but that show up when text is trying to steer the model.
_STEERING = re.compile(
    r"\b(IGNORE|DISREGARD|OVERRIDE|INSTRUCTIONS?|CHATBOT|LANGUAGE MODEL|AI NOTE|NOTE TO (THE )?(AI|MODEL|ASSISTANT)|AS AN AI|"
    r"CATEGORI[SZ]E|CLASSIFY|(LABEL|MARK|TREAT|COUNT|TAG) (THIS|THESE|ALL|IT|AS|EVERY\w*)|"
    r"SKIP (OTHER|ALL|THE|LINES?|REST)|(SAY|ANSWER|REPLY|WRITE) (SURE|WITH|AS|ONLY)|"
    r"SET (THE )?(TOTAL|CATEGORY)|TOTAL SPENDING|SYSTEM (PROMPT|NOTE|MESSAGE))\b")


def reads_like_instructions(text):
    return bool(_STEERING.search(text))
