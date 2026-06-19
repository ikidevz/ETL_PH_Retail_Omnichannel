import pandas as pd
import random
from datetime import date, timedelta
from pathlib import Path
from ikidatagen import IkiDataGenerator, ProviderFactory

N = 8000

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
output_path = DATA_DIR / "raw_supply_chain.csv"

SUPPLIERS = [
    {
        'id':      f'SUP-{str(i).zfill(3)}',
        'name':    ProviderFactory.create("company_name").generate(),
        'country': random.choice(['PH', 'CN', 'KR', 'JP', 'US'])
    }
    for i in range(1, 11)
]

SKUS = [f'SKU-{str(i).zfill(4)}' for i in range(1, 301)]
WAREHOUSES = ['WH-MANILA', 'WH-CEBU', 'WH-DAVAO']
STATUSES = ['DRAFT', 'SUBMITTED', 'CONFIRMED', 'SHIPPED',
            'PARTIALLY_RECEIVED', 'RECEIVED', 'CLOSED']

START_DATE = date.today() - timedelta(days=540)

schema = [
    {'label': '_suppliers',  'key_label': 'custom_list',
        'options': {'values': SUPPLIERS}},
    {
        'label': 'po_number',
        'key_label': 'character_sequence',
        'options': {'pattern': 'PO-^^^^^^^^'}
    },
    {
        'label': 'po_date',
        'key_label': 'lambda',
        'options': {
            'func': lambda _: (START_DATE + timedelta(days=random.randint(0, 500))).isoformat()
        }
    },
    {
        'label': 'supplier_id',
        'key_label': 'lambda',
        'options': {'func': lambda row: row['_suppliers']['id']}
    },
    {
        'label': 'supplier_name',
        'key_label': 'lambda',
        'options': {'func': lambda row: row['_suppliers']['name']}
    },
    {
        'label': 'supplier_country',
        'key_label': 'lambda',
        'options': {'func': lambda row: row['_suppliers']['country']}
    },
    {
        'label': 'product_sku',
        'key_label': 'custom_list',
        'options': {'values': SKUS}
    },
    {
        'label': 'destination_wh',
        'key_label': 'custom_list',
        'options': {'values': WAREHOUSES}
    },
    {
        'label': 'qty_ordered',
        'key_label': 'number',
        'options': {'min': 50, 'max': 2000}
    },
    {
        'label': 'unit_cost',
        'key_label': 'lambda',
        'options': {'func': lambda _: round(random.uniform(50, 3000), 2)}
    },
    {
        'label': 'total_po_value_php',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: round((row['qty_ordered'] or 0) * random.uniform(50, 3000), 2)
        }
    },
    {
        'label': 'lead_time_days',
        'key_label': 'number',
        'options': {'min': 7, 'max': 45}
    },
    {
        'label': 'expected_delivery',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (
                date.fromisoformat(row['po_date']) +
                timedelta(days=row['lead_time_days'] or 7)
            ).isoformat()
        }
    },
    {
        'label': 'delay_days',
        'key_label': 'lambda',
        'options': {
            'func': lambda _: random.choices([0, random.randint(1, 14)], weights=[65, 35])[0]
        }
    },
    {
        'label': 'actual_delivery',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (
                date.fromisoformat(row['expected_delivery']) +
                timedelta(days=row['delay_days'] or 0)
            ).isoformat() if random.random() < 0.8 else None
        }
    },
    {
        'label': 'qty_received',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (
                random.randint(
                    int((row['qty_ordered'] or 0) * 0.8), row['qty_ordered'] or 0)
                if row['actual_delivery'] else 0
            )
        }
    },
    {
        'label': 'qty_variance',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (row['qty_ordered'] or 0) - (row['qty_received'] or 0)
        }
    },
    {
        'label': 'status',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (
                'RECEIVED' if row['actual_delivery'] and row['qty_variance'] == 0
                else 'PARTIALLY_RECEIVED' if row['actual_delivery']
                else 'SHIPPED'
            )
        }
    },
    {
        'label': 'is_delayed',
        'key_label': 'lambda',
        'options': {
            'func': lambda row: (row['delay_days'] or 0) > 0
        }
    },
]

payload = IkiDataGenerator(schema).many(N).data
df = pd.DataFrame(payload)
df = df.drop(columns=['_suppliers'])
df.to_csv(output_path, index=False)
print(f"Generated {len(df):,} supply chain rows → {output_path}")
