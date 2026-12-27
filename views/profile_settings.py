import itertools
_card = itertools.count()
from datetime import datetime, timedelta
import streamlit as st
from database.db_manager import update_user_profile, add_transaction, add_goal, add_upcoming_expense
from modules.ui_helpers import render_top_header_and_sidebar

user = render_top_header_and_sidebar()
uid = user["user_id"]

st.title(" Profile & Account Settings")
st.caption("Manage your personal profile, monthly budget, and bank minimum balance.")

COUNTRY_CODES = [
  "+91 (India)",
  "+1 (USA / Canada)",
  "+44 (UK)",
  "+61 (Australia)",
  "+971 (UAE)",
  "+65 (Singapore)",
  "+49 (Germany)",
]

existing_phone = user.get("phone", "")
default_cc_idx = 0
local_num = existing_phone
for idx, cc in enumerate(COUNTRY_CODES):
  prefix = cc.split(" ")[0]
  if existing_phone.startswith(prefix):
    default_cc_idx = idx
    local_num = existing_phone[len(prefix):].strip()
    break

col_p, col_demo = st.columns([1.4, 1])

with col_p:
  with st.container(border=True, key=f"card{next(_card)}"):
    st.subheader("Personal & Financial Limits")
    p_name = st.text_input("Full Name *", value=user.get("name", ""))
    st.text_input("Email Address (Login ID)", value=user.get("email", ""), disabled=True)

    cc1, cc2 = st.columns([1.2, 2])
    p_cc = cc1.selectbox("Country Code", COUNTRY_CODES, index=default_cc_idx)
    p_phone_num = cc2.text_input("Phone Number (Optional)", value=local_num, placeholder="e.g., 9876543210")

    p_college = st.text_input("College / University", value=user.get("college", ""))

    c1, c2, c3 = st.columns(3)
    p_budget = c1.number_input(
      "Monthly Budget (₹)", key=f"p_monthly_budget_{user.get('monthly_budget', 0)}", min_value=0.0, step=1.0, format="%.2f", value=float(user.get("monthly_budget", 0.0))
    )
    p_min = c2.number_input(
      "Bank Minimum Balance (₹)", key=f"p_min_balance_required_{user.get('min_balance_required', 0)}", min_value=0.0, step=1.0, format="%.2f", value=float(user.get("min_balance_required", 0.0))
    )
    p_opening = c3.number_input(
      "Opening Bank Balance (₹)", key=f"p_opening_balance_{user.get('opening_balance', 0)}",
      min_value=0.0, step=1.0, format="%.2f", value=float(user.get("opening_balance", 0.0)),
      help="Starting cash before the transactions you record. This is separate from your monthly budget.",
    )

    if st.button("Save Profile & Settings", type="primary", width="stretch"):
      if not p_name.strip():
        st.error("Full Name cannot be empty.")
      else:
        prefix = p_cc.split(" ")[0]
        full_phone = f"{prefix} {p_phone_num.strip()}" if p_phone_num.strip() else ""
        update_user_profile(uid, p_name, full_phone, p_college, p_budget, p_min, p_opening)
        st.toast("Profile updated successfully!")
        st.rerun()

with col_demo:
  with st.container(border=True, key=f"card{next(_card)}"):
    st.subheader(" Sample Data Helper")
    st.write(
      "New accounts start clean with ₹0.00. Click below only if you want to load sample student entries into your account:"
    )
    if st.button(" Add Sample Student Entries", width="stretch"):
      today = datetime.now().date()
      add_transaction(uid, today.strftime("%Y-%m-%d"), "Income", "Allowance", 8000.00, "Monthly allowance", True)
      add_transaction(uid, today.strftime("%Y-%m-%d"), "Expense", "Hostel & Rent", 3000.00, "Monthly hostel fee", True)
      add_transaction(uid, today.strftime("%Y-%m-%d"), "Expense", "Food & Dining", 450.50, "Canteen & groceries", False)
      add_upcoming_expense(uid, "Semester Exam Fee", "Academics", 1200.00, (today + timedelta(days=12)).strftime("%Y-%m-%d"), True)
      add_goal(uid, "Emergency Buffer", 5000.00, 1000.00, (today + timedelta(days=90)).strftime("%Y-%m-%d"), "High")
      st.toast("Sample entries added!")
      st.rerun()

from database.db_manager import get_user
from modules.ui_helpers import delete_account_dialog

st.divider()
st.subheader("Delete account")
st.caption("This permanently erases your account and all its data.")
if st.button("Delete my account", key="profile_delete"):
    delete_account_dialog(get_user(st.session_state["user_id"]))
