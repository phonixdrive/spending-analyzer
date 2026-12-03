"""Downloads real card charges for the new-store test and saves them in experiments/downloads/ (not in the repo).

Source: Purchase Card Transactions, District of Columbia Office of Contracting and Procurement, Open Data DC,
license CC BY 4.0. https://catalog.data.gov/dataset/purchase-card-transactions
Every row is one charge on a city purchase card: the store name exactly as the card network printed it (cut off after
about 22 letters), the amount, and the store type that the card network gave the store. There are no names of card holders.

Run this only if you want to build the test set again:  python experiments/real_cards_download.py
"""

import csv
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

URL = "https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/Public_Service_WebMercator/MapServer/50/query"
OUT = Path(__file__).parent / "downloads" / "dc_rows.csv"

# Our category -> card network store types. A store type is only used if it clearly belongs to one of our categories.
STORE_TYPES = {
    "Groceries": ["GROCERY STORES SUPERMARKETS", "GROCERY STORES, SUPERMARKETS"],
    "Dining": ["EATING PLACES RESTAURANTS", "EATING PLACES, RESTAURANTS", "FAST FOOD RESTAURANTS",
               "BAR LOUNGE DISCO NIGHTCLUB TAVERN-ALCOHOLIC DRINKS", "COCKTAIL LOUNGES, BARS-ALCOHOLIC BEVERAGES"],
    "Transport": ["TRANSPRTN-SUBRBN + LOCAL COMTR PSNGR INCL FERRIES", "PASSENGER RAILWAYS", "LIMOUSINES AND TAXICABS",
                  "TAXICABS/LIMOUSINES", "BUS LINES", "AUTOMOBILE PARKING LOTS", "AUTOMOBILE PARKING LOTS AND GARAGES",
                  "BRIDGE AND ROAD FEES TOLLS", "TOLLS, ROAD AND BRIDGE FEES", "FUEL DISPENSER AUTOMATED"],
    "Subscriptions": ["DIRECT MARKETING-CONTINUITY-SUBSCRIPTION MERCHANTS",
                      "DIRECT MARKETING-CONTINUITY/SUBSCRIPTION MERCHANTS"],
    "Rent & Utilities": ["UTLTS-ELCTRC GAS HEATING OIL SANITARY WATER", "TELECOM INCL PREPAID-RECURRING PHONE SVCS",
                         "TELECOMMUNICATION SERVICES"],
    "Shopping": ["BOOK STORES", "HOME SUPPLY WAREHOUSE STORES", "HARDWARE STORES", "ELECTRONIC SALES",
                 "MENS AND WOMENS CLOTHING STORES", "MEN'S & WOMEN'S CLOTHING STORES", "FAMILY CLOTHING STORES",
                 "SPORTING GOODS STORES", "ACCESSORY AND APPAREL STORES-MISCELLANEOUS",
                 "CLOTHING,APPAREL AND ACCESSORY SHOPS-MISCELLANEOUS", "SHOE STORES", "PET SHOPS - PET FOODS AND SUPPLIES",
                 "PET SHOPS - PET FOODS & SUPPLY STORES", "GIFT CARD NOVELTY AND SOUVENIR SHOPS",
                 "GIFT, CARD, NOVELTY, & SOUVENIR SHOPS", "GAME TOY AND HOBBY SHOPS", "HOBBY, TOY & GAME SHOPS",
                 "WOMENS READY TO WEAR STORES", "WOMEN'S READY-TO-WEAR STORES", "SPORTS APPAREL RIDING APPAREL STORES",
                 "COSMETIC STORES", "FURNITURE, HOME FURNISHINGS AND EQUIPMENT STORES",
                 "EQUIP FURNITURE HOME FURNSHNGS STRS (EXCPT APPL)"],
    "Health": ["DOCTORS (NOT ELSEWHERE CLASSIFIED)", "DENTISTS ORTHODONTISTS", "DENTISTS, ORTHODONTISTS", "HOSPITALS",
               "HEALTH PRACTITIONERS MEDICAL SRVCS-NOT ELSEWHERE", "MEDICAL SERVICES, NOT ELSEWHERE CLASSIFIED",
               "OPTICIANS OPTICAL GOODS + EYEGLASSES", "OPTICIANS, OPTICAL GOODS, AND EYEGLASSES", "CHIROPRACTORS"],
    "Entertainment": ["THEATRICAL PRODUCERS(EXCL MOTION PIX) TICKET AGNCY", "THEATRICAL PRODUCERS (EXCEPT MOTION PICTURES)",
                      "MOTION PICTURE THEATERS", "BOWLING ALLEYS", "AMUSEMENT PARKS CARNIVALS CIRCUS FORTUNE TELLERS",
                      "AMUSEMENT PARKS, CIRCUSES & CARNIVALS", "TOURIST ATTRACTIONS AND EXHIBITS",
                      "VIDEO GAME ARCADES-ESTABLISHMENTS"],
    "Many kinds of things": ["WHOLESALE CLUBS", "DISCOUNT STORES", "DRUG STORES PHARMACIES", "DRUG STORES, PHARMACIES",
                             "VARIETY STORES", "DEPARTMENT STORES", "MISC FOOD STORE-CONVENIENCE MRKT SPLTY VENDNG MACS",
                             "CONVENIENCE, DELI, SPECIALTY FOOD STORES",
                             "SERVICE STATIONS WITH OR WITHOUT ANCILLARY SERVICE"],
}


def ask(**params):
    body = urllib.parse.urlencode({"f": "json", **params}).encode()
    for wait in (0, 5, 15, 30):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(URL, data=body), timeout=120) as r:
                answer = json.load(r)
            if "error" not in answer:
                return answer
        except OSError:
            pass
    raise SystemExit("The Open Data DC server did not answer. Try again later.")


def main():
    squeeze = lambda s: re.sub(r"\s+", " ", s).strip().upper()
    found = ask(where="1=1", outFields="MCC_DESCRIPTION", returnDistinctValues="true", returnGeometry="false")
    spelling = {}
    for f in found["features"]:
        name = f["attributes"]["MCC_DESCRIPTION"]
        if name:
            spelling.setdefault(squeeze(name), []).append(name)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as out:
        w = csv.writer(out)
        w.writerow(["objectid", "date_ms", "amount", "vendor", "state", "store_type", "group"])
        for group, types in STORE_TYPES.items():
            names = ",".join("'" + raw.replace("'", "''") + "'" for t in types for raw in spelling.get(t, []))
            offset = 0
            while True:
                page = ask(where=f"TRANSACTION_DATE >= timestamp '2015-01-01 00:00:00' AND MCC_DESCRIPTION IN ({names})",
                           outFields="OBJECTID,TRANSACTION_DATE,TRANSACTION_AMOUNT,VENDOR_NAME,VENDOR_STATE_PROVINCE,MCC_DESCRIPTION",
                           orderByFields="OBJECTID", resultOffset=offset, resultRecordCount=1000)["features"]
                for f in page:
                    a = f["attributes"]
                    w.writerow([a["OBJECTID"], a["TRANSACTION_DATE"], a["TRANSACTION_AMOUNT"], a["VENDOR_NAME"],
                                a["VENDOR_STATE_PROVINCE"], a["MCC_DESCRIPTION"], group])
                if len(page) < 1000:
                    break
                offset += 1000
            print(group, "done")


if __name__ == "__main__":
    main()
