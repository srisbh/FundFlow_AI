import calendar
from datetime import date
from html import escape
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from database.db_manager import get_transactions_df, get_upcoming_expenses_df
from modules.financial_analysis import compute_financial_summary
from modules.risk_detection import detect_spending_anomalies, evaluate_financial_risk
from modules.expense_prediction import forecast_expenses_and_runway
from modules.explainability import build_executive_explanation
from modules.ui_helpers import (
    render_top_header_and_sidebar,
    kpi_card,
    item_card,
    empty_state,
)

user = render_top_header_and_sidebar()
uid = user["user_id"]

tx_df = get_transactions_df(uid)
upcoming_df = get_upcoming_expenses_df(uid, include_paid=False)

summary = compute_financial_summary(
    tx_df,
    upcoming_df,
    min_balance_required=float(user.get("min_balance_required", 0.0)),
    monthly_budget=float(user.get("monthly_budget", 0.0)),
    opening_balance=float(user.get("opening_balance", 0.0)),
)
anomaly_res = detect_spending_anomalies(tx_df)
risk_res = evaluate_financial_risk(summary, anomaly_res, float(user.get("monthly_budget", 0.0)))
forecast_res = forecast_expenses_and_runway(tx_df, summary["spendable_balance"])

st.title(f"Hi {user.get('name', 'there').split()[0]}")

if summary["negative_position_warning"] > 0:
    st.warning(
        f"Recorded transactions exceed the opening balance by ₹{summary['negative_position_warning']:,.2f}. "
        "Cash balance is shown as ₹0.00; review unrecorded funds or expenses."
    )
if summary["emergency_mode"]:
    st.error(f"Emergency mode: you are ₹{summary['shortfall']:,.2f} short of your bank minimum plus essential bills.")

total = max(summary["total_balance"], 0.0)
spend = max(summary["spendable_balance"], 0.0)
bills = min(summary["reserved_essentials"], total)
minimum_funded = min(summary["min_balance_required"], max(0.0, total - bills))
scale = max(spend + bills + minimum_funded, 1)
parts = [("Free cash", spend, "#7CF5B5"), ("Held for bills", bills, "#FFC857"), ("Bank minimum funded", minimum_funded, "#A9BCFF")]
bar = "".join(f'<span style="width:{v / scale * 100:.1f}%;background:{c}"></span>' for _, v, c in parts)
legend = "".join(f'<span><i style="background:{c}"></i>{n} ₹{v:,.0f}</span>' for n, v, c in parts)
if summary["min_balance_required"] > 0:
    legend += f'<span>Bank minimum required ₹{summary["min_balance_required"]:,.0f}</span>'
today = date.today()
budget = float(user.get("monthly_budget") or 0)
left = budget - summary["monthly_expenses"] if budget > 0 else None
safe = spend if left is None else min(spend, max(0.0, left))
if left is None:
    note = "No monthly budget set"
else:
    limit = "your budget" if left < spend else "the money in your account"
    state = f"₹{left:,.0f} left" if left >= 0 else f"₹{-left:,.0f} over"
    note = f"Monthly budget ₹{float(user.get('monthly_budget', 0)):,.0f}: {state}. Limited by {limit}."
days_left = calendar.monthrange(today.year, today.month)[1] - today.day + 1
box_safe, box_budget = st.columns(2)
with box_safe:
    st.markdown(
        f'<div class="ff-hero ff-box"><div>You can safely spend now</div><div class="ff-amount">₹{safe:,.0f}</div>'
        f'<div>About ₹{safe / days_left:,.0f} a day for {days_left} days</div>'
        f'<div class="ff-bar">{bar}</div><div class="ff-legend">{legend}</div></div>',
        unsafe_allow_html=True,
    )
with box_budget:
    if left is None:
        st.info("Set a monthly budget under Quick Budget & Limits to see this.")
    else:
        spent = summary["monthly_expenses"]
        used = min(spent / budget * 100, 100)
        heading = "Budget left this month" if left >= 0 else "Over budget this month"
        st.markdown(
            f'<div class="ff-hero ff-box ff-alt"><div>{heading}</div><div class="ff-amount">₹{abs(left):,.0f}</div>'
            f'<div>Spent ₹{spent:,.0f} of your ₹{budget:,.0f} budget</div>'
            f'<div class="ff-bar"><span style="width:{used:.1f}%;background:#FFC857"></span></div>'
            f'<div class="ff-legend">{used:.0f}% of budget used</div></div>',
            unsafe_allow_html=True,
        )

q1, q2, q3 = st.columns(3)
if q1.button("Add income or expense", type="primary", width="stretch"):
    st.switch_page("views/transactions.py")
if q2.button("Check a purchase", width="stretch"):
    st.switch_page("views/decision_simulator.py")
if q3.button("Plan bills and goals", width="stretch"):
    st.switch_page("views/goals_obligation.py")

# 4 Metric Cards
c1, c2, c3, c4 = st.columns(4)
with c1:
    st.markdown(
        kpi_card("Monthly Income", f"₹{summary['monthly_income']:,.2f}", "Recorded this month", "green"),
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        kpi_card("Monthly Expenses", f"₹{summary['monthly_expenses']:,.2f}", "Recorded this month", "amber"),
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        kpi_card("Net Savings", f"₹{summary['monthly_savings']:,.2f}", f"Savings rate: {summary['savings_rate_pct']}%", "blue"),
        unsafe_allow_html=True,
    )
with c4:
    accent = {"Low": "green", "Moderate": "amber", "High": "red"}[risk_res["risk_level"]]
    runway = f"Money lasts about {forecast_res['runway_days_median']} days" if forecast_res["median_daily_spend"] > 0 else "Add expenses to see runway"
    st.markdown(kpi_card("Risk score", f"{risk_res['risk_score']}/100", runway, accent), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Analytics Charts
left_chart, right_chart = st.columns([1.5, 1])
with left_chart:
    st.subheader("Cash Flow Overview")
    trend_df = summary["monthly_trend"]
    if not trend_df.empty:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=trend_df["month"], y=trend_df["Income"], name="Income",
            mode="lines+markers", line=dict(color="#246BFD", width=3, shape="spline"),
            fill="tozeroy", fillcolor="rgba(36, 107, 253, 0.14)",
        ))
        fig.add_trace(go.Scatter(
            x=trend_df["month"], y=trend_df["Expense"], name="Expenses",
            mode="lines+markers", line=dict(color="#F97316", width=3, shape="spline"),
            fill="tozeroy", fillcolor="rgba(249, 115, 22, 0.08)",
        ))
        fig.update_layout(
            height=300, margin=dict(l=10, r=10, t=15, b=10),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            yaxis=dict(gridcolor="rgba(148,163,184,0.16)"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig, width="stretch")
    else:
        st.markdown(empty_state("No cash flow data yet", "Add income and expenses to visualize your monthly trend."), unsafe_allow_html=True)

with right_chart:
    st.subheader("Spending Breakdown")
    cat_df = summary["category_breakdown"]
    if not cat_df.empty:
        fig_pie = px.pie(
            cat_df, names="category", values="amount", hole=0.6,
            color_discrete_sequence=["#246BFD", "#65A0FF", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"],
        )
        fig_pie.update_traces(textposition="inside", textinfo="percent+label")
        fig_pie.update_layout(height=300, margin=dict(l=10, r=10, t=15, b=10), showlegend=False, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_pie, width="stretch")
    else:
        st.markdown(empty_state("No expenses logged", "Your category breakdown will appear here."), unsafe_allow_html=True)

st.subheader("AI Financial Insights")
for insight in build_executive_explanation(summary, risk_res, forecast_res):
    st.markdown(item_card(insight, "#246BFD"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)
col_recent, col_due = st.columns([1.3, 1])

with col_recent:
    st.subheader("Recent Transactions")
    if not tx_df.empty:
        disp = tx_df[["date", "type", "category", "amount", "description"]].head(6).copy()
        disp["date"] = disp["date"].dt.strftime("%Y-%m-%d")
        disp["amount"] = disp.apply(
            lambda r: f"+₹{r['amount']:,.2f}" if r["type"] == "Income" else f"-₹{r['amount']:,.2f}", axis=1
        )
        st.dataframe(disp, width="stretch", hide_index=True)
    else:
        st.markdown(empty_state("No transactions recorded", "Open Income & Expenses to add your first entry."), unsafe_allow_html=True)

with col_due:
    st.subheader("Upcoming Obligations")
    if not upcoming_df.empty:
        for _, row in upcoming_df.head(4).iterrows():
            tag = "Essential" if row["is_essential"] == 1 else "Optional"
            border = "#EF4444" if row["is_essential"] == 1 else "#65A0FF"
            st.markdown(
                item_card(
                    f"<strong>{escape(str(row['title']))}</strong> — ₹{row['amount']:,.2f}<br>"
                    f"<small>Due: {row['due_date']} · {escape(str(row['category']))} · {tag}</small>",
                    border,
                ),
                unsafe_allow_html=True,
            )
    else:
        st.markdown(empty_state("No upcoming obligations", "Track exam fees and bills under Goals & Obligations."), unsafe_allow_html=True)
