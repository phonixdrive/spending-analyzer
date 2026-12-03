"""Makes the two made-up students. Run again and the files come out the same, because the random seed is fixed.

Student A goes to school in upstate New York. July to September is the data we made for A2. This script adds October and
November with the same habits. Two things are harder on purpose, because the first three months were too regular:
  - at stores that sell many kinds of things, what was bought is picked at random and the amounts overlap
    (in the first three months Target was always either about $20-$28 of food or about $62 of other things)
  - about 1 in 10 grocery store charges is something else, like a lunch or a pharmacy pickup

Student B lives in Washington, DC, and uses another bank with other columns. The store names are real: they come from the
DC purchase card data (see data/real_cards), and one-time stores are drawn at random from it. The dates, the amounts and who
bought what are made up.

Nobody's real bank data is in here. All of the numbers below were set before any test was run.
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
from spending_analyzer.cleanup import store_key

# What people buy at stores that sell many kinds of things: (chance, category, middle amount in dollars, spread, note)
MIXED = {
    "TARGET": [(.42, "Groceries", 27, .45, "food run"), (.40, "Shopping", 33, .60, "things for the apartment"),
               (.18, "Health", 13, .40, "cold medicine and vitamins")],
    "WALMART": [(.55, "Groceries", 40, .45, "food run"), (.33, "Shopping", 29, .60, "things for the apartment"),
                (.12, "Health", 12, .40, "medicine")],
    "COSTCO": [(.65, "Groceries", 76, .35, "bulk food"), (.35, "Shopping", 55, .50, "clothes and home things")],
    "PHARMACY": [(.52, "Health", 14, .50, "medicine"), (.28, "Shopping", 11, .45, "makeup and school things"),
                 (.20, "Dining", 5.5, .35, "snack and a drink")],
    "GAS SHOP": [(.45, "Transport", 31, .20, "gas"), (.40, "Dining", 6, .35, "coffee or a snack"), (.15, "Groceries", 9, .35, "milk and eggs")],
    "DOLLAR": [(.60, "Shopping", 8, .40, "cleaning things"), (.40, "Groceries", 6, .40, "snacks and cans")],
}
APPS = [("Entertainment", 0.99, "game"), ("Entertainment", 1.99, "game"), ("Entertainment", 4.99, "in-app purchase"),
        ("Entertainment", 3.99, "movie rental"), ("Entertainment", 5.99, "movie rental"), ("Subscriptions", 4.99, "app plan")]
COFFEE = [4.45, 4.95, 5.25, 5.45, 5.75, 6.15, 6.45, 6.95, 7.25, 7.65]


class Month:
    def __init__(self, year, month, seed):
        self.y, self.m, self.rng, self.rows = year, month, random.Random(seed), []
        self.last = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).day

    def day(self):
        return self.rng.randint(1, self.last)

    def between(self, lo, hi):
        return self.rng.randint(lo, hi)

    def amount(self, middle, spread, low=1.0):
        return round(max(low, middle * self.rng.lognormvariate(0, spread)), 2)

    def add(self, day, text, dollars, category, kind, note="", bill=0):
        """dollars: minus = money out"""
        self.rows.append(dict(date=date(self.y, self.m, min(day, self.last)), text=text, cents=round(dollars * 100), category=category,
                              kind=kind, note=note, bill=bill))

    def buy_mixed(self, what, text, day=None):
        r, total = self.rng.random(), 0
        for chance, category, middle, spread, note in MIXED[what]:
            total += chance
            if r <= total:
                break
        self.add(day or self.day(), text, -self.amount(middle, spread), category, "sells many things", note)

    def groceries(self, text, middle, spread=.35):
        r = self.rng.random()
        if r < .07:
            self.add(self.day(), text, -self.amount(9.5, .2), "Dining", "exception", "ready-made lunch")
        elif r < .10:
            self.add(self.day(), text, -self.amount(12, .4), "Health", "exception", "pharmacy pickup")
        else:
            self.add(self.day(), text, -self.amount(middle, spread), "Groceries", "regular")


# ---------------------------------------------------------------- Student A
# Stores that Student A goes to once, written before the tests: (text, category, dollars)
A_NEW = {
    10: [("TST* NORTH RIVER RAMEN TROY NY", "Dining", 17.35), ("SQ *BLUE HERON COFFEE ALBANY NY", "Dining", 6.40),
         ("AUNTIE ANNES NY114 ALBANY NY", "Dining", 8.19), ("DOORDASH*GOLDEN WOK SAN FRANCISCO CA", "Dining", 24.12),
         ("GRUBHUB*PARKSIDEPIZZA", "Dining", 19.75), ("SPIRIT HALLOWEEN 61093 LATHAM NY", "Shopping", 32.98),
         ("SALVATION ARMY 0517 TROY NY", "Shopping", 14.00), ("BARNES & NOBLE #2765 ALBANY NY", "Shopping", 21.99),
         ("EB *HARVEST FEST TROY 801-413-7200 CA", "Entertainment", 12.50), ("REGAL CROSSGATES 0334 ALBANY NY", "Entertainment", 14.75),
         ("GREYHOUND LINES INC 214-849-8966 TX", "Transport", 38.50), ("SUNOCO 0363770100 LATHAM NY", "Transport", 29.64),
         ("LENSCRAFTERS #0621 ALBANY NY", "Health", 45.00), ("HULU 877-8244858 CA", "Subscriptions", 9.99),
         ("CITY OF ALBANY PRKG VIOLATIONS ALBANY NY", "Fees", 35.00), ("NNT TWISTED TREE FARM VOORHEESVILL NY", "Entertainment", 18.00)],
    11: [("TST* LA CASITA TAQUERIA ALBANY NY", "Dining", 15.60), ("FIVE GUYS NY 1432 LATHAM NY", "Dining", 16.88),
         ("SQ *SUGAR MAPLE DONUTS TROY NY", "Dining", 7.25), ("DOORDASH*KATHMANDU KITCHEN SAN FRANCISCO CA", "Dining", 27.31),
         ("UBR* PENDING.UBER.COM TIP", "Transport", 3.00), ("OLD NAVY ON-LINE 800-6536289 OH", "Shopping", 41.97),
         ("SP NOTEBOOK THERAPY LONDON", "Shopping", 26.50), ("MICHAELS STORES 1256 LATHAM NY", "Shopping", 17.43),
         ("STEAMGAMES.COM 4259522985 WA", "Entertainment", 29.99), ("MVP ARENA BOX OFFICE ALBANY NY", "Entertainment", 36.00),
         ("AMTRAK .COM 3150614887", "Transport", 54.00), ("MTA*LIRR ETIX TICKET NEW YORK NY", "Transport", 13.50),
         ("ASIA FOOD MARKET II ALBANY NY", "Groceries", 33.18), ("ST PETERS HLTH PTNRS ALBANY NY", "Health", 30.00),
         ("INTL TRANSACTION FEE", "Fees", 0.80), ("HULU 877-8244858 CA", "Subscriptions", 9.99)],
}


def student_a(month, seed):
    m = Month(2026, month, seed)
    rng, yy = m.rng, "26"
    code = lambda n: "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(n))

    # bills, on the same days as before. Netflix went up by a dollar in November and the heat is on.
    for day, text, dollars, cat in [
            (1, f"ACH DEBIT RIVERVIEW PROP MGMT RENT {month:02d}{yy}", 725, "Rent & Utilities"), (1, "PATREON* MEMBERSHIP INTERNET CA", 5, "Subscriptions"),
            (5, "NETFLIX.COM LOS GATOS CA", 7.99 if month < 11 else 8.99, "Subscriptions"), (9, f"SPOTIFY USA {code(10)}", 5.99, "Subscriptions"),
            (11, "DOORDASH*DASHPASS SAN FRANCISCO CA", 4.99, "Subscriptions"),
            (13, "NATIONAL GRID NY WEB PMT", 58.40 if month == 10 else 84.15, "Rent & Utilities"),
            (16, "CHARTER SPECTRUM ONLINE PMT", 32.50, "Rent & Utilities"), (17, "PLANET FIT CLUB FEES TROY NY", 15, "Health"),
            (18, "APPLE.COM/BILL CUPERTINO CA", 2.99, "Subscriptions"), (20, "OPENAI *CHATGPT SUBSCR SAN FRANCISCO CA", 20, "Subscriptions"),
            (22, "MINT MOBILE MINTMOBILE.COM CA", 16.38, "Rent & Utilities"), (26, f"AMAZON PRIME*{code(9)} AMZN.COM/BILL WA", 7.49, "Subscriptions"),
            (31, "MONTHLY SERVICE FEE", 4.95, "Fees")]:
        m.add(day, text, -dollars, cat, "regular", bill=1)
    for day in ((9, 23) if month == 10 else (6, 20)):
        m.add(day, "DIRECT DEP HUDSON DINING SVC PAYROLL PPD ID: 9145667201", m.amount(338, .03), "Income", "regular")
    m.add(15, f"ONLINE TRANSFER TO SAV XXXXXX4821 REF #{code(8)}", -50, "Transfers", "regular")
    m.add(24, "CAPITAL ONE MOBILE PMT", -m.amount(185, .25), "Transfers", "regular")
    for _ in range(m.between(2, 4)):
        m.add(m.day(), f"VENMO PAYMENT {rng.randint(10**9, 10**10 - 1)} WEB ID: 3264681992", -m.amount(27, .3), "Transfers", "person")

    # everyday places
    visits = [("STARBUCKS STORE 08812 TROY NY", "Dining", 4, 7, None), ("DUNKIN #351245 Q35 TROY NY", "Dining", 2, 4, None),
              ("SQ *KOPI KOPI TROY NY", "Dining", 1, 3, None), ("CHIPOTLE 2817 TROY NY", "Dining", 1, 3, (12.9, .08)),
              ("BAGEL GROOVE INC TROY NY", "Dining", 0, 2, (8.6, .12)), ("SQ *THE BRICK OVEN TROY NY", "Dining", 0, 2, (17.5, .2)),
              ("TST* LITTLE MOMO TROY NY", "Dining", 0, 2, (21, .12)), ("MCDONALD'S F3324 LATHAM NY", "Dining", 0, 2, (8.6, .15)),
              ("PANERA BREAD #600712 LATHAM NY", "Dining", 0, 2, (12, .15)), ("UBER *EATS HELP.UBER.COM CA", "Dining", 0, 2, (24.5, .15)),
              ("UBER *TRIP HELP.UBER.COM CA", "Transport", 1, 3, (14.5, .3)), ("CDTA MOBILE TICKET ALBANY NY", "Transport", 1, 2, (1.5, 0)),
              ("CITY OF TROY PARKING TROY NY", "Transport", 0, 2, (3.2, .3)), ("SHELL OIL 57444279 TROY NY", "Transport", 1, 1, (36, .12)),
              ("AMC ONLINE #4012 LEAWOOD KS", "Entertainment", 0, 1, (15, .1))]
    for text, cat, lo, hi, money in visits:
        for _ in range(m.between(lo, hi)):
            m.add(m.day(), text, -(m.amount(*money) if money else rng.choice(COFFEE)), cat, "regular")
    for _ in range(m.between(0, 2)):
        d = m.day()
        hour = f"{rng.randint(8, 11)}PM"
        m.add(d, f"LYFT *RIDE {date(2026, month, min(d, m.last)).strftime('%a').upper()} {hour} LYFT.COM CA", -m.amount(14.5, .25), "Transport", "regular")
    for text, middle, n in [("PRICE CHOPPER #172 TROY NY", 62, 2), ("ALDI 76012 LATHAM NY", 44, 1), ("HANNAFORD #8212 TROY NY", 52, 1),
                            ("TRADER JOE S #551 ALBANY NY", 49, 1), ("SQ *RIVER ST MARKET TROY NY", 13, 2)]:
        for _ in range(n):
            m.groceries(text, middle)
    for _ in range(m.between(2, 4)):
        brand = rng.choice(["AMAZON.COM", "AMZN MKTP US"])
        m.add(m.day(), f"{brand}*{code(9)} AMZN.COM/BILL WA", -m.amount(27, .6), "Shopping", "regular")

    # stores that sell many kinds of things
    for what, text, lo, hi in [("TARGET", "TARGET T-1849 LATHAM NY", 2, 4), ("WALMART", "WM SUPERCENTER #2341 TROY NY", 1, 2),
                               ("COSTCO", "COSTCO WHSE #1088 COLONIE NY", 1, 1), ("PHARMACY", "CVS/PHARMACY #01234 TROY NY", 1, 3),
                               ("PHARMACY", "WALGREENS #12345 TROY NY", 0, 1), ("GAS SHOP", "STEWARTS SHOP 345 TROY NY", 3, 5),
                               ("DOLLAR", "DOLLAR TREE #4416 TROY NY", 0, 1)]:
        for _ in range(m.between(lo, hi)):
            m.buy_mixed(what, text)
    for _ in range(m.between(1, 2)):
        cat, dollars, note = rng.choice(APPS)
        m.add(m.day(), "APPLE.COM/BILL CUPERTINO CA", -dollars, cat, "sells many things", note)

    # new places this month, and lines where only the student knows
    for text, cat, dollars in A_NEW[month]:
        m.add(m.day() if not text.startswith("HULU") else 14, text, -dollars, cat, "new store", bill=int(text.startswith("HULU")))
    m.add(8, "UNIV BURSAR TUITION PLAN PMT WEB ID: 1146002024", -385, "Transfers", "only the student knows", "tuition plan, kept out of monthly spending")
    if month == 10:
        m.add(17, "ATM WITHDRAWAL 0418 RIVER ST TROY NY", -40, "Dining", "only the student knows", "cash for food trucks")
        m.add(27, f"AMAZON.COM*{code(9)} REFUND AMZN.COM/BILL WA", 23.49, "Shopping", "refund", "sent back a lamp")
    else:
        m.add(12, "CHECK 1021", -60, "Entertainment", "only the student knows", "ski club dues")
        m.add(21, "TARGET T-1849 LATHAM NY RETURN", 18.40, "Shopping", "refund", "returned a shirt")

    # the bank writes its own words around card purchases
    out = []
    for r in m.rows:
        text, mmdd = r["text"], r["date"].strftime("%m%d")
        is_card = r["cents"] < 0 and not text.startswith(("ACH", "VENMO", "ONLINE", "CAPITAL", "MONTHLY", "NATIONAL", "CHARTER", "UNIV", "ATM", "CHECK",
                                                          "INTL", "AMAZON PRIME"))
        style = rng.random() if is_card else 1
        if style < .18:
            text = f"POS PURCHASE {text}"
        elif style < .38:
            text = f"CHECKCARD {mmdd} {text} {rng.randint(10**10, 10**11 - 1)}"
        elif style < .56:
            text = f"PURCHASE AUTHORIZED ON {r['date']:%m/%d} {text} CARD 4821"
        out.append({**r, "text": text, "posted": r["date"], "status": "posted"})
    return sorted(out, key=lambda r: r["date"])


# ---------------------------------------------------------------- Student B
B_HOME = {  # places B goes to again and again: (real text, middle amount, spread, least visits, most visits)
    "Dining": [("CORNER BAKERY 0096", 11.5, .2, 2, 4), ("CHIPOTLE 1691", 13.2, .1, 1, 3), ("POTBELLY 152", 11.8, .12, 1, 2),
               ("STARBUCKS STORE 13234", 6.1, .18, 3, 6), ("BETHESDA BAGELS - NAVY", 9.4, .2, 1, 3), ("UBER EATS", 26, .2, 0, 2),
               ("JERSEY MIKES 35001", 12.6, .12, 0, 2)],
    "Transport": [("METRO FARE AUTOLOAD", 20, 0, 2, 3), ("UBER TRIP", 13.5, .3, 1, 3), ("METRO 084-NAVY YARD E", 6, .3, 0, 2)],
}
B_GROCERY = [("SAFEWAY STORE 00027375", 41, 2, 3), ("TRADER JOE'S #662 QPS", 36, 1, 2), ("HARRISTEETER #383", 33, 0, 2)]
B_MIXED = [("PHARMACY", "CVS/PHARMACY #07102", 2, 4), ("TARGET", "TARGET 00018903", 1, 3), ("WALMART", "WALMART.COM", 0, 2),
           ("DOLLAR", "FAMILY DOLLAR #5642", 0, 2), ("GAS SHOP", "7-ELEVEN 22939", 1, 3), ("PHARMACY", "WALGREENS #15360", 0, 1)]
B_BILLS = [(3, "WASH POST SUBSCRIPTION", 4.00, "Subscriptions"), (6, "AMAZONPRIME MEMBERSHIP", 7.49, "Subscriptions"),
           (12, "NYTIMES", 5.00, "Subscriptions"), (19, "PEPCO/SPEEDPAY", None, "Rent & Utilities"), (21, "TMOBILE POSTPAID WEB", 30.00, "Rent & Utilities")]
B_ONCE = [("Dining", 4, 6, 15, .4), ("Shopping", 2, 4, 28, .6), ("Entertainment", 1, 3, 19, .5), ("Health", 1, 2, 32, .4),
          ("Transport", 1, 2, 12, .5), ("Groceries", 0, 1, 24, .4), ("Subscriptions", 0, 1, 9, .4)]


def student_b(month, seed, pool, used):
    m = Month(2026, month, seed)
    rng = m.rng
    for day, text, dollars, cat in B_BILLS:
        m.add(day, text, -(dollars or m.amount(48, .2)), cat, "regular", bill=1)
    for day in (4, 18):
        m.add(day, "DC PUBLIC LIBRARY DES:PAYROLL ID:XXXXX4417 INDN:SAM STUDENT CO ID:XXXXX21001 PPD", m.amount(455, .04), "Income", "regular")
    m.add(1, "ZELLE PAYMENT TO JORDAN MILLER RENT CONF# Q7X2T9KD", -850, "Rent & Utilities", "only the student knows", "my half of the rent", bill=1)
    m.add(m.day(), "VENMO PAYMENT 5128873301 WEB ID: 3264681992", -m.amount(22, .3), "Transfers", "person")
    m.add(m.day(), "VENMO PAYMENT 5128873301 WEB ID: 3264681992", -m.amount(22, .3), "Transfers", "person")
    m.add(25, "ONLINE BANKING TRANSFER TO SAV 7730 CONFIRMATION# 1183920417", -75, "Transfers", "regular")
    for cat, places in B_HOME.items():
        for text, middle, spread, lo, hi in places:
            for _ in range(m.between(lo, hi)):
                t = f"UBER TRIP {''.join(rng.choice('ABCDEFGHJKMNPQRSTUVWXYZ23456789') for _ in range(5))}" if text == "UBER TRIP" else text
                m.add(m.day(), t, -(rng.choice(COFFEE) if "STARBUCKS" in text else m.amount(middle, spread)), cat, "regular")
    for text, middle, lo, hi in B_GROCERY:
        for _ in range(m.between(lo, hi)):
            m.groceries(text, middle)
    for _ in range(m.between(2, 4)):
        c = "".join(rng.choice("ABCDEFGHJKLMNPQRSTUVWXYZ0123456789") for _ in range(9))
        m.add(m.day(), f"AMAZON.COM*{c}", -m.amount(26, .6), "Shopping", "regular")
    for what, text, lo, hi in B_MIXED:
        for _ in range(m.between(lo, hi)):
            m.buy_mixed(what, text)
    for cat, lo, hi, middle, spread in B_ONCE:
        for _ in range(m.between(lo, hi)):
            text = rng.choice([t for t in pool[cat] if store_key(t) not in used])
            used.add(store_key(text))
            m.add(m.day(), text, -m.amount(middle, spread), cat, "new store")
    if month == 10:
        m.add(22, "CORNER BAKERY 0096 REFUND", 11.20, "Dining", "refund", "wrong order")
    if month == 11:
        m.add(10, "BKOFAMERICA ATM WITHDRWL 1145 K ST", -60, "Shopping", "only the student knows", "cash for a used bike lamp and books")
    out = []
    for r in m.rows:
        wait = 0 if r["text"].startswith(("ZELLE", "VENMO", "ONLINE", "DC PUBLIC", "BKOF")) else rng.choice([1, 1, 2, 2, 3])
        out.append({**r, "posted": r["date"] + timedelta(days=wait), "status": "posted"})
    return out


# ---------------------------------------------------------------- files
def money(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def write(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


TRUTH = ["month", "line", "category", "kind", "note", "bill"]


def main():
    # Student A: July to September come from A2, October and November are made here
    truth = []
    with open(ROOT / "data/student_a/a2_transactions.csv", newline="", encoding="utf-8") as f:
        old = list(csv.DictReader(f))
    for month in (7, 8, 9):
        rows = [r for r in old if r["date"].startswith(f"2026-{month:02d}")]
        write(ROOT / f"data/student_a/2026-{month:02d}.csv", ["Date", "Description", "Amount"], [[r["date"], r["description"], r["amount"]] for r in rows])
        truth += [[f"2026-{month:02d}", n, r["category"], "", r["note"], r["recurring_bill"]] for n, r in enumerate(rows, 1)]
    for month, seed in ((10, 41510), (11, 41511)):
        rows = student_a(month, seed)
        write(ROOT / f"data/student_a/2026-{month}.csv", ["Date", "Description", "Amount"], [[r["date"], r["text"], money(r["cents"])] for r in rows])
        truth += [[f"2026-{month}", n, r["category"], r["kind"], r["note"], r["bill"]] for n, r in enumerate(rows, 1)]
    write(ROOT / "data/student_a/truth.csv", TRUTH, truth)

    # Student B: real store names that are not in the real-card test
    with open(ROOT / "data/real_cards/other_stores.csv", newline="", encoding="utf-8") as f:
        stores = list(csv.DictReader(f))
    pool = {}
    for s in stores:
        pool.setdefault(s["category"], []).append(s["text"])
    used = {store_key(p[0]) for places in B_HOME.values() for p in places} | {store_key(t) for t, *_ in B_GROCERY} | {store_key(b[1]) for b in B_BILLS}
    everything = [r for month, seed in ((9, 41609), (10, 41610), (11, 41611)) for r in student_b(month, seed, pool, used)]
    truth = []
    for month in (9, 10, 11):
        rows = sorted((r for r in everything if r["posted"].month == month), key=lambda r: (r["posted"], r["date"]))
        # Card purchases from the last days are still pending when the file is downloaded on the last day of the month.
        last = (date(2026, month + 1, 1) - timedelta(days=1))
        pending = sorted((r for r in everything if r["date"].month == month and r["posted"] > last), key=lambda r: r["date"])
        lines = [(r, "posted") for r in rows] + [(r, "pending") for r in pending]
        write(ROOT / f"data/student_b/2026-{month:02d}.csv", ["Transaction Date", "Posted Date", "Description", "Debit", "Credit"],
              [[f"{r['date']:%m/%d/%Y}", f"{r['posted']:%m/%d/%Y}" if s == "posted" else "", r["text"], money(-r["cents"]) if r["cents"] < 0 else "",
                money(r["cents"]) if r["cents"] >= 0 else ""] for r, s in lines])
        truth += [[f"2026-{month:02d}", n, r["category"] if s == "posted" else "not counted", r["kind"], r["note"], r["bill"]]
                  for n, (r, s) in enumerate(lines, 1)]
    write(ROOT / "data/student_b/truth.csv", TRUTH, truth)


if __name__ == "__main__":
    main()
