import streamlit as st
from database.db_manager import get_transactions_df, get_upcoming_expenses_df, get_goals_df
from modules.financial_analysis import compute_financial_summary, simulate_emergency_shock
from modules.decision_support import evaluate_purchase_decision
from modules.ui_helpers import render_top_header_and_sidebar, kpi_card

user = render_top_header_and_sidebar()
uid = user["user_id"]

st.title(" Smart Decision Support & Emergency Recovery")
st.caption("Simulate any planned purchase before spending, or test how an unexpected expense affects your protected reserves.")

tx_df = get_transactions_df(uid)
upcoming_df = get_upcoming_expenses_df(uid, include_paid=False)
goals_df = get_goals_df(uid)

min_bal = float(user.get("min_balance_required", 0.0))
budget = float(user.get("monthly_budget", 0.0))
summary = compute_financial_summary(
  tx_df, upcoming_df, min_balance_required=min_bal, monthly_budget=budget,
  opening_balance=float(user.get("opening_balance", 0.0)),
)

tab_buy, tab_emergency = st.tabs([" Before-You-Buy Simulator", " Emergency Recovery Mode"])

with tab_buy:
  col_in, col_out = st.columns([1, 1.25])
  with col_in:
    st.subheader("1. Planned Purchase Details")
    item_name = st.text_input("Item or Expense Name", placeholder="e.g., Study Chair, Concert Ticket")
    purchase_amt = st.number_input("Purchase Amount (₹)", min_value=0.01, step=1.0, format="%.2f", value=500.00)

    st.markdown("#### What-If Adjustments (Optional)")
    extra_inc = st.number_input("Extra Income / Gig Expected (₹)", min_value=0.0, step=1.0, format="%.2f", value=0.0)
    exp_cut = st.number_input("Discretionary Expense Cut (₹)", min_value=0.0, step=1.0, format="%.2f", value=0.0)

  with col_out:
    st.subheader("2. Decision Analysis")
    res = evaluate_purchase_decision(
      item_name=item_name,
      purchase_amount=purchase_amt,
      summary=summary,
      goals_df=goals_df,
      extra_income=extra_inc,
      expense_cut=exp_cut,
    )
    accent_map = {"green": "green", "amber": "amber", "red": "red"}
    st.markdown(
      kpi_card(
        f"Verdict: {res['verdict'].upper()}",
        res["headline"],
        f"Spendable Before: ₹{res['adjusted_spendable_before']:,.2f} → After: ₹{res['remaining_spendable_after']:,.2f}",
        accent=accent_map[res["color"]],
      ),
      unsafe_allow_html=True,
    )
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(f'<div class="insight-box"><strong>Why:</strong> {res["reason"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="insight-box"><strong> Goal Impact:</strong> {res["goal_impact_text"]}</div>', unsafe_allow_html=True)

with tab_emergency:
  st.subheader(" Emergency Shock & Recovery Calculator")
  st.write("Calculates exact shortfall after protecting your bank minimum balance and essential upcoming obligations.")

  ec1, ec2, ec3, ec4 = st.columns(4)
  em_bal = ec1.number_input("Current Balance (₹)", min_value=0.0, step=1.0, format="%.2f", value=float(max(0.0, summary["total_balance"])))
  em_shock = ec2.number_input("Emergency Expense (₹)", min_value=0.0, step=1.0, format="%.2f", value=1000.00)
  em_min = ec3.number_input("Bank Minimum Balance (₹)", min_value=0.0, step=1.0, format="%.2f", value=min_bal)
  em_ess = ec4.number_input("Essential Bills Due (₹)", min_value=0.0, step=1.0, format="%.2f", value=float(summary["reserved_essentials"]))

  shock_res = simulate_emergency_shock(em_bal, em_shock, em_min, em_ess)

  if shock_res["negative_position_warning"] > 0:
    st.warning(
      f"The scenario would exceed recorded cash by ₹{shock_res['negative_position_warning']:,.2f}. "
      "Cash after the shock is displayed as ₹0.00."
    )
  m1, m2, m3 = st.columns(3)
  with m1:
    st.markdown(kpi_card("Balance After Emergency", f"₹{shock_res['balance_after_shock']:,.2f}", "Before reserves", "blue"), unsafe_allow_html=True)
  with m2:
    st.markdown(kpi_card("Spendable Balance Left", f"₹{shock_res['spendable_after']:,.2f}", "Floored at ₹0.00", "teal" if shock_res["shortfall"] == 0 else "red"), unsafe_allow_html=True)
  with m3:
    st.markdown(
      kpi_card(
        "Essential Shortfall",
        f"₹{shock_res['shortfall']:,.2f}",
        "Goals Paused Automatically" if shock_res["goals_paused"] else "No Shortfall",
        "red" if shock_res["shortfall"] > 0 else "green",
      ),
      unsafe_allow_html=True,
    )

  st.markdown("<br>", unsafe_allow_html=True)
  st.markdown("#### ️ Recovery Action Plan")
  for opt in shock_res["recovery_options"]:
    st.markdown(f'<div class="insight-box">• {opt}</div>', unsafe_allow_html=True)