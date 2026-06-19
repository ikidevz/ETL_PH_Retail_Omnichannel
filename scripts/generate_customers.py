import pandas as pd
import random
from pathlib import Path
from ikidatagen import IkiDataGenerator

cust_n = random.randint(1000, 5000)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
output_path = DATA_DIR / "raw_customers.csv"

SEGMENTS = ['VIP', 'Loyal', 'Regular', 'Occasional', 'At-Risk', 'New']
ACQ_CHANNELS = [
    'Lazada', 'Shopee', 'TikTok Shop',
    'Walk-In', 'Trade Fair', 'Pop-Up Store',
    'Referral', 'Word of Mouth', 'Partner Referral',
    'Facebook Ads', 'Instagram Ads', 'Google Ads', 'YouTube Ads', 'TikTok Ads',
    'Facebook Organic', 'Instagram Organic', 'TikTok Organic', 'SEO', 'Email Marketing',
    'Messenger', 'WhatsApp', 'Viber',
    'Affiliate', 'Influencer', 'Corporate Account'
]

REGIONS = [
    'NCR', 'CAR', 'Region I', 'Region II', 'Region III', 'Region IV-A',
    'Region IV-B', 'Region V', 'Region VI', 'Region VII', 'Region VIII',
    'Region IX', 'Region X', 'Region XI', 'Region XII', 'Region XIII', 'BARMM'
]

CITIES = {
    'NCR': [
        'Makati',
        'Taguig',
        'Quezon City',
        'Manila',
        'Pasig',
        'Mandaluyong',
        'Parañaque',
        'Pasay',
        'Las Piñas',
        'Muntinlupa'
    ],

    'CAR': [
        'Baguio',
        'La Trinidad'
    ],

    'Region I': [
        'Dagupan',
        'San Carlos',
        'Urdaneta',
        'Alaminos'
    ],

    'Region II': [
        'Tuguegarao',
        'Santiago',
        'Ilagan'
    ],

    'Region III': [
        'San Fernando',
        'Angeles',
        'Malolos',
        'Meycauayan',
        'Cabanatuan',
        'Olongapo',
        'Tarlac City'
    ],

    'Region IV-A': [
        'Antipolo',
        'Calamba',
        'Batangas City',
        'Lipa',
        'Lucena',
        'Santa Rosa',
        'Dasmariñas'
    ],

    'Region IV-B': [
        'Puerto Princesa',
        'Calapan'
    ],

    'Region V': [
        'Legazpi',
        'Naga',
        'Sorsogon'
    ],

    'Region VI': [
        'Iloilo City',
        'Bacolod',
        'Roxas',
        'Kabankalan'
    ],

    'Region VII': [
        'Cebu City',
        'Mandaue',
        'Lapu-Lapu',
        'Toledo',
        'Tagbilaran',
        'Dumaguete'
    ],

    'Region VIII': [
        'Tacloban',
        'Ormoc'
    ],

    'Region IX': [
        'Zamboanga City',
        'Dipolog',
        'Pagadian'
    ],

    'Region X': [
        'Cagayan de Oro',
        'Iligan',
        'Valencia'
    ],

    'Region XI': [
        'Davao City',
        'Tagum',
        'Digos',
        'Panabo',
        'Mati'
    ],

    'Region XII': [
        'General Santos',
        'Koronadal',
        'Kidapawan'
    ],

    'Region XIII': [
        'Butuan',
        'Surigao',
        'Bislig'
    ],

    'BARMM': [
        'Cotabato City',
        'Marawi',
        'Lamitan'
    ]
}
CUSTOMERS = [f'CUST-{str(i).zfill(5)}' for i in range(1, cust_n + 1)]
schema = [
    'row_number',
    {'label': 'customer_id', 'key_label': 'lambda',
        'options': {'func': lambda row: f'CUST-{str(row['row_number']).zfill(5)}'}},
    'first_name',
    'last_name',
    {"label": "email", "key_label": "email_address"},
    'phone',
    {"label": "gender", "key_label": "gender_binary"},
    {"label": "birth_date", "key_label": "datetime", "options": {
        "minimum_age": 18, "maximum_age": 70, "date_format": "iso"
    }},
    {'label': 'region', 'key_label': 'custom_list', 'options': {'values': REGIONS}},
    {'label': 'city', 'key_label': 'lambda',
        'options': {'func': lambda row: random.choice(CITIES.get(row['region'], ['Unknown']))}},
    {'label': 'acquisition_channel', 'key_label': 'custom_list',
     'options': {'values': ACQ_CHANNELS}},
    {"label": "registration_date", "key_label": "datetime", "options": {
        "from_date": "01/01/2021", "to_date": "12/31/2025", "date_format": "yyyy-mm-dd"
    }},
    {'label': 'loyalty_tier', 'key_label': 'lambda',
        'options': {'func': lambda: random.choices(SEGMENTS, weights=[5, 15, 30, 20, 15, 15])[0]}},
    {"label": "loyalty_points", "key_label": "number",
        "options": {"min": 0, "max": 50000}},
    {'label': 'is_active', 'key_label': 'lambda',
        'options': {'func': lambda: random.random() > 0.1}},
    {'label': 'preferred_channel', 'key_label': 'custom_list',
        'options': {'values': ['Online', 'In-Store', 'Both']}},

]


payload = IkiDataGenerator(schema).many(cust_n).data
df = pd.DataFrame(payload)
df = df.drop(columns=['row_number'])
df.to_csv(output_path, index=False)
print(f"Generated {cust_n:,} customer rows → {output_path}")
