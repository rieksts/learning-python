# learning-python

A small P&L (profit & loss) app on Snowflake, built step by step while learning Python.

## Setup
1. A Snowflake CLI connection named `learn` in `~/.snowflake/connections.toml`
   (key-pair auth, service user `LEARN_APP`, database `LEARN_DB`, schema `RAW`).
2. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. Create the tables and views (in this order):
   ```bash
   snow sql -c learn -f sql/01_tables.sql
   snow sql -c learn -f sql/02_pnl_view.sql
   snow sql -c learn -f sql/03_budget.sql
   ```
4. Load sample data: `python -m pnl.seed`
5. Run the app: `streamlit run app.py`

## Layout
- `sql/` — Snowflake DDL and views (run `01_tables.sql`, `02_pnl_view.sql`, `03_budget.sql` in order)
- `pnl/seed.py` — loads 3 years (2023–2025) of sample bookings and budget: `python -m pnl.seed`
- `app.py` — Streamlit P&L app: `streamlit run app.py`
- `tests/` — tests for the seed rules (no Snowflake needed): `pytest`

## Streamlit in Snowflake
The same `app.py` also runs inside Snowflake (it uses Snowflake's session there,
and the `learn` connection locally). Defined in `snowflake.yml`.
- Deploy / update: `snow streamlit deploy -c learn --replace`
- Link: `snow streamlit get-url -c learn PNL_APP`
- Open in Snowsight with a role that inherits `LEARN_ROLE` (e.g. SYSADMIN).
