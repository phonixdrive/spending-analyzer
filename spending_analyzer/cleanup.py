"""Cleans bank text.

store_key()    gives the same store the same name every time, so past answers can be found again.
hide_private() removes numbers and names before any text leaves the computer.
"""

import re

# ---------- store names ----------
# Words banks put in front of the store name.
_WRAPPERS = {"POS", "PURCHASE", "DEBIT", "CARD", "CHECKCARD", "VISA", "DDA", "PUR", "RECURRING", "AUTHORIZED", "ON",
             "DBT", "CRD", "DEB", "PREAUTHORIZED", "EXTERNAL", "WITHDRAWAL", "PIN", "SIGNATURE", "PENDING", "-"}
# Payment companies that print their own code before the seller's name.
_PROCESSOR = re.compile(r"^(SQ|SQU|TST|PAYPAL|PP|PY|SP|IN|INT|IZ|EB|BT|CKE|EPS|FSP|WPY|DD|IC|TM)\s*\*\s*")
_STATES = set("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH "
              "OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split())
# First words of two-word cities, so that NEW YORK NY is dropped as a whole.
_CITY_START = set("NEW SAN LOS LAS SANTA EL FORT FT SAINT ST MOUNT MT SALT SILVER COLLEGE FALLS PALO MENLO MOUNTAIN NORTH "
                  "SOUTH EAST WEST LAKE PORT CHEVY TAKOMA LONG".split())
# The same company written in different ways. The first match wins.
_SAME_STORE = [(re.compile(p), name) for p, name in [
    (r"^UBER (US )?EATS|^UBR .*EATS", "UBER EATS"), (r"^UBER (ONE|PASS)\b", "UBER ONE"), (r"^UBER\b", "UBER TRIP"),
    (r"^LYFT PINK", "LYFT PINK"), (r"^LYFT\b", "LYFT RIDE"),
    (r"^AMAZON ?PRIME|^PRIME STUDENT", "AMAZON PRIME"), (r"^(AMAZON|AMZN) (GROCE|FRESH)", "AMAZON FRESH"),
    (r"^(PRIME VIDEO|AMAZON (VIDEO|DIGITAL|MUSIC)|KINDLE|AUDIBLE)", "AMAZON DIGITAL"),
    (r"^(WWW\.)?(AMAZON|AMZN)", "AMAZON"),
    (r"^WAL-?MART\+", "WALMART PLUS"), (r"^(WAL-?MART|WAL MART|WM SUPERCENTER)", "WALMART"),
    (r"^TARGET\b", "TARGET"), (r"^COSTCO GAS", "COSTCO GAS"), (r"^(WWW )?COSTCO\b", "COSTCO"),
    (r"^SAM'?S ?CLUB", "SAMS CLUB"), (r"^BJ'?S? WHOLESALE", "BJS WHOLESALE"), (r"^(DOLRTREE|DOLLAR TREE)", "DOLLAR TREE"),
    (r"^HARRIS ?TEETER", "HARRIS TEETER"),
    (r"^CVS\b", "CVS"), (r"^WALGREENS?\b", "WALGREENS"), (r"^(APPLE\.COM/BILL|ITUNES)", "APPLE.COM/BILL"),
    (r"^(WHOLEFDS|WHOLE FOODS)", "WHOLE FOODS"), (r"^TRADER JOE", "TRADER JOES"), (r"^MCDONALD'?S?\b", "MCDONALDS"),
    (r"^(DUNKIN|DD/BR)", "DUNKIN"), (r"^STARBUCKS", "STARBUCKS"), (r"^(THE )?HOME ?DEPOT", "HOME DEPOT"),
    (r"^BEST ?BUY", "BEST BUY"),
]]


def tidy(text):
    """Upper case, one space between words, plain quotes."""
    return re.sub(r"\s+", " ", text.upper().replace("’", "'").replace("`", "'")).strip()


def store_key(text):
    """One name per store. 'CHECKCARD 0921 TARGET T-1849 LATHAM NY 64499' and 'TARGET.COM * 800-591-3869' -> 'TARGET'."""
    full = s = tidy(text)
    # Bank of America style transfers: COMPANY DES:PAYROLL ID:123 INDN:STUDENT NAME CO ID:456 PPD
    s = re.sub(r"\bINDN:.*?(?=\bCO ID:|$)", " ", s)
    s = re.sub(r"\b(PPD|WEB|CCD|CO)? ?ID: ?\S+|\bREF ?#\S+|\bCONF ?#? ?\S+| CARD \d{4}$", " ", s)
    s = re.sub(r"\bDES:", "", s)
    s = " ".join(w for w in (w.rstrip(".,;:") for w in s.split()) if w.strip("-"))
    s = re.sub(r"^ACH (DEBIT|CREDIT|PMT|PAYMENT)\b|^DIRECT (DEP|DEPOSIT)\b|^DIR DEP\b|^PAYROLL\b", "", s)
    words = s.split()
    while len(words) > 1 and (words[0] in _WRAPPERS or re.fullmatch(r"\d{4}|\d\d/\d\d", words[0])):
        words.pop(0)
    s, seller = " ".join(words), False
    while _PROCESSOR.match(s):
        s, seller = _PROCESSOR.sub("", s), True
    words = s.replace("*", " ").split()
    if len(words) >= 3 and re.fullmatch(r"\d{7,}", words[-1]) and words[-2] in _STATES:    # ... TROY NY 64499509579
        words.pop()
    if len(words) >= 3 and words[-1] in _STATES:                                          # ... TROY NY, 877-8244858 CA
        words = words[:-2]
        if len(words) >= 2 and words[-1] in _CITY_START:
            words.pop()
    out = []
    for i, w in enumerate(words):
        w = re.sub(r"\.COM$", "", w)
        if not w or re.fullmatch(r"[X#]{2,}\d*", w):
            continue
        if re.search(r"\d", w):
            glued = re.match(r"([A-Z&'./-]*[A-Z]{4,})\d{3,}$", w)
            if i == 0 and re.match(r"\d{1,3}($|[-A-Z])", w):                             # 7-ELEVEN, 99 RANCH
                pass
            elif glued:                                                                   # BESTBUYCOM806676425347
                w = glued.group(1)
            elif not (seller and i == 0 and len(re.findall(r"[A-Z]", w)) >= 3):           # keep the seller KJ8STUDIO
                continue
        out.append(w)
    key = " ".join(out)
    for pattern, name in _SAME_STORE:
        if pattern.search(key):
            return name
    return key or full


# ---------- private details ----------
_WORDS = r"[A-Za-z][A-Za-z'.-]*"
PRIVATE = [(kind, re.compile(p, re.I)) for kind, p in [
    # names that the bank puts after a label
    ("name on a transfer", r"\bINDN:.*?(?=\bCO ID:|$)"),
    ("name after a label", rf"(?<!CO )\b(?:NAME|GUEST|PAYEE|LOGIN|USER) ?: ?{_WORDS}(?: {_WORDS}){{0,3}}|\bLOGIN: ?\S+"),
    ("name after a label", rf"\b(?:(?:CUST|CUSTOMER|PATIENT|INSD|INSURED|PAYEE)\b|BNF/|ORIG:) ?(?!ACC|FIN|SERV|CARE)(?:{_WORDS})(?: {_WORDS}){{0,2}}"),
    ("name, last name first", r"\b[A-Z][A-Z'-]+,(?!(?:INC|LLC|LTD|CO|PC|PA|LLP|CORP|THE|AND)\b)[A-Z]{2,}(?: [A-Z]\b)?"),
    ("email address", r"[\w.+-]+(?:@| ?\(at\) ?)[\w-]+\.[\w.]+"),
    ("user name", r"(?:(?<=\s)|(?<=\*)|^)[@$][A-Za-z][\w-]{2,}"),
    ("street address", r"^(?!.*\bATM\b)(.*?(?<![*#\w]))\d{1,5} (?:[A-Z][\w']+ ){1,3}(?:ST|STREET|AVE|AVENUE|LN|LANE|RD|ROAD|DR|DRIVE|BLVD|CT|PL)\b,?(?: (?:APT|UNIT) \w+)?"),
    # numbers
    ("full card number", r"\b\d(?:[ -]?\d){12,18}\b"),
    ("phone number", r"(?<![\d-])(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b"),
    ("card ending", r"\b(?:(?<!CHECK)CARD|VISA|MASTERCARD|ENDING(?: IN)?|ACCT|ACCOUNT) ?#? ?\d{4}\b"),
    ("account ending", r"(?:\b|(?<=\s))[X*]{2,}\d{2,6}\b|\bX\d{3,5}\b|\.{2,}\d{3,5}\b|\b\d(?: \d){3,}\b"),
    ("payment or payroll ID", r"\b(?:PPD|WEB|CCD|CO)? ?ID: ?\S+"),
    ("reference code", r"\b(?:REF|CONF|TRACE|TRN) ?[#:] ?\S+"),
    ("reference code", r"\b(?:REF|CONF|CONFIRMATION|TRACE|TRN|TXN|SEQ|SID|MRN|MBR|MEMBER|EMPL|POLICY|INV|RCPT|DATA|PMT)\b ?[#:]{0,2} ?(?=\S*[A-Z])(?=\S*\d)\S{6,}"),
    ("long number", r"#?\d{5,}"),
    ("number in groups", r"(?<![\w/#])(?=(?:[ -]?[\dX*]){7})(?=[ X*-]*\d)[\dX*]+(?:[ -][\dX*]+)+(?![\w/])"),
    ("long code", r"\b(?=(?:[A-Z]*\d){3})(?=(?:\d*[A-Z]){3})(?!\w*[A-Z]{6})[A-Z\d]{11,}\b"),
]]


def hide_private(text, hide_words=()):
    """The text that is allowed to leave the computer. hide_words is the student's own list (names of people)."""
    s = re.sub(r"\s+", " ", text)
    for word in hide_words:
        s = re.sub(rf"\b{re.escape(word)}\b", "[name]", s, flags=re.I)
    for kind, pattern in PRIVATE:
        s = pattern.sub(r"\1 " if kind == "street address" else " ", s)
    return re.sub(r"\s+", " ", s).strip()


def find_private(text, hide_words=()):
    """Lists the private details in a text as (kind, what was found). Each piece of text is counted once."""
    s, found, taken = re.sub(r"\s+", " ", text), [], []
    patterns = PRIVATE + [("name", re.compile(rf"\b{re.escape(w)}\b", re.I)) for w in hide_words]
    for kind, pattern in patterns:
        for m in pattern.finditer(s):
            if m.group().strip() and not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                found.append((kind, m.group().strip()))
    return found
