# learning-python

A small P&L (profit & loss) app on Snowflake, built step by step while learning Python.

## Setup
1. A Snowflake CLI connection named `learn` in `~/.snowflake/connections.toml`
   (key-pair auth, service user `LEARN_APP`, database `LEARN_DB`, schema `RAW`).
2. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. Create the tables: `snow sql -c learn -f sql/01_tables.sql`

## Layout
- `sql/` — Snowflake DDL and views (run `01_tables.sql`, `02_pnl_view.sql`, `03_budget.sql` in order)
- `pnl/seed.py` — loads sample bookings and budget: `python -m pnl.seed`
- `app.py` — Streamlit P&L app: `streamlit run app.py`
