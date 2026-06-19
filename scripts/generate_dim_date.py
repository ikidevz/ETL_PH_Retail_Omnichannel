# scripts/generate_dim_date.py
#
# Generates the dim_date dimension table and writes it directly to
# Snowflake retail_db.gold.dim_date.


import os
import sys
import pandas as pd
from datetime import date, timedelta
from dotenv import load_dotenv
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

load_dotenv()

# ------------------------------------------------------------------
# Date range — override via CLI args or environment variables
# ------------------------------------------------------------------
DEFAULT_START = "2020-01-01"
DEFAULT_END = "2026-12-31"

start_str = sys.argv[1] if len(sys.argv) > 1 else os.getenv(
    "DIM_DATE_START", DEFAULT_START)
end_str = sys.argv[2] if len(sys.argv) > 2 else os.getenv(
    "DIM_DATE_END",   DEFAULT_END)

start_date = date.fromisoformat(start_str)
end_date = date.fromisoformat(end_str)

# ------------------------------------------------------------------
# PH public holidays
# Extend this set when the government announces the following year's holidays.
# ------------------------------------------------------------------
PH_HOLIDAYS = {
    # 2023
    "2023-01-01", "2023-01-22", "2023-02-25", "2023-04-06",
    "2023-04-07", "2023-04-08", "2023-04-09", "2023-04-10",
    "2023-05-01", "2023-06-12", "2023-08-21", "2023-08-28",
    "2023-11-01", "2023-11-02", "2023-11-30", "2023-12-08",
    "2023-12-25", "2023-12-30", "2023-12-31",
    # 2024
    "2024-01-01", "2024-02-10", "2024-02-25", "2024-03-28",
    "2024-03-29", "2024-03-30", "2024-03-31", "2024-04-09",
    "2024-05-01", "2024-06-12", "2024-08-21", "2024-08-26",
    "2024-11-01", "2024-11-02", "2024-11-30", "2024-12-08",
    "2024-12-25", "2024-12-30", "2024-12-31",
    # 2025
    "2025-01-01", "2025-01-29", "2025-02-25", "2025-04-17",
    "2025-04-18", "2025-04-19", "2025-04-20", "2025-04-21",
    "2025-05-01", "2025-06-12", "2025-08-21", "2025-08-25",
    "2025-11-01", "2025-11-02", "2025-11-30", "2025-12-08",
    "2025-12-25", "2025-12-30", "2025-12-31",
    # 2026
    "2026-01-01", "2026-02-17", "2026-02-25", "2026-04-02",
    "2026-04-03", "2026-04-04", "2026-04-05", "2026-04-09",
    "2026-05-01", "2026-06-12", "2026-08-21", "2026-08-31",
    "2026-11-01", "2026-11-02", "2026-11-30", "2026-12-08",
    "2026-12-25", "2026-12-30", "2026-12-31",
}

MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
DAY_NAMES = [
    "Sunday", "Monday", "Tuesday", "Wednesday",
    "Thursday", "Friday", "Saturday",
]


def is_sale_season(d: date) -> bool:
    """PH retail sale seasons: 11.11, 12.12, Christmas week, Summer (Mar–Apr)."""
    return (
        (d.month == 11 and d.day == 11)
        or (d.month == 12 and d.day == 12)
        or (d.month == 12 and d.day >= 18)
        or (d.month in [3, 4])
    )


# ------------------------------------------------------------------
# Generate date rows
# ------------------------------------------------------------------
def generate_dim_date(start: date, end: date) -> pd.DataFrame:
    rows = []
    d = start
    while d <= end:
        iso = d.isoformat()
        dow = d.isoweekday() % 7

        rows.append({
            "DATE_KEY":         iso,
            "DAY_OF_WEEK_NUM":  dow,
            "DAY_OF_WEEK_NAME": DAY_NAMES[dow],
            "DAY_OF_MONTH":     d.day,
            "WEEK_OF_YEAR":     d.isocalendar()[1],
            "MONTH_NUM":        d.month,
            "MONTH_NAME":       MONTH_NAMES[d.month - 1],
            "QUARTER":          (d.month - 1) // 3 + 1,
            "YEAR":             d.year,
            "IS_WEEKEND":       dow in (0, 6),
            "IS_PH_HOLIDAY":    iso in PH_HOLIDAYS,
            "IS_SALE_SEASON":   is_sale_season(d),
        })
        d += timedelta(days=1)

    df = pd.DataFrame(rows)

    # Explicit dtypes so write_pandas maps to correct Snowflake column types
    df["DATE_KEY"] = pd.to_datetime(df["DATE_KEY"]).dt.date
    df["DAY_OF_WEEK_NUM"] = df["DAY_OF_WEEK_NUM"].astype("int64")
    df["DAY_OF_MONTH"] = df["DAY_OF_MONTH"].astype("int64")
    df["WEEK_OF_YEAR"] = df["WEEK_OF_YEAR"].astype("int64")
    df["MONTH_NUM"] = df["MONTH_NUM"].astype("int64")
    df["QUARTER"] = df["QUARTER"].astype("int64")
    df["YEAR"] = df["YEAR"].astype("int64")
    df["IS_WEEKEND"] = df["IS_WEEKEND"].astype(bool)
    df["IS_PH_HOLIDAY"] = df["IS_PH_HOLIDAY"].astype(bool)
    df["IS_SALE_SEASON"] = df["IS_SALE_SEASON"].astype(bool)

    return df


# ------------------------------------------------------------------
# Write to Snowflake
# ------------------------------------------------------------------
def load_to_snowflake(df: pd.DataFrame) -> None:
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
        role=os.getenv("SNOWFLAKE_ROLE"),
        database=os.getenv("SNOWFLAKE_DB_RETAIL", "retail_db"),
        schema="gold",
    )

    cur = conn.cursor()

    cur.execute("""
        CREATE OR REPLACE TABLE retail_db.gold.dim_date (
            date_key         DATE        NOT NULL,
            day_of_week_num  INTEGER     NOT NULL,
            day_of_week_name VARCHAR(10) NOT NULL,
            day_of_month     INTEGER     NOT NULL,
            week_of_year     INTEGER     NOT NULL,
            month_num        INTEGER     NOT NULL,
            month_name       VARCHAR(15) NOT NULL,
            quarter          INTEGER     NOT NULL,
            year             INTEGER     NOT NULL,
            is_weekend       BOOLEAN     NOT NULL,
            is_ph_holiday    BOOLEAN     NOT NULL,
            is_sale_season   BOOLEAN     NOT NULL,
            PRIMARY KEY (date_key)
        )
    """)

    success, num_chunks, num_rows, _ = write_pandas(
        conn=conn,
        df=df,
        table_name="DIM_DATE",
        database="RETAIL_DB",
        schema="GOLD",
        overwrite=True,
        quote_identifiers=False,
    )

    conn.close()

    if not success:
        raise RuntimeError(f"write_pandas failed — {num_rows} rows attempted")

    print(f"dim_date loaded: {num_rows:,} rows ({start_date} → {end_date})")


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    print(f"Generating dim_date: {start_date} → {end_date}")
    df = generate_dim_date(start_date, end_date)
    print(f"  {len(df):,} rows generated")
    load_to_snowflake(df)
