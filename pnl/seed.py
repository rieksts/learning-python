"""Step 3: generate one year of sample GL bookings (GL_ENTRIES) and a budget (BUDGET).

Run from the repo root:  python -m pnl.seed
Re-running replaces all rows (TRUNCATE first), so it is safe to repeat.
"""

import random

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

YEAR = 2025
SEED = 42  # fixed seed -> same "random" data every run


def monthly_amounts(month: int, rng: random.Random) -> dict[int, float]:
    """Return {account_id: amount} for one month. All amounts are positive.

    Play with these rules to change the shape of the P&L.
    """
    product_sales = 80_000 * (1.02 ** (month - 1)) * rng.uniform(0.9, 1.1)  # +2%/month trend
    if month == 12:
        product_sales *= 1.3  # holiday season

    return {
        4000: product_sales,                                   # Product sales
        4100: 20_000 * rng.uniform(0.85, 1.15),                # Service revenue
        5000: product_sales * rng.uniform(0.43, 0.47),         # COGS ~45% of product sales
        6000: 30_000 if month < 7 else 33_000,                 # Salaries: raise in July
        6100: 8_000,                                           # Rent: fixed
        6200: 5_000 * rng.uniform(0.7, 1.3) * (1.5 if month >= 10 else 1),  # Marketing: Q4 push
    }


def monthly_budget(month: int) -> dict[int, float]:
    """The plan made at the start of the year: no noise, and it misses
    the July salary raise and the Q4 marketing push (-> visible variances)."""
    product_sales = 82_000 * (1.02 ** (month - 1))  # slightly ambitious target
    return {
        4000: product_sales,
        4100: 20_000,
        5000: product_sales * 0.45,
        6000: 30_000,
        6100: 8_000,
        6200: 5_000,
    }


def build_budget() -> pd.DataFrame:
    rows = [
        {"MONTH": pd.Timestamp(YEAR, month, 1).date(), "ACCOUNT_ID": account_id, "AMOUNT": round(amount, 2)}
        for month in range(1, 13)
        for account_id, amount in monthly_budget(month).items()
    ]
    return pd.DataFrame(rows)


def build_entries() -> pd.DataFrame:
    """One row per account per month, booked on the last day of the month."""
    rng = random.Random(SEED)
    rows = []
    for month in range(1, 13):
        booking_date = (pd.Timestamp(YEAR, month, 1) + pd.offsets.MonthEnd()).date()
        for account_id, amount in monthly_amounts(month, rng).items():
            rows.append({
                "ENTRY_DATE": booking_date,
                "ACCOUNT_ID": account_id,
                "AMOUNT": round(amount, 2),
                "DESCRIPTION": f"Sample booking {booking_date:%Y-%m}",
            })
    # Column names in UPPER CASE so they match Snowflake's unquoted identifiers.
    # ENTRY_ID is left out: Snowflake fills it via AUTOINCREMENT.
    return pd.DataFrame(rows)


def main() -> None:
    tables = {"GL_ENTRIES": build_entries(), "BUDGET": build_budget()}
    with snowflake.connector.connect(connection_name="learn") as conn:
        for table, df in tables.items():
            conn.cursor().execute(f"TRUNCATE TABLE {table}")
            success, _, nrows, _ = write_pandas(conn, df, table, use_logical_type=True)
            print(f"Loaded {nrows} rows into {table} (success={success})")


if __name__ == "__main__":
    main()
