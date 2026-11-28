"""Step 5: Streamlit P&L app on top of the PNL_MONTHLY view.

Run:  streamlit run app.py
"""

import pandas as pd
import snowflake.connector
import streamlit as st

st.set_page_config(page_title="P&L", layout="wide")


@st.cache_resource  # one connection per app process, reused across reruns
def get_connection():
    return snowflake.connector.connect(connection_name="learn")


@st.cache_data(ttl=600)  # cache query results for 10 minutes
def load_pnl() -> pd.DataFrame:
    sql = "SELECT * FROM PNL_MONTHLY ORDER BY month"
    df = get_connection().cursor().execute(sql).fetch_pandas_all()
    df.columns = df.columns.str.lower()  # Snowflake returns UPPER CASE names
    df["month"] = pd.to_datetime(df["month"])
    num_cols = df.columns.drop("month")
    df[num_cols] = df[num_cols].astype(float)  # NUMBER(x,2) may arrive as Decimal
    return df


def fmt(x: float) -> str:
    return f"{x:,.0f}"


st.title("Profit & Loss")

df = load_pnl()
if df.empty:
    st.warning("PNL_MONTHLY is empty. Load sample data with: python -m pnl.seed")
    st.stop()

# --- Filter: month range -----------------------------------------------------
labels = df["month"].dt.strftime("%Y-%m").tolist()
start, end = st.select_slider("Months", options=labels, value=(labels[0], labels[-1]))
sel = df[df["month"].between(pd.Timestamp(start), pd.Timestamp(end))]

# --- Headline figures -------------------------------------------------------
revenue, gross, net = sel["revenue"].sum(), sel["gross_profit"].sum(), sel["net_income"].sum()
c1, c2, c3 = st.columns(3)
c1.metric("Revenue", fmt(revenue))
c2.metric("Gross profit", fmt(gross), f"{gross / revenue:.1%} margin")
c3.metric("Net income", fmt(net), f"{net / revenue:.1%} margin")

# --- Chart ------------------------------------------------------------------
st.subheader("Monthly trend")
chart = sel.set_index("month")[["revenue", "gross_profit", "net_income"]]
st.line_chart(chart)

st.subheader("Net income, year to date")
st.area_chart(sel.set_index("month")["net_income_ytd"])

# --- P&L statement: lines as rows, months as columns ------------------------
st.subheader("P&L statement")
lines = {
    "revenue": "Revenue",
    "cogs": "Cost of goods sold",
    "gross_profit": "Gross profit",
    "opex": "Operating expenses",
    "net_income": "Net income",
}
statement = sel.set_index(sel["month"].dt.strftime("%Y-%m"))[list(lines)].T
statement.index = list(lines.values())
statement.columns.name = None  # drop the leftover "month" header label
statement["Total"] = statement.sum(axis=1)
st.dataframe(statement.style.format("{:,.0f}"), width="stretch")
