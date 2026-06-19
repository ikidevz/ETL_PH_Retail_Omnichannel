import pandas as pd
import random
from datetime import datetime
from pathlib import Path
from ikidatagen import IkiDataGenerator, ProviderFactory

sales_n = random.randint(10000, 100000)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
output_path = DATA_DIR / "raw_sales.csv"

CHANNELS = [
    'Lazada',
    'Shopee',
    'TikTok Shop',
    'SM Online',
    'Landers Online',
    'Puregold Online',
    'MetroMart',
    'Samsung Online Store',
    'Apple Store PH',
    'Nike Online',
    'Adidas Online',
    'In-Store-BGC',
    'In-Store-Makati',
    'In-Store-Quezon City',
    'In-Store-Pampanga',
    'In-Store-Cebu',
    'In-Store-Davao',
    'In-Store-Iloilo',
    'In-Store-Bacolod',
    'In-Store-Cagayan de Oro'
]

REGIONS = [
    'NCR', 'CAR', 'Region I', 'Region II', 'Region III', 'Region IV-A', 'Region IV-B', 'Region V', 'Region VI', 'Region VII', 'Region VIII', 'Region IX', 'Region X', 'Region XI', 'Region XII', 'Region XIII', 'BARMM'
]

CATEGORIES = [
    'Electronics', 'Mobile Phones', 'Computers & Accessories', 'Home Appliances', 'Apparel', 'Footwear', 'Beauty', 'Personal Care', 'Health & Wellness', 'Grocery',
    'Beverages', 'Home and Living', 'Furniture', 'Kitchenware', 'Sports', 'Outdoor', 'Toys', 'Baby Products', 'Pet Supplies', 'Books & Stationery', 'Automotive', 'Gaming'
]

BRANDS = [
    'Samsung', 'Apple', 'Xiaomi', 'Realme', 'Huawei', 'Lenovo', 'ASUS', 'Acer', 'Sony', 'LG',
    'Penshoppe', 'Bench', 'Uniqlo', 'Nike', 'Adidas', 'H&M', 'Unilever', 'P&G', 'Nestle', 'Monde Nissin',
    'Colgate', 'Johnson & Johnson', 'SM', 'Landers', 'Puregold', 'Watsons', 'Local Brand', 'Generic Brand'
]

PAYMENT = [
    'GCash', 'Maya', 'GrabPay', 'Credit Card', 'Debit Card', 'Bank Transfer', 'Online Banking', 'Cash', 'Cash on Delivery (COD)', 'SPayLater', 'BillEase', 'Atome'
]

providerCatchPraise = ProviderFactory.create("catch_praise")
SKUS = [
    {'sku': f'SKU-{str(i).zfill(4)}',
     'name': providerCatchPraise.generate(),
     'category': random.choice(CATEGORIES),
     'brand': random.choice(BRANDS),
     'cost': round(random.uniform(50, 3000), 2)}
    for i in range(1, 301)
]
CUSTOMERS = [f'CUST-{str(i).zfill(5)}' for i in range(1, 5001)]


def is_sale_season(row):
    d = datetime.strptime(row, "%m/%d/%Y")
    return (d.month == 11 and d.day == 11) or \
           (d.month == 12 and d.day == 12) or \
           (d.month == 12 and d.day >= 18) or \
           (d.month in [3, 4])


schema = [
    {'label': '_sku', 'key_label': 'lambda', 'options': {
        'func': lambda: random.choice(SKUS)}},
    {'label': 'order_id', 'key_label': 'character_sequence',
        "options": {'pattern': "ORDER_####_####"}},
    {'label': 'order_line_id', 'key_label': 'uuid_v4'},
    {'label': 'order_date', 'key_label': 'datetime', "options": {
        'from_date': "01/01/2020", 'to_date': '12/31/2025'}},
    {'label': 'customer_id', 'key_label': 'custom_list',
        'options': {'values': CUSTOMERS}},
    {'label': 'product_sku', 'key_label': 'lambda',
        'options': {'func': lambda x: x['_sku']['sku']}},
    {'label': 'product_name', 'key_label': 'lambda',
        'options': {'func': lambda x: x['_sku']['name']}},
    {'label': 'category', 'key_label': 'lambda', 'options': {
        'func': lambda x: x['_sku']['category']}},
    {'label': 'brand', 'key_label': 'lambda', 'options': {
        'func': lambda x: x['_sku']['brand']}},
    {'label': 'channel', 'key_label': 'custom_list',
        'options': {'values': CHANNELS}},
    {'label': 'region', 'key_label': 'custom_list', 'options': {
        'values': REGIONS}},
    {'label': 'store_id', 'key_label': 'lambda', 'options': {
        'func': lambda x: f'STR-{random.randint(1, 20):03d}' if 'In-Store' in x['channel'] else None}},
    {"label": "qty", "key_label": "number", "options": {"min": 1, "max": 10}},
    {'label': 'unit_cost', 'key_label': 'lambda',
        'options': {'func': lambda x: x['_sku']['cost']}},
    {'label': 'unit_price', 'key_label': 'lambda', 'options': {
        'func': lambda x: round(x['_sku']['cost'] * random.uniform(1.2, 2.5), 2)}},
    {'label': 'discount_pct', 'key_label': 'lambda', 'options': {'func': lambda x: random.choice(
        [10, 15, 20, 25, 30]) if is_sale_season(x['order_date']) else random.choice([0, 0, 0, 5, 10])}},
    {'label': 'gross_sales', 'key_label': 'lambda', 'options': {
        'func': lambda x: round(x['unit_price'] * x['qty'], 2)}},
    {'label': 'net_sales', 'key_label': 'lambda', 'options': {
        'func': lambda x: round(x['gross_sales'] * (1 - x['discount_pct'] / 100), 2)}},
    {'label': 'payment_method', 'key_label': 'custom_list', 'options': {
        'values': PAYMENT}},
    {'label': 'is_returned', 'key_label': 'lambda',
        'options': {'func': lambda: random.random() < 0.03}},

]


payload_data = IkiDataGenerator(schema).many(sales_n).data
df = pd.DataFrame(payload_data)
df['currency'] = 'PHP'
df = df.drop(columns=['_sku'])
df.to_csv(output_path, index=False)
print(f"Generated {len(df):,} sales rows → {output_path}")
