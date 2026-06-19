# dags/retail_etl_dag.py
#

from datetime import datetime, timedelta
import subprocess
import os

from airflow.sdk import DAG, task
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DBT_PROJECT_DIR = PROJECT_ROOT / "retail_dbt"
DBT_PROFILES_DIR = PROJECT_ROOT / "retail_dbt"
DBT_PROFILE = "retail_analytics"

default_args = {
    "owner": "ikidevs",
    "depends_on_past": False,
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="retail_analytics_pipeline",
    description="Retail Analytics Medallion Architecture Pipeline",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    default_args=default_args,
    is_paused_upon_creation=True,
    tags=["retail", "lakehouse", "snowflake", "dbt", "medallion"],
) as dag:

    @task(task_id="init_warehouse")
    def init_wh():
        subprocess.run(
            ["python", "scripts/load_new_warehouse.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Warehouse and Schema Loaded"

    # ------------------------------------------------------------------
    # Generate Synthetic Data
    # All 4 run in parallel — each script writes its own CSV independently.
    # ------------------------------------------------------------------

    @task(task_id="generate_sales")
    def generate_sales():
        subprocess.run(
            ["python", "scripts/generate_sales.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Sales data generated"

    @task(task_id="generate_inventory")
    def generate_inventory():
        subprocess.run(
            ["python", "scripts/generate_inventory.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Inventory data generated"

    @task(task_id="generate_customers")
    def generate_customers():
        subprocess.run(
            ["python", "scripts/generate_customers.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Customer data generated"

    @task(task_id="generate_supply_chain")
    def generate_supply_chain():
        subprocess.run(
            ["python", "scripts/generate_supply_chain.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Supply chain data generated"

    # ------------------------------------------------------------------
    # Bronze Layer
    # ------------------------------------------------------------------

    @task(task_id="load_bronze")
    def load_bronze():
        subprocess.run(
            ["python", "scripts/load_bronze.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=3600,
        )
        return "Bronze layer loaded"

    # ------------------------------------------------------------------
    # dbt Clean
    # Wipes stale target/ and dbt_packages/ before each daily run.
    # ------------------------------------------------------------------

    @task(task_id="dbt_clean")
    def dbt_clean():
        subprocess.run(
            [
                "dbt", "clean",
                "--profiles-dir", str(DBT_PROFILES_DIR),
                "--profile",      DBT_PROFILE,
            ],
            cwd=DBT_PROJECT_DIR,
            check=True,
            timeout=300,
        )
        return "dbt clean completed"

    # ------------------------------------------------------------------
    # dbt Deps
    # Installs packages.yml (dbt_utils, dbt_expectations).
    # Must run before run or test.
    # ------------------------------------------------------------------

    @task(task_id="dbt_deps")
    def dbt_deps():
        subprocess.run(
            [
                "dbt", "deps",
                "--profiles-dir", str(DBT_PROFILES_DIR),
                "--profile",      DBT_PROFILE,
            ],
            cwd=DBT_PROJECT_DIR,
            check=True,
            timeout=300,
        )
        return "dbt deps installed"

    # ------------------------------------------------------------------
    # Generate dim_date
    # ------------------------------------------------------------------

    @task(task_id="generate_dim_date")
    def generate_dim_date():
        subprocess.run(
            ["python", "scripts/generate_dim_date.py"],
            cwd=PROJECT_ROOT,
            check=True,
            timeout=600,
        )
        return "dim_date loaded to Snowflake gold"

    # ------------------------------------------------------------------
    # Silver Layer
    # ------------------------------------------------------------------

    @task(task_id="run_dbt_staging")
    def run_dbt_staging():
        subprocess.run(
            [
                "dbt", "run",
                "--select",       "staging",
                "--profiles-dir", str(DBT_PROFILES_DIR),
                "--profile",      DBT_PROFILE,
            ],
            cwd=DBT_PROJECT_DIR,
            check=True,
            timeout=3600,
        )
        return "Silver layer completed"

    # ------------------------------------------------------------------
    # Gold Layer
    # ------------------------------------------------------------------

    @task(task_id="run_dbt_marts")
    def run_dbt_marts():
        subprocess.run(
            [
                "dbt", "run",
                "--select",       "marts",
                "--profiles-dir", str(DBT_PROFILES_DIR),
                "--profile",      DBT_PROFILE,
            ],
            cwd=DBT_PROJECT_DIR,
            check=True,
            timeout=3600,
        )
        return "Gold layer completed"

    # ------------------------------------------------------------------
    # dbt Tests
    # ------------------------------------------------------------------

    @task(task_id="run_dbt_tests")
    def run_dbt_tests():
        subprocess.run(
            [
                "dbt", "test",
                "--profiles-dir", str(DBT_PROFILES_DIR),
                "--profile",      DBT_PROFILE,
            ],
            cwd=DBT_PROJECT_DIR,
            check=True,
            timeout=3600,
        )
        return "dbt tests passed"

    # ------------------------------------------------------------------
    # Task instances
    # ------------------------------------------------------------------

    init_wh = init_wh()
    task_sales = generate_sales()
    task_inventory = generate_inventory()
    task_customers = generate_customers()
    task_supply_chain = generate_supply_chain()

    task_bronze = load_bronze()
    task_clean = dbt_clean()
    task_deps = dbt_deps()
    task_dim_date = generate_dim_date()
    task_silver = run_dbt_staging()
    task_gold = run_dbt_marts()
    task_tests = run_dbt_tests()

    # ------------------------------------------------------------------
    # Task Dependencies
    #
    # generators (parallel) → bronze → clean → deps → dim_date
    #                                                      → silver → gold → dq → tests
    # ------------------------------------------------------------------

    init_wh >> [task_sales, task_inventory,
                task_customers, task_supply_chain] >> task_bronze
    task_bronze >> task_clean >> task_deps >> task_dim_date
    task_dim_date >> task_silver >> task_gold >> task_tests
