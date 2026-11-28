"""Step 5: Streamlit P&L app on top of the PNL_MONTHLY view.

Run:  streamlit run app.py
"""

import pandas as pd
import snowflake.connector
import streamlit as st

st.set_page_config(page_title="P&L", layout="wide")


@st.cache_resource  # one connection per app process, reused across reruns
def get_connection():
    # Inside Streamlit in Snowflake: reuse the session Snowflake provides.
    # Only the two "not in Snowflake" cases fall back; any other error is raised.
    try:
        from snowflake.snowpark.context import get_active_session
        from snowflake.snowpark.exceptions import SnowparkSessionException
    except ImportError:  # Snowpark not installed (local venv)
        pass
    else:
        try:
            return get_active_session().connection
        except SnowparkSessionException:  # Snowpark installed, but no active session
            pass
    # On your PC: the Snowflake CLI connection from ~/.snowflake/connections.toml.
    # paramstyle="qmark" = "?" placeholders, the same style the Snowflake session uses.
    return snowflake.connector.connect(connection_name="learn", paramstyle="qmark")


@st.cache_data(ttl=600)  # cache query results for 10 minutes
def load_pnl() -> pd.DataFrame:
    sql = "SELECT * FROM PNL_MONTHLY ORDER BY month"
    df = get_connection().cursor().execute(sql).fetch_pandas_all()
    df.columns = df.columns.str.lower()  # Snowflake returns UPPER CASE names
    df["month"] = pd.to_datetime(df["month"])
    num_cols = df.columns.drop("month")
    df[num_cols] = df[num_cols].astype(float)  # NUMBER(x,2) may arrive as Decimal
    return df


@st.cache_data(ttl=600)
def load_entries(section: str, start: str, end: str) -> pd.DataFrame:
    """Bookings behind one P&L section, for months start..end ('YYYY-MM')."""
    sql = """
        SELECT g.entry_date, g.account_id, a.account_name, g.amount, g.description
        FROM GL_ENTRIES g
        JOIN ACCOUNTS  a ON a.account_id = g.account_id
        WHERE a.pnl_section = ?
          -- Plain range on the raw column (no function around entry_date),
          -- so Snowflake can skip data blocks outside it (partition pruning).
          AND g.entry_date >= TO_DATE(?, 'YYYY-MM')
          AND g.entry_date <  DATEADD(month, 1, TO_DATE(?, 'YYYY-MM'))
        ORDER BY g.entry_date, g.account_id
    """
    # ? placeholders: values are sent separately from the SQL (no SQL injection).
    df = get_connection().cursor().execute(sql, (section, start, end)).fetch_pandas_all()
    df.columns = df.columns.str.lower()
    df["amount"] = df["amount"].astype(float)
    return df


@st.cache_data(ttl=600)
def load_budget_vs_actual(start: str, end: str) -> pd.DataFrame:
    """Budget vs actual per account, summed over months start..end ('YYYY-MM')."""
    sql = """
        SELECT pnl_section, account_name,
               SUM(actual) AS actual, SUM(budget) AS budget,
               SUM(variance) AS variance, SUM(fav_variance) AS fav_variance
        FROM PNL_BUDGET_VS_ACTUAL
        WHERE month BETWEEN TO_DATE(?, 'YYYY-MM') AND TO_DATE(?, 'YYYY-MM')
        GROUP BY pnl_section, account_name, sort_order
        ORDER BY sort_order
    """
    df = get_connection().cursor().execute(sql, (start, end)).fetch_pandas_all()
    df.columns = df.columns.str.lower()
    num_cols = ["actual", "budget", "variance", "fav_variance"]
    df[num_cols] = df[num_cols].astype(float)
    return df


def fmt(x: float) -> str:
    return f"{x:,.0f}"


st.title("Profit & Loss")

df = load_pnl()
if df.empty:
    st.warning("PNL_MONTHLY is empty. Load sample data with: python -m pnl.seed")
    st.stop()

# --- Filter: year ------------------------------------------------------------
ALL = "All years"
years = sorted(df["month"].dt.year.unique().tolist(), reverse=True)  # latest first = default
year = st.radio("Year", [*years, ALL], horizontal=True)
sel = df if year == ALL else df[df["month"].dt.year == year]
# 'YYYY-MM' bounds of the selection, used by the budget and drill-down queries.
start, end = sel["month"].min().strftime("%Y-%m"), sel["month"].max().strftime("%Y-%m")

# --- Headline figures -------------------------------------------------------
revenue, gross, net = sel["revenue"].sum(), sel["gross_profit"].sum(), sel["net_income"].sum()
c1, c2, c3 = st.columns(3)
c1.metric("Revenue", fmt(revenue))
margin = lambda x: f"{x / revenue:.1%} margin" if revenue else None  # no revenue -> no margin
c2.metric("Gross profit", fmt(gross), margin(gross))
c3.metric("Net income", fmt(net), margin(net))

# --- Chart ------------------------------------------------------------------
st.subheader("Monthly trend")
chart = sel.set_index("month")[["revenue", "gross_profit", "net_income"]]
st.line_chart(chart)

st.subheader("Net income, year to date")
st.area_chart(sel.set_index("month")["net_income_ytd"])

# --- P&L statement: lines as rows, periods as columns -----------------------
# One year selected -> a column per month; "All years" -> a column per year.
st.subheader("P&L statement")
lines = {
    "revenue": "Revenue",
    "cogs": "Cost of goods sold",
    "gross_profit": "Gross profit",
    "opex": "Operating expenses",
    "net_income": "Net income",
}
period = sel["month"].dt.strftime("%Y") if year == ALL else sel["month"].dt.strftime("%Y-%m")
statement = sel.groupby(period)[list(lines)].sum().T
statement.index = list(lines.values())
statement.columns.name = None  # drop the leftover "month" header label
statement["Total"] = statement.sum(axis=1)
st.dataframe(statement.style.format("{:,.0f}"), width="stretch")

# --- Budget vs actual -------------------------------------------------------
st.subheader("Budget vs actual")
bva = load_budget_vs_actual(start, end)

# Net income line: revenue counts +, costs count -.
sign = bva["pnl_section"].map({"REVENUE": 1, "COGS": -1, "OPEX": -1})
net_actual, net_budget = (bva["actual"] * sign).sum(), (bva["budget"] * sign).sum()
b1, b2 = st.columns(2)
b1.metric("Net income vs budget", fmt(net_actual), f"{net_actual - net_budget:+,.0f} vs budget")
b2.metric("Budgeted net income", fmt(net_budget))

table = bva.set_index("account_name")[["actual", "budget", "variance", "fav_variance"]]
table["variance_pct"] = table["variance"] / table["budget"].where(table["budget"] != 0) * 100


def color_variance(row: pd.Series) -> list[str]:
    """Green when the variance is good for profit, red when bad."""
    color = "green" if row["fav_variance"] > 0 else "red" if row["fav_variance"] < 0 else ""
    return [f"color: {color}" if col in ("variance", "variance_pct") and color else "" for col in row.index]


st.dataframe(
    table.style.apply(color_variance, axis=1)
    .format({"actual": "{:,.0f}", "budget": "{:,.0f}", "variance": "{:+,.0f}", "variance_pct": "{:+.1f}%"})
    .hide(["fav_variance"], axis="columns"),
    width="stretch",
)
st.caption("Green = good for profit (more revenue or less cost than planned), red = bad.")

# --- Drill-down: bookings behind a P&L line ---------------------------------
st.subheader("Drill-down")
sections = {"Revenue": "REVENUE", "Cost of goods sold": "COGS", "Operating expenses": "OPEX"}
choice = st.selectbox("Show bookings for", list(sections))
entries = load_entries(sections[choice], start, end)
st.caption(f"{len(entries)} bookings, total {fmt(entries['amount'].sum())}")
# pandas Styler formatting: same approach as the tables above, works in every Streamlit version.
st.dataframe(entries.style.format({"amount": "{:,.2f}"}), hide_index=True, width="stretch")
