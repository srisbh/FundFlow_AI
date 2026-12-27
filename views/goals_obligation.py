import itertools
_card = itertools.count()
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from database.db_manager import (
  add_goal,
  update_goal_progress,
  delete_goal,
  get_goals_df,
  add_upcoming_expense,
  mark_upcoming_paid,
  delete_upcoming_expense,
  get_upcoming_expenses_df,
  get_transactions_df,
)
from modules.financial_analysis import compute_financial_summary
from modules.decision_support import calculate_goal_metrics
from modules.ui_helpers import render_top_header_and_sidebar

user = render_top_header_and_sidebar()
uid = user["user_id"]

st.title(" Savings Goals & Upcoming Obligations")
st.caption("Essential upcoming obligations are automatically reserved out of your True Spendable Balance.")

tx_df = get_transactions_df(uid)
upcoming_df = get_upcoming_expenses_df(uid, include_paid=False)
goals_df = get_goals_df(uid)

summary = compute_financial_summary(
  tx_df,
  upcoming_df,
  min_balance_required=float(user.get("min_balance_required", 0.0)),
  monthly_budget=float(user.get("monthly_budget", 0.0)),
  opening_balance=float(user.get("opening_balance", 0.0)),
)

col_goals, col_up = st.columns(2)

with col_goals:
  st.subheader(" Financial Savings Goals")
  with st.container(border=True, key=f"card{next(_card)}"):
    g_title = st.text_input("Goal Title", placeholder="e.g., New Laptop, Emergency Buffer")
    gc1, gc2 = st.columns(2)
    g_target = gc1.number_input("Target Amount (₹)", min_value=1.0, step=1.0, format="%.2f", value=5000.00)
    g_saved = gc2.number_input("Already Saved (₹)", min_value=0.0, step=1.0, format="%.2f", value=0.00)
    gc3, gc4 = st.columns(2)
    g_due = gc3.date_input("Target Deadline", value=datetime.now().date() + timedelta(days=90))
    g_prio = gc4.selectbox("Priority", ["High", "Medium", "Low"], index=1)

    if st.button("Create Savings Goal", type="primary", width="stretch"):
      if not g_title.strip():
        st.error("Please enter a goal title.")
      else:
        add_goal(uid, g_title, g_target, g_saved, g_due.strftime("%Y-%m-%d"), g_prio)
        st.toast("Goal created!")
        st.rerun()

  enriched_goals = calculate_goal_metrics(goals_df, summary["monthly_savings"], summary["emergency_mode"])
  if enriched_goals.empty:
    st.info("No savings goals yet. Create one above!")
  else:
    for _, g in enriched_goals.iterrows():
      left_amt = max(float(g["target_amount"]) - float(g["current_saved"]), 0.0)
      days = (pd.to_datetime(g["deadline"]) - pd.Timestamp.today()).days
      if left_amt > 0:
        st.caption(f"{g['title']}: save about ₹{float(g['required_monthly']):,.0f} a month." if days > 0 else f"{g['title']}: the deadline has passed.")
      with st.container(border=True, key=f"card{next(_card)}"):
        r1, r2 = st.columns([3, 1])
        r1.markdown(f"**{g['title']}** `{g['priority']}`")
        r2.markdown(f"**{g['progress_pct']}%**")
        st.progress(min(1.0, g["progress_pct"] / 100.0))
        st.caption(f"Saved: ₹{g['current_saved']:,.2f} / ₹{g['target_amount']:,.2f} • Due: {g['deadline']} ({g['days_left']} days)")
        st.markdown(f" *{g['advice']}*")

        dep_col, btn_add, btn_del = st.columns([1.4, 1.3, 0.9])
        add_amt = dep_col.number_input("Add (₹)", min_value=1.0, step=1.0, format="%.2f", value=100.00, key=f"in_g_{g['goal_id']}", label_visibility="collapsed")
        if btn_add.button(" Deposit", key=f"add_g_{g['goal_id']}", width="stretch"):
          new_val = min(float(g["target_amount"]), float(g["current_saved"]) + add_amt)
          update_goal_progress(uid, int(g["goal_id"]), new_val)
          st.toast("Progress updated!")
          st.rerun()
        if btn_del.button("️ Delete", key=f"del_g_{g['goal_id']}", width="stretch"):
          delete_goal(uid, int(g["goal_id"]))
          st.rerun()

with col_up:
  st.subheader(" Upcoming Financial Obligations")
  with st.container(border=True, key=f"card{next(_card)}"):
    u_title = st.text_input("Obligation Title", placeholder="e.g., Semester Exam Fee, Hostel Rent")
    uc1, uc2 = st.columns(2)
    u_cat_choice = uc1.selectbox("Category", ["Academics", "Hostel & Rent", "Subscriptions", "Transport", "Other"], key="up_cat")
    u_amt = uc2.number_input("Amount (₹)", min_value=1.0, step=1.0, format="%.2f", value=1000.00, key="up_amt")

    u_custom_cat = ""
    if u_cat_choice == "Other":
      u_custom_cat = st.text_input("Type Custom Category *", placeholder="e.g., Lab Fee, Insurance", key="up_cust_cat")

    uc3, uc4 = st.columns(2)
    u_due = uc3.date_input("Due Date", value=datetime.now().date() + timedelta(days=14), key="up_due")
    u_ess = uc4.checkbox("Essential (Reserve in Spendable Balance)", value=True, key="up_ess")

    if st.button("Add Upcoming Obligation", type="primary", width="stretch"):
      final_u_cat = u_custom_cat.strip() if u_cat_choice == "Other" else u_cat_choice
      if not u_title.strip() or not final_u_cat:
        st.error("Please enter both obligation title and category.")
      else:
        add_upcoming_expense(uid, u_title, final_u_cat, u_amt, u_due.strftime("%Y-%m-%d"), u_ess)
        st.toast("Upcoming obligation added!")
        st.rerun()

  if upcoming_df.empty:
    st.info("No unpaid upcoming obligations.")
  else:
    for _, u in upcoming_df.iterrows():
      with st.container(border=True, key=f"card{next(_card)}"):
        badge_txt = " Essential (Reserved)" if u["is_essential"] == 1 else "Optional"
        st.markdown(f"**{u['title']}** — **₹{u['amount']:,.2f}** `{badge_txt}`")
        st.caption(f"Category: {u['category']} • Due Date: {u['due_date']}")

        ub1, ub2 = st.columns([2, 1])
        if ub1.button(" Mark Paid & Log Expense", key=f"paid_{u['expense_id']}", width="stretch"):
          mark_upcoming_paid(uid, int(u["expense_id"]), log_as_transaction=True)
          st.toast("Marked paid and logged to Transactions!")
          st.rerun()
        if ub2.button("️ Remove", key=f"del_u_{u['expense_id']}", width="stretch"):
          delete_upcoming_expense(uid, int(u["expense_id"]))
          st.rerun()