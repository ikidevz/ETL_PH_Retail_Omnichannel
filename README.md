# ph-retail-omnichannel

![cover_img](https://tdhghaslnufgtzjybhhf.supabase.co/storage/v1/object/public/content/ETL%20Engineer%20Portfoilo/ph_retail_omnichannel.png)

End-to-end ELT pipeline for a Philippine retail chain operating across online channels (Lazada, Shopee, SM Online) and physical stores (BGC, Cebu, Davao). Consolidates sales, inventory, customer, and supply chain data into a Kimball star schema on Snowflake for business analytics and dashboarding.

---

## Architecture

```
Source Data (CSV simulation)
        ↓
Bronze (raw_*) — exact copy, append-only, no transformation
        ↓
Silver (stg_*) — cleaned, typed, deduped, enriched
        ↓
Gold (dim_* / fct_*) — Kimball star schema, incremental loads
        ↓
Dashboard (Metabase / Preset)
```

**ETL Method:** Kimball (Bottom-Up)
**Data Model:** Dimensional — Star Schema
**Snowflake Database:** `retail_db`
**Airflow Schedule:** Daily at 2AM

---

## Data Model

### Fact Tables

| Table              | Grain                              | Key Measures                                                  |
| ------------------ | ---------------------------------- | ------------------------------------------------------------- |
| `fct_sales`        | 1 row per order line               | `gross_sales`, `net_sales`, `discount_amount`, `qty_sold`     |
| `fct_inventory`    | 1 row per SKU per location per day | `on_hand_qty`, `in_transit_qty`, `days_of_supply`             |
| `fct_supply_chain` | 1 row per PO line                  | `qty_ordered`, `qty_received`, `lead_time_days`, `delay_days` |

### Dimension Tables

| Table          | Key Attributes                                   |
| -------------- | ------------------------------------------------ |
| `dim_date`     | `fiscal_month`, `quarter`, `is_ph_holiday`       |
| `dim_customer` | `loyalty_tier`, `region`, `acquisition_channel`  |
| `dim_product`  | `sku`, `category`, `brand`, `unit_cost`          |
| `dim_store`    | `store_type` (online/physical), `city`, `region` |
| `dim_supplier` | `supplier_name`, `country`, `lead_time_tier`     |

### dbt Packages Used

- `dbt-labs/dbt_utils` — `generate_surrogate_key` for dimension surrogate keys
- `calogica/dbt_expectations` — column range and referential integrity tests

---

## Project Structure

```
ph-retail-omnichannel/
├── snowflake/
│   └── setup.sql                  # retail_db schemas (bronze, silver, gold)
├── data/                          # Generated CSVs (gitignored)
├── scripts/
│   ├── generate_sales.py          # 50K order lines, 8 channels, PH sale seasons
│   ├── generate_inventory.py      # 90-day snapshots, 20 stores + 3 warehouses
│   ├── generate_customers.py      # 5K customers, PH regions, loyalty tiers
│   ├── generate_supply_chain.py   # 8K PO lines, 10 suppliers
│   └── load_bronze.py             # PUT + COPY INTO Snowflake bronze
├── retail_dbt/
│   ├── dbt_project.yml
│   ├── packages.yml               # dbt_utils, dbt_expectations
│   ├── macros/
│   │   └── generate_schema_name.sql  # routes staging→silver, marts→gold
│   ├── seeds/
│   │   └── dim_date.csv
│   ├── models/
│   │   ├── staging/               # stg_sales, stg_inventory, stg_customers, stg_supply_chain
│   │   └── marts/
│   │       ├── core/              # dim_* and fct_* models
│   │       └── reporting/         # rpt_daily_sales, rpt_inventory_health
│   └── tests/
└── dags/
    └── retail_etl_dag.py
```

---

## Simulated Data

| File                   | Rows     | Description                                                                                                |
| ---------------------- | -------- | ---------------------------------------------------------------------------------------------------------- |
| `raw_sales.csv`        | 50,000   | Order lines across 8 channels, 300 SKUs, 5K customers — PH sale seasons embedded (11.11, 12.12, Christmas) |
| `raw_inventory.csv`    | ~270,000 | Daily snapshots for 20 stores + 3 warehouses over 90 days, stockout and overstock flags                    |
| `raw_customers.csv`    | 5,000    | PH customers with regional cities, loyalty tiers (VIP/Loyal/Regular), acquisition channels                 |
| `raw_supply_chain.csv` | 8,000    | PO lines from 10 suppliers (PH, CN, KR, JP, US), 35% simulated delay rate                                  |

---

## Quick Start

```bash
# Activate shared venv (from portfolio-infra)
source ../portfolio-infra/.venv/bin/activate

# Step 1 — Generate raw data
python scripts/generate_sales.py
python scripts/generate_inventory.py
python scripts/generate_customers.py
python scripts/generate_supply_chain.py

# Step 2 — Load to Snowflake bronze
python scripts/load_bronze.py

# Step 3 — Run dbt
cd retail_dbt
dbt deps --profiles-dir ../../portfolio-infra/dbt        # install packages (once per clone)
dbt seed --profiles-dir ../../portfolio-infra/dbt --profile retail
dbt run  --profiles-dir ../../portfolio-infra/dbt --profile retail
dbt test --profiles-dir ../../portfolio-infra/dbt --profile retail
```

---

## Airflow DAG

**File:** `dags/retail_etl_dag.py`
**Schedule:** `0 2 * * *` — daily at 2AM

```
extract_and_load_bronze
        ↓
run_dbt_deps          ← installs dbt_utils/dbt_expectations inside the container
        ↓
run_dbt_staging       ← builds stg_* models in silver schema
        ↓
run_dbt_marts         ← builds dim_* and fct_* in gold schema
        ↓
run_dbt_tests         ← dbt test on all mart models
```

All `dbt` subprocess calls use:

- `cwd=DBT_PROJECT_DIR` — `/usr/local/airflow/include/ph-retail-omnichannel/retail_dbt`
- `--profiles-dir` — `/usr/local/airflow/include/portfolio-infra/dbt`
- `--profile retail`

---

## Iki Toolkit

| Tool               | Used     | Purpose                             |
| ------------------ | -------- | ----------------------------------- |
| `IkiDataGenerator` | Optional | Swap-in for `generate_*.py` scripts |

---

## Dashboard Targets (Metabase / Preset)

| Chart                    | Source Model                | Metric                            |
| ------------------------ | --------------------------- | --------------------------------- |
| Daily Revenue Trend      | `fct_sales`                 | `SUM(net_sales)` by `date_key`    |
| Sales by Channel         | `fct_sales` + `dim_store`   | `net_sales` by `channel`          |
| Top 10 Products          | `fct_sales` + `dim_product` | `SUM(qty_sold)`                   |
| Inventory Days of Supply | `fct_inventory`             | `AVG(days_of_supply)` by store    |
| Supply Chain Lead Time   | `fct_supply_chain`          | `AVG(lead_time_days)` by supplier |

---

## Prerequisites

- `portfolio-infra/snowflake/setup.sql` run once in Snowflake
- `portfolio-infra/.env` filled in
- Local venv active (`source portfolio-infra/.venv/bin/activate`)
- `~/.dbt/profiles.yml` copied from `portfolio-infra/dbt/profiles.yml`
- For Airflow: project symlinked into `portfolio-infra/airflow/include/` (see infra README)
