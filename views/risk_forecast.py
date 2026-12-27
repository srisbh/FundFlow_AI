import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from database.db_manager import get_transactions_df, get_upcoming_expenses_df, log_risk_analysis
from modules.financial_analysis import compute_financial_summary
from modules.risk_detection import detect_spending_anomalies, evaluate_financial_risk
from modules.expense_prediction import forecast_expenses_and_runway
from modules.explainability import explain_transaction_anomaly
from modules.ui_helpers import render_top_header_and_sidebar, kpi_card

user = render_top_header_and_sidebar()
uid = user["user_id"]

st.title("️ AI Financial Risk Detection & Runway Forecast")
st.caption("Live risk scoring, Scikit-learn Isolation Forest anomaly detection, and cash runway estimation driven strictly by your entries.")

tx_df = get_transactions_df(uid)
upcoming_df = get_upcoming_expenses_df(uid, include_paid=False)
budget = float(user.get("monthly_budget", 0.0))
min_bal = float(user.get("min_balance_required", 0.0))

summary = compute_financial_summary(
  tx_df, upcoming_df, min_balance_required=min_bal, monthly_budget=budget,
  opening_balance=float(user.get("opening_balance", 0.0)),
)
anomaly_res = detect_spending_anomalies(tx_df)
risk_res = evaluate_financial_risk(summary, anomaly_res, budget)
forecast_res = forecast_expenses_and_runway(tx_df, summary["spendable_balance"])

g_col, exp_col = st.columns([1, 1.4])

with g_col:
  fig_gauge = go.Figure(
    go.Indicator(
      mode="gauge+number",
      value=risk_res["risk_score"],
      title={"text": f"Risk Level: {risk_res['risk_level'].upper()}", "font": {"size": 20}},
      gauge={
        "axis": {"range": [0, 100]},
        "bar": {"color": "#0F172A"},
        "steps": [
          {"range": [0, 30], "color": "#DCFCE7"},
          {"range": [30, 60], "color": "#FEF3C7"},
          {"range": [60, 100], "color": "#FEE2E2"},
        ],
      },
    )
  )
  fig_gauge.update_layout(height=290, margin=dict(l=20, r=20, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)")
  st.plotly_chart(fig_gauge, width="stretch")

  if st.button(" Save Risk Snapshot", width="stretch"):
    factors_str = "; ".join([f["factor"] for f in risk_res["factors"]])
    log_risk_analysis(uid, risk_res["risk_score"], risk_res["risk_level"], factors_str)
    st.toast("Risk snapshot saved!")

with exp_col:
  st.subheader(" Explainable AI — Risk Breakdown")
  for f in risk_res["factors"]:
    border = {"High": "#EF4444", "Moderate": "#F59E0B", "Low": "#10B981"}.get(f["severity"], "#0D9488")
    st.markdown(
      f"""
      <div class="insight-box" style="border-left-color: {border};">
        <strong>{f['factor']}</strong> <span class="badge badge-{f['severity'].lower()}">{f['impact']}</span><br>
        {f['detail']}
      </div>
      """,
      unsafe_allow_html=True,
    )

st.divider()
st.subheader(" Spending Anomaly Detection")
st.caption(f"Engine Status: **{anomaly_res['model_used']}**")

anomalies_df = anomaly_res["anomalies_df"]
if anomalies_df.empty:
  st.info("No unusual spending spikes detected.")
else:
  for _, row in anomalies_df.iterrows():
    st.markdown(f'<div class="insight-box" style="border-left-color: #F59E0B;">️ {explain_transaction_anomaly(row)}</div>', unsafe_allow_html=True)

st.divider()
st.subheader(" Cash Runway & Future Spend Estimate")
r1, r2, r3 = st.columns(3)
with r1:
  st.markdown(
    kpi_card(
      "Cash Runway (Usual Pace)",
      f"{forecast_res['runway_days_median']} Days" if forecast_res["median_daily_spend"] > 0 else "—",
      f"Median daily spend: ₹{forecast_res['median_daily_spend']:,.2f}/day · Average: ₹{forecast_res['average_daily_spend']:,.2f}/day",
      accent="teal",
    ),
    unsafe_allow_html=True,
  )
with r2:
  st.markdown(
    kpi_card(
      "Conservative Runway (Heavy Pace)",
      f"{forecast_res['runway_days_conservative']} Days" if forecast_res["upper_quartile_daily_spend"] > 0 else "—",
      f"75th percentile daily spend: ₹{forecast_res['upper_quartile_daily_spend']:,.2f}/day",
      accent="amber",
    ),
    unsafe_allow_html=True,
  )
with r3:
  st.markdown(
    kpi_card(
      "Projected Next Month Spend",
      f"₹{forecast_res['predicted_next_month']:,.2f}",
      forecast_res["method_used"],
      accent="blue",
    ),
    unsafe_allow_html=True,
  )

st.markdown("<br>", unsafe_allow_html=True)
st.info(f"ℹ️ **Model Scope & Limitations:** {forecast_res['limitations']}")

hist_df = forecast_res["monthly_history"]
if not hist_df.empty:
  fig_line = px.line(hist_df, x="month", y="amount", markers=True, title="Your Monthly Expense Trajectory")
  fig_line.update_traces(line_color="#0F766E", line_width=3, marker_size=9)
  fig_line.update_layout(height=290, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
  st.plotly_chart(fig_line, width="stretch")