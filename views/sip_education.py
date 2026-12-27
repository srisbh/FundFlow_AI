import pandas as pd
import streamlit as st
from database.db_manager import get_user, get_transactions_df, get_upcoming_expenses_df
from modules.financial_analysis import compute_financial_summary
from modules.ui_helpers import render_top_header_and_sidebar

render_top_header_and_sidebar()
uid = st.session_state["user_id"]
user = get_user(uid)
s = compute_financial_summary(get_transactions_df(uid), get_upcoming_expenses_df(uid),
                              float(user.get("min_balance_required") or 0), float(user.get("monthly_budget") or 0),
                              float(user.get("opening_balance") or 0))

st.title("SIP Learning & Simulator")
st.caption("For education only. These are illustrations, not investment advice or promised returns.")


def future_value(monthly: float, years: int, rate: float) -> float:
    """Value of a monthly SIP, paid at the start of each month."""
    n, r = years * 12, rate / 1200
    return monthly * n if r == 0 else monthly * ((1 + r) ** n - 1) / r * (1 + r)


c1, c2, c3 = st.columns(3)
amount = c1.number_input("Monthly amount (₹)", min_value=100.0, value=500.0, step=100.0)
years = c2.slider("Duration (years)", 1, 15, 3)
rate = c3.slider("Assumed yearly return (%)", -10, 15, 8)

if s["emergency_mode"]:
    st.error("Cover your bank minimum and essential bills before investing.")
elif amount > max(s["monthly_savings"], 0):
    st.warning(f"₹{amount:,.0f} is more than this month's savings (₹{max(s['monthly_savings'], 0):,.0f}). Never borrow to invest.")
else:
    st.success("This amount fits within this month's savings. Keep an emergency cushion first.")

invested = amount * years * 12
value = future_value(amount, years, rate)
m1, m2, m3 = st.columns(3)
m1.metric("You put in", f"₹{invested:,.0f}")
m2.metric("Illustrative value", f"₹{value:,.0f}")
m3.metric("Gain or loss", f"₹{value - invested:,.0f}")

st.subheader("Compare durations")
rows = [{"Years": y, "Invested": amount * y * 12, "If -5% a year": round(future_value(amount, y, -5)),
         f"If {rate}% a year": round(future_value(amount, y, rate))} for y in (1, 3, 5, 10)]
table = pd.DataFrame(rows)
st.dataframe(table, width="stretch", hide_index=True)
st.line_chart(table.set_index("Years"))

st.subheader("Types of mutual funds")
st.dataframe(pd.DataFrame([
    ("Liquid", "Low, not zero", "Days to months", "Short-term money"),
    ("Short-duration debt", "Low to moderate", "1 to 3 years", "Nearer goals"),
    ("Hybrid", "Moderate", "3 years or more", "Mix of debt and shares"),
    ("Large-cap index", "High", "5 years or more", "Large companies"),
    ("Flexi-cap or small-cap", "High to very high", "7 years or more", "Large price swings"),
], columns=["Fund type", "Risk", "Typical horizon", "What it suits"]), width="stretch", hide_index=True)
st.info("Returns are not guaranteed and you can lose money. Investing needs KYC, and under-18s need a guardian.")
st.markdown("Learn more: [AMFI](https://www.amfiindia.com) · [SEBI investor education](https://investor.sebi.gov.in)")
