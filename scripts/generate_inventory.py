import random
import pandas as pd
from datetime import date, timedelta
from pathlib import Path
from ikidatagen import IkiDataGenerator

random.seed(42)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
output_path = DATA_DIR / "raw_inventory.csv"

STORES = [f'STR-{str(i).zfill(3)}' for i in range(1, 21)]
WAREHOUSES = ['WH-MANILA', 'WH-CEBU', 'WH-DAVAO']
LOCATIONS = STORES + WAREHOUSES

SKUS = [f'SKU-{str(i).zfill(4)}' for i in range(1, 301)]

DAYS = 90
SKUS_PER_LOC = 50
TOTAL_ROWS = DAYS * len(LOCATIONS) * SKUS_PER_LOC


today = date.today()
_dates, _locations, _skus = [], [], []

for d in range(DAYS):
    snapshot_date = today - timedelta(days=DAYS - d)
    for loc in LOCATIONS:
        for sku in random.sample(SKUS, k=SKUS_PER_LOC):
            _dates.append(snapshot_date.isoformat())
            _locations.append(loc)
            _skus.append(sku)

_dates_iter = iter(_dates)
_locations_iter = iter(_locations)
_skus_iter = iter(_skus)

schema = [
    {
        "label": "snapshot_date",
        "key_label": "lambda",
        "options": {"func": lambda _: next(_dates_iter)}
    },
    {
        "label": "location_id",
        "key_label": "lambda",
        "options": {"func": lambda _: next(_locations_iter)}
    },
    {
        "label": "location_type",
        "key_label": "lambda",
        "options": {
            "func": lambda row: "STORE" if str(row["location_id"]).startswith("STR") else "WAREHOUSE"
        }
    },
    {
        "label": "product_sku",
        "key_label": "lambda",
        "options": {"func": lambda _: next(_skus_iter)}
    },
    {
        "label": "on_hand_qty",
        "key_label": "number",
        "options": {"min": 0, "max": 500}
    },
    {
        "label": "reserved_qty",
        "key_label": "lambda",
        "options": {
            "func": lambda row: random.randint(0, min(row["on_hand_qty"] or 0, 20))
        }
    },
    {
        "label": "reorder_point",
        "key_label": "number",
        "options": {"min": 10, "max": 50}
    },
    {
        "label": "in_transit_qty",
        "key_label": "lambda",
        "options": {
            "func": lambda row: random.randint(0, 100) if (row["on_hand_qty"] or 0) < (row["reorder_point"] or 0) else 0
        }
    },
    {
        "label": "is_stockout",
        "key_label": "lambda",
        "options": {
            "func": lambda row: (row["on_hand_qty"] or 0) == 0
        }
    },
    {
        "label": "is_overstock",
        "key_label": "lambda",
        "options": {
            "func": lambda row: (row["on_hand_qty"] or 0) > 400
        }
    },
    {
        "label": "days_of_supply",
        "key_label": "lambda",
        "options": {
            "func": lambda row: round((row["on_hand_qty"] or 0) / max(random.randint(1, 20), 1), 1)
        }
    },
    {
        "label": "last_received_date",
        "key_label": "lambda",
        "options": {
            "func": lambda row: (
                date.fromisoformat(row["snapshot_date"]) -
                timedelta(days=random.randint(1, 30))
            ).isoformat()
        }
    },
]

payload = IkiDataGenerator(schema).many(TOTAL_ROWS).data
df = pd.DataFrame(payload)
df.to_csv(output_path, index=False)
print(f"Generated {TOTAL_ROWS:,} inventory rows → {output_path}")
