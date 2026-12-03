"""The two simple methods from earlier in the semester, for comparison: keyword rules and a trained classifier."""

import re

from spending_analyzer.cleanup import store_key, tidy

# The 112 keyword rules from A2, unchanged. The first list with a match wins.
RULES = [
    ("Income", ["PAYROLL", "DIRECT DEP", "DIR DEP"]),
    ("Transfers", ["VENMO", "ZELLE", "TRANSFER", "MOBILE PMT", "PAYMENT THANK YOU", "CASHOUT"]),
    ("Fees", ["SERVICE FEE", "OVERDRAFT", "ATM FEE", "LATE FEE", "LATE PAYMENT", "VIOLATION", "FEE"]),
    ("Rent & Utilities", ["RENT", "NATIONAL GRID", "SPECTRUM", "VERIZON", "T-MOBILE", "MINT MOBILE", "ELECTRIC", "UTILIT", "COMCAST", "XFINITY"]),
    ("Subscriptions", ["NETFLIX", "SPOTIFY", "HULU", "DISNEY", "APPLE.COM/BILL", "CHATGPT", "OPENAI", "AMAZON PRIME", "PATREON", "YOUTUBE"]),
    ("Dining", ["STARBUCKS", "DUNKIN", "CHIPOTLE", "MCDONALD", "DOORDASH", "GRUBHUB", "UBER * EATS", "UBER EATS", "PANERA", "CAFE", "COFFEE",
                "PIZZA", "BAGEL", "BBQ", "BAR-B-Q", "GRILL", "RESTAURANT"]),
    ("Groceries", ["PRICE CHOPPER", "HANNAFORD", "ALDI", "TRADER JOE", "WHOLE FOODS", "WHOLEFDS", "WEGMANS", "INSTACART", "COSTCO", "GROCERY",
                   "MARKET", "SUPERMARKET", "FOOD"]),
    ("Transport", ["UBER", "LYFT", "CDTA", "SHELL", "MOBIL", "SUNOCO", "EXXON", "STEWARTS", "GAS", "FUEL", "PARKING", "AMTRAK", "MTA", "TRANSIT"]),
    ("Shopping", ["AMAZON", "AMZN", "TARGET", "WALMART", "WAL-MART", "WM SUPERCENTER", "BEST BUY", "ETSY", "EBAY", "NIKE", "UNIQLO", "BOOKSTORE", "SHEIN"]),
    ("Health", ["CVS", "WALGREENS", "PHARMACY", "FITNESS", "URGENT CARE", "MEDICAL", "DENTAL", "COPAY"]),
    ("Entertainment", ["AMC", "REGAL", "STEAM", "TICKETMASTER", "PLAYSTATION", "XBOX", "NINTENDO", "BOWL", "CINEMA", "THEATRE", "THEATER"]),
]


def rule_label(text):
    """The first rule that matches, or '' (ask the student)."""
    s = re.sub(r"\s+", " ", tidy(text).replace("*", " * "))
    return next((cat for cat, words in RULES if any(w in s for w in words)), "")


def features(text):
    """What the classifier reads: the cleaned store name."""
    return store_key(text)


def make_classifier(C=10, balanced=False):
    """The A2 classifier: pieces of 3 to 5 letters (TF-IDF) and logistic regression."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    return make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
                         LogisticRegression(max_iter=5000, C=C, class_weight="balanced" if balanced else None))
