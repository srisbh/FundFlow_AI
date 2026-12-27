import itertools
_card = itertools.count()
from html import escape
from datetime import datetime
import streamlit as st
from database.db_manager import (
  add_transaction,
  update_transaction,
  soft_delete_transaction,
  restore_transaction,
  permanently_delete_transaction,
  get_transactions_df,
  get_deleted_transactions_df,
)
from modules.risk_detection import detect_spending_anomalies
from modules.ui_helpers import render_top_header_and_sidebar

user = render_top_header_and_sidebar()
uid = user["user_id"]

st.title(" Income & Expense Management")
st.caption("Type any exact decimal amount (e.g., 111.11 or 146.45), use + / - by 1, add custom categories, or recover deleted entries from the 30-day Recycle Bin.")

BASE_CATEGORIES = [
  "Food & Dining",
  "Hostel & Rent",
  "Academics",
  "Transport",
  "Shopping",
  "Entertainment",
  "Subscriptions",
  "Allowance",
  "Scholarship",
  "Freelance",
  "Other",
]

# 1. ADD NEW TRANSACTION (No rigid form lock so 'Other' category input appears immediately!)
with st.container(border=True, key=f"card{next(_card)}"):
  st.subheader(" Add Income or Expense")
  c1, c2, c3, c4 = st.columns([1, 1, 1.3, 1.2])
  t_date = c1.date_input("Date", value=datetime.now().date(), key="add_date")
  t_type = c2.selectbox("Type", ["Expense", "Income"], key="add_type")
  t_cat_choice = c3.selectbox("Category", BASE_CATEGORIES, key="add_cat_choice")
  t_amt = c4.number_input("Amount (₹)", min_value=0.01, step=1.0, format="%.2f", value=100.00, key="add_amt")

  custom_cat = ""
  if t_cat_choice == "Other":
    custom_cat = st.text_input("Type Custom Category Name *", placeholder="e.g., Lab Equipment, Bike Fuel, Club Fee", key="add_custom_cat")

  c5, c6 = st.columns([3, 1])
  t_desc = c5.text_input("Notes / Description", placeholder="e.g., Canteen lunch, Freelance payout...", key="add_desc")
  t_rec = c6.checkbox("Recurring Monthly?", key="add_rec")

  if st.button("Save Transaction", type="primary", width="stretch"):
    final_category = custom_cat.strip() if t_cat_choice == "Other" else t_cat_choice
    if not final_category:
      st.error("Please type a custom category name when 'Other' is selected.")
    elif t_amt <= 0:
      st.error("Amount must be greater than ₹0.00.")
    else:
      add_transaction(
        user_id=uid,
        date=t_date.strftime("%Y-%m-%d"),
        t_type=t_type,
        category=final_category,
        amount=t_amt,
        description=t_desc or final_category,
        is_recurring=t_rec,
      )
      st.toast(f"Saved {t_type}: ₹{t_amt:,.2f} ({final_category})")
      st.rerun()

st.divider()

# 2. ACTIVE TRANSACTIONS LEDGER
tx_df = get_transactions_df(uid)
deleted_df = get_deleted_transactions_df(uid)

tab_active, tab_bin = st.tabs([f" Active Transactions ({len(tx_df)})", f"️ 30-Day Recycle Bin ({len(deleted_df)})"])

with tab_active:
  if tx_df.empty:
    st.info("No active transactions yet. Add your first income or expense above!")
  else:
    anomaly_res = detect_spending_anomalies(tx_df)
    flagged_ids = set(anomaly_res["anomalies_df"]["transaction_id"].tolist()) if not anomaly_res["anomalies_df"].empty else set()

    f1, f2, f3 = st.columns([1, 1, 2])
    type_filter = f1.selectbox("Filter Type", ["All", "Expense", "Income"])
    cat_filter = f2.selectbox("Filter Category", ["All"] + sorted(tx_df["category"].unique().tolist()))
    search_q = f3.text_input("Search Notes", placeholder="Search description...")

    filtered = tx_df.copy()
    if type_filter != "All":
      filtered = filtered[filtered["type"] == type_filter]
    if cat_filter != "All":
      filtered = filtered[filtered["category"] == cat_filter]
    if search_q.strip():
      filtered = filtered[filtered["description"].str.contains(search_q.strip(), case=False, na=False)]

    disp = filtered.copy()
    disp["Date"] = disp["date"].dt.strftime("%Y-%m-%d")
    disp["Amount (₹)"] = disp["amount"].map(lambda x: f"{x:,.2f}")
    disp["Recurring"] = disp["is_recurring"].map({1: "Yes", 0: "No"})
    disp["AI Status"] = disp["transaction_id"].apply(lambda tid: "️ Unusual Spend" if tid in flagged_ids else "Normal")

    st.dataframe(
      disp[["transaction_id", "Date", "type", "category", "Amount (₹)", "description", "Recurring", "AI Status"]],
      width="stretch",
      hide_index=True,
    )

    # Edit or Move to Recycle Bin
    st.subheader("️ Edit or Delete Transaction")
    tx_options = {
      f"#{r['transaction_id']} | {r['date'].strftime('%Y-%m-%d')} | {r['type']} | {r['category']} | ₹{r['amount']:,.2f} ({r['description']})": r
      for _, r in filtered.iterrows()
    }
    if tx_options:
      sel_label = st.selectbox("Select Transaction", list(tx_options.keys()))
      sel_row = tx_options[sel_label]

      ec1, ec2, ec3, ec4 = st.columns([1, 1, 1.3, 1.2])
      new_date = ec1.date_input("Date", value=sel_row["date"].date(), key=f"ed_dt_{sel_row['transaction_id']}")
      new_type = ec2.selectbox("Type", ["Expense", "Income"], index=0 if sel_row["type"] == "Expense" else 1, key=f"ed_tp_{sel_row['transaction_id']}")

      existing_cat = sel_row["category"]
      cat_options = BASE_CATEGORIES if existing_cat in BASE_CATEGORIES else [existing_cat] + BASE_CATEGORIES
      new_cat_choice = ec3.selectbox("Category", cat_options, index=cat_options.index(existing_cat), key=f"ed_ct_{sel_row['transaction_id']}")
      new_amt = ec4.number_input("Amount (₹)", min_value=0.01, step=1.0, format="%.2f", value=float(sel_row["amount"]), key=f"ed_am_{sel_row['transaction_id']}")

      new_custom_cat = ""
      if new_cat_choice == "Other":
        new_custom_cat = st.text_input("Custom Category Name *", key=f"ed_cust_{sel_row['transaction_id']}")

      ec5, ec6 = st.columns([3, 1])
      new_desc = ec5.text_input("Description", value=sel_row["description"] or "", key=f"ed_ds_{sel_row['transaction_id']}")
      new_rec = ec6.checkbox("Recurring?", value=bool(sel_row["is_recurring"]), key=f"ed_rc_{sel_row['transaction_id']}")

      b_upd, b_del = st.columns([3, 1])
      if b_upd.button("Save Changes", type="primary", width="stretch"):
        final_ed_cat = new_custom_cat.strip() if new_cat_choice == "Other" else new_cat_choice
        if not final_ed_cat:
          st.error("Please enter a custom category name.")
        else:
          update_transaction(
            uid, int(sel_row["transaction_id"]), new_date.strftime("%Y-%m-%d"), new_type, final_ed_cat, new_amt, new_desc, new_rec
          )
          st.toast("Transaction updated!")
          st.rerun()

      if b_del.button("️ Move to Recycle Bin", width="stretch"):
        soft_delete_transaction(uid, int(sel_row["transaction_id"]))
        st.toast("Moved to 30-Day Recycle Bin.")
        st.rerun()

# 3. 30-DAY RECYCLE BIN
with tab_bin:
  st.caption("Deleted transactions stay here for **30 days** so you can recover mistakes, then are permanently erased automatically.")
  if deleted_df.empty:
    st.success("Recycle Bin is empty.")
  else:
    for _, drow in deleted_df.iterrows():
      with st.container(border=True, key=f"card{next(_card)}"):
        c_info, c_res, c_perm = st.columns([3, 1, 1])
        c_info.markdown(
          f"**#{drow['transaction_id']} • {escape(str(drow['category']))}** — ₹{drow['amount']:,.2f} ({drow['type']})<br>"
          f"<small>Date: {drow['date']} • Notes: {escape(str(drow['description']))} • Deleted on: {drow['deleted_at']}</small>",
          unsafe_allow_html=True,
        )
        if c_res.button("️ Restore", key=f"rest_{drow['transaction_id']}", width="stretch"):
          restore_transaction(uid, int(drow["transaction_id"]))
          st.toast("Transaction restored!")
          st.rerun()
        if c_perm.button(" Delete Forever", key=f"perm_{drow['transaction_id']}", width="stretch"):
          permanently_delete_transaction(uid, int(drow["transaction_id"]))
          st.toast("Permanently deleted.")
          st.rerun()