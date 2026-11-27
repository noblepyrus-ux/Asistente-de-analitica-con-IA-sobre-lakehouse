"""
Migrate Gold layer from S3 (Parquet) to Neon (PostgreSQL).
Reads each table folder from S3, concatenates Parquet files,
and inserts rows into the corresponding Neon table.
"""

import os
import io
import boto3
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==========================================
# 1. CONFIGURATION
# ==========================================
BUCKET_NAME = "lakehouse-andres-2026"
GOLD_PREFIX = "gold/"

# Neon connection (from .env)
NEON_URL = os.getenv("NEON_URL")

# Tables to migrate: (s3_folder, neon_table, columns)
TABLES = [
    {
        "s3_folder": "dim_product/",
        "neon_table": "dim_product",
        "columns": ["product_sk", "stock_code", "description"],
    },
    {
        "s3_folder": "dim_customer/",
        "neon_table": "dim_customer",
        "columns": ["customer_sk", "customer_id", "country"],
    },
    {
        "s3_folder": "dim_date/",
        "neon_table": "dim_date",
        "columns": ["date_sk", "date", "year", "month", "day", "weekday"],
    },
    {
        "s3_folder": "fact_sales/",
        "neon_table": "fact_sales",
        "columns": [
            "invoice", "product_sk", "customer_sk", "date_sk",
            "quantity", "unit_price", "total_amount", "is_return",
        ],
    },
]

# ==========================================
# 2. HELPERS
# ==========================================
s3 = boto3.client("s3")


def read_parquet_from_s3(bucket: str, prefix: str) -> pd.DataFrame:
    """Read all Parquet files in a S3 prefix and concatenate them."""
    paginator = s3.get_paginator("list_objects_v2")
    pages = paginator.paginate(Bucket=bucket, Prefix=prefix)

    frames = []
    for page in pages:
        for obj in page.get("Contents", []):
            key = obj["Key"]
            if not key.endswith(".parquet"):
                continue
            print(f"  Reading s3://{bucket}/{key}")
            response = s3.get_object(Bucket=bucket, Key=key)
            df = pd.read_parquet(io.BytesIO(response["Body"].read()))
            frames.append(df)

    if not frames:
        raise ValueError(f"No Parquet files found in s3://{bucket}/{prefix}")

    return pd.concat(frames, ignore_index=True)

def insert_dataframe(conn, table: str, df: pd.DataFrame, columns: list[str]):
    """Insert a DataFrame into a Postgres table, skipping already-inserted rows."""
    # Keep only the columns we need, in the right order
    df = df[columns].copy()

    # Convert NaN/NaT to None for psycopg2
    df = df.where(df.notna(), None)

    # Convert to tuples
    tuples = [tuple(row) for row in df.to_numpy()]

    # Check how many rows already exist in Neon
    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        existing_rows = cur.fetchone()[0]

    if existing_rows > 0:
        print(f"  Skipping {existing_rows:,} already-inserted rows")
        tuples = tuples[existing_rows:]  # Saltar las que ya están

    if not tuples:
        print(f"  Table {table} already complete, nothing to insert")
        return

    cols_sql = ", ".join(columns)
    insert_sql = f"INSERT INTO {table} ({cols_sql}) VALUES %s"

    # Insert in small batches (500 rows) with commit after each
    batch_size = 500
    total_inserted = 0
    max_retries = 3

    for i in range(0, len(tuples), batch_size):
        batch = tuples[i:i + batch_size]
        
        # Retry logic with reconnection
        for attempt in range(max_retries):
            try:
                with conn.cursor() as cur:
                    execute_values(cur, insert_sql, batch, page_size=500)
                conn.commit()
                total_inserted += len(batch)
                if total_inserted % 50_000 == 0:
                    print(f"  Progress: {total_inserted:,} rows inserted")
                break  # Success, exit retry loop
            except psycopg2.OperationalError as e:
                print(f"  Connection lost at {total_inserted:,} rows. Reconnecting (attempt {attempt + 1}/{max_retries})...")
                if attempt < max_retries - 1:
                    conn.close()
                    conn = psycopg2.connect(NEON_URL)
                    conn.autocommit = False
                else:
                    raise e

    print(f"  Inserted {total_inserted:,} rows into {table}")



# ==========================================
# 3. MAIN
# ==========================================
def main():
    if not NEON_URL:
        raise ValueError("NEON_URL not set in .env")

    print("=" * 60)
    print(" MIGRATING GOLD LAYER (S3 → Neon)")
    print("=" * 60)

    # Connect to Neon
    print("\nConnecting to Neon...")
    conn = psycopg2.connect(NEON_URL)
    print("Connected.")

    try:
        for tbl in TABLES:
            print(f"\n▶ Migrating {tbl['neon_table']}...")

            # Read from S3
            df = read_parquet_from_s3(BUCKET_NAME, GOLD_PREFIX + tbl["s3_folder"])
            print(f"  Total rows: {len(df):,}")

            # Skip TRUNCATE to allow resumable migration
# with conn.cursor() as cur:
#     cur.execute(f"TRUNCATE TABLE {tbl['neon_table']}")
# conn.commit()

            # Insert
            insert_dataframe(conn, tbl["neon_table"], df, tbl["columns"])

        print("\n" + "=" * 60)
        print(" MIGRATION COMPLETED SUCCESSFULLY!")
        print("=" * 60)

    finally:
        conn.close()
        print("\nConnection closed.")


if __name__ == "__main__":
    main()