"""Picks the real-card test set. Run experiments/real_cards_download.py first.

Rules, written down before any model saw the data:
- one charge per store, between $1 and $500, because students rarely spend more than that at once
- a store is left out if it shows up under two of our categories, or if the text is not a store (PAYPAL, DISPUTE CREDIT)
- 40 stores for each of the 8 categories plus 40 stores that sell many kinds of things, picked at random with a fixed seed
- every store that is not in the test goes to other_stores.csv, which is what the trained classifier learns from
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
from spending_analyzer.cleanup import store_key, tidy

SEED, PER_GROUP = 4150, 40
ROOT = Path(__file__).parent.parent
NOT_A_STORE = r"^(?:PAYPAL|SQ|SQUARE|VENMO|ETSY)?$|DISPUTE|REBILL|^CREDIT|^REFUND|^ADJ"

rows = pd.read_csv(ROOT / "experiments/downloads/dc_rows.csv").dropna(subset=["vendor"]).sort_values("objectid")
rows["text"] = rows.vendor.map(tidy)
rows["store"] = rows.vendor.map(store_key)
rows = rows[~rows.store.str.contains(NOT_A_STORE) & (rows.store.str.len() >= 3)]
rows = rows[rows.store.map(rows.groupby("store").group.nunique() == 1)]
one_each = lambda r: r.sample(frac=1, random_state=SEED).drop_duplicates("store").sort_values("objectid")

test = one_each(rows[rows.amount.between(1, 500)]).groupby("group").sample(PER_GROUP, random_state=SEED)
test = test.sample(frac=1, random_state=SEED)
other = one_each(rows[~rows.store.isin(test.store) & (rows.group != "Many kinds of things")])

test = test.assign(id=[f"R{n:03d}" for n in range(1, len(test) + 1)], amount=-test.amount)
test[["id", "text", "amount", "group", "store_type"]].rename(columns={"group": "category"}).to_csv(
    ROOT / "data/real_cards/test.csv", index=False, float_format="%.2f")
other[["text", "group"]].rename(columns={"group": "category"}).sort_values(["category", "text"]).to_csv(
    ROOT / "data/real_cards/other_stores.csv", index=False)
print(len(rows), "charges at", rows.store.nunique(), "stores")
print("test:", test.group.value_counts().to_dict())
print("other stores:", len(other), other.group.value_counts().to_dict())
