"""Tests for the sample-data rules in pnl/seed.py (no Snowflake needed).

Run:  pytest
"""

import random

import pandas as pd
import pytest

from pnl import seed

ACCOUNTS = {4000, 4100, 5000, 6000, 6100, 6200}


def test_salary_raise_every_july():
    first = seed.YEARS[0]
    assert seed.salaries(first, 1) == 30_000
    assert seed.salaries(first, 6) == 30_000
    assert seed.salaries(first, 7) == 33_000      # first raise
    assert seed.salaries(first + 1, 1) == 33_000  # keeps last year's level
    assert seed.salaries(first + 1, 7) == 36_000  # next raise


def test_months_since_start_runs_across_years():
    first = seed.YEARS[0]
    assert seed.months_since_start(first, 1) == 0
    assert seed.months_since_start(first, 12) == 11
    assert seed.months_since_start(first + 1, 1) == 12


@pytest.mark.parametrize("month", [1, 6, 12])
def test_monthly_amounts_are_positive_for_every_account(month):
    amounts = seed.monthly_amounts(seed.YEARS[0], month, random.Random(0))
    assert set(amounts) == ACCOUNTS
    assert all(a > 0 for a in amounts.values())


def test_cogs_is_about_45_percent_of_product_sales():
    amounts = seed.monthly_amounts(seed.YEARS[0], 3, random.Random(0))
    assert 0.43 <= amounts[5000] / amounts[4000] <= 0.47


def test_budget_misses_the_july_raise():
    year = seed.YEARS[-1]
    assert seed.monthly_budget(year, 12)[6000] == seed.salaries(year, 1)
    assert seed.monthly_budget(year, 12)[6000] < seed.salaries(year, 12)


def test_entries_cover_every_account_every_month():
    df = seed.build_entries()
    assert len(df) == len(seed.YEARS) * 12 * len(ACCOUNTS)
    assert not df.duplicated(["ENTRY_DATE", "ACCOUNT_ID"]).any()
    assert (df["AMOUNT"] > 0).all()
    # Booked on the last day of each month.
    assert pd.to_datetime(df["ENTRY_DATE"]).dt.is_month_end.all()


def test_entries_are_reproducible():
    # Fixed SEED -> identical data on every run.
    assert seed.build_entries().equals(seed.build_entries())


def test_budget_has_one_row_per_account_per_month():
    df = seed.build_budget()
    assert len(df) == len(seed.YEARS) * 12 * len(ACCOUNTS)
    assert not df.duplicated(["MONTH", "ACCOUNT_ID"]).any()
