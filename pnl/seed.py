"""Step 3: generate three years of sample GL bookings (GL_ENTRIES) and a budget (BUDGET).

Run from the repo root:  python -m pnl.seed
Re-running replaces all rows (TRUNCATE first), so it is safe to repeat.
"""

import random

import pandas as pd
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas

YEARS = [2023, 2024, 2025]
SEED = 42  # fixed seed -> same "random" data every run


def months_since_start(year: int, month: int) -> int:
    """0 for the first month of the first year, 1 for the next, ... (drives the growth trend)."""
    return (year - YEARS[0]) * 12 + (month - 1)


def salaries(year: int, month: int) -> float:
    """30k/month at the start, +3k raise every July."""
    raises = (year - YEARS[0]) + (1 if month >= 7 else 0)
    return 30_000 + 3_000 * raises


def monthly_amounts(year: int, month: int, rng: random.Random) -> dict[int, float]:
    """Return {account_id: amount} for one month. All amounts are positive.

    Play with these rules to change the shape of the P&L.
    """
    t = months_since_start(year, month)
    product_sales = 80_000 * (1.015 ** t) * rng.uniform(0.9, 1.1)  # +1.5%/month trend
    if month == 12:
        product_sales *= 1.3  # holiday season

    return {
        4000: product_sales,                                   # Product sales
        4100: 20_000 * rng.uniform(0.85, 1.15),                # Service revenue
        5000: product_sales * rng.uniform(0.43, 0.47),         # COGS ~45% of product sales
        6000: salaries(year, month),                           # Salaries: raise every July
        6100: 8_000,                                           # Rent: fixed
        6200: 5_000 * rng.uniform(0.7, 1.3) * (1.5 if month >= 10 else 1),  # Marketing: Q4 push
    }


def monthly_budget(year: int, month: int) -> dict[int, float]:
    """The plan made at the start of each year: no noise, and it misses
    the July salary raise and the Q4 marketing push (-> visible variances)."""
    product_sales = 82_000 * (1.015 ** months_since_start(year, month))  # slightly ambitious target
    return {
        4000: product_sales,
        4100: 20_000,
        5000: product_sales * 0.45,
        6000: salaries(year, 1),  # January level, raise not planned
        6100: 8_000,
        6200: 5_000,
    }


def build_budget() -> pd.DataFrame:
    rows = [
        {"MONTH": pd.Timestamp(year, month, 1).date(), "ACCOUNT_ID": account_id, "AMOUNT": round(amount, 2)}
        for year in YEARS
        for month in range(1, 13)
        for account_id, amount in monthly_budget(year, month).items()
    ]
    return pd.DataFrame(rows)


def build_entries() -> pd.DataFrame:
    """One row per account per month, booked on the last day of the month."""
    rng = random.Random(SEED)
    rows = []
    for year in YEARS:
        for month in range(1, 13):
            booking_date = (pd.Timestamp(year, month, 1) + pd.offsets.MonthEnd()).date()
            for account_id, amount in monthly_amounts(year, month, rng).items():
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
            # Fine for sample data: if the load fails, just rerun. (A real pipeline
            # would load a staging table, then swap or MERGE, so the target is never empty.)
            conn.cursor().execute(f"TRUNCATE TABLE {table}")
            success, _, nrows, _ = write_pandas(conn, df, table, use_logical_type=True)
            print(f"Loaded {nrows} rows into {table} (success={success})")


if __name__ == "__main__":
    main()
