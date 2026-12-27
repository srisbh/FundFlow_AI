from datetime import datetime
import pandas as pd


def compute_financial_summary(
  transactions_df: pd.DataFrame,
  upcoming_df: pd.DataFrame,
  min_balance_required: float = 0.0,
  monthly_budget: float = 0.0,
  opening_balance: float = 0.0,
) -> dict:
  today = pd.Timestamp(datetime.now().date())
  curr_year, curr_month = today.year, today.month
  opening_balance = max(0.0, float(opening_balance or 0.0))
  min_balance_required = max(0.0, float(min_balance_required or 0.0))
  monthly_budget = max(0.0, float(monthly_budget or 0.0))

  if transactions_df.empty:
    df = pd.DataFrame(columns=["date", "type", "amount", "category", "is_recurring"])
  else:
    df = transactions_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    if "deleted_at" in df.columns:
      df = df[df["deleted_at"].isna()]
    df = df[df["date"] < today + pd.Timedelta(days=1)]

  total_income = float(df.loc[df["type"] == "Income", "amount"].sum()) if not df.empty else 0.0
  total_expenses = float(df.loc[df["type"] == "Expense", "amount"].sum()) if not df.empty else 0.0
  curr_mask = (df["date"].dt.year == curr_year) & (df["date"].dt.month == curr_month) if not df.empty else pd.Series(dtype=bool)
  curr_df = df[curr_mask] if not df.empty else df
  monthly_income = float(curr_df.loc[curr_df["type"] == "Income", "amount"].sum()) if not curr_df.empty else 0.0
  monthly_expenses = float(curr_df.loc[curr_df["type"] == "Expense", "amount"].sum()) if not curr_df.empty else 0.0
  recurring_expenses = float(curr_df.loc[(curr_df["type"] == "Expense") & (curr_df["is_recurring"] == 1), "amount"].sum()) if not curr_df.empty and "is_recurring" in curr_df.columns else 0.0

  exp_source = curr_df[curr_df["type"] == "Expense"] if not curr_df.empty else curr_df
  if exp_source.empty and not df.empty:
    exp_source = df[df["type"] == "Expense"]
  if exp_source.empty:
    category_breakdown = pd.DataFrame(columns=["category", "amount", "share_pct"])
  else:
    category_breakdown = exp_source.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
    cat_sum = float(category_breakdown["amount"].sum())
    category_breakdown["share_pct"] = (category_breakdown["amount"] / cat_sum * 100).round(1) if cat_sum > 0 else 0.0

  if df.empty:
    monthly_trend = pd.DataFrame(columns=["month", "Income", "Expense", "Net_Savings"])
  else:
    df["month"] = df["date"].dt.to_period("M").astype(str)
    piv = df.pivot_table(index="month", columns="type", values="amount", aggfunc="sum", fill_value=0.0).reset_index()
    for col in ["Income", "Expense"]:
      if col not in piv.columns:
        piv[col] = 0.0
    piv["Net_Savings"] = piv["Income"] - piv["Expense"]
    monthly_trend = piv.sort_values("month")

  recorded_net_position = opening_balance + total_income - total_expenses
  negative_position_warning = max(0.0, -recorded_net_position)
  current_balance = max(0.0, recorded_net_position)
  monthly_savings = monthly_income - monthly_expenses
  savings_rate_pct = round((monthly_savings / monthly_income) * 100, 1) if monthly_income > 0 else 0.0
  budget_used_pct = round((monthly_expenses / monthly_budget) * 100, 1) if monthly_budget > 0 else 0.0

  if upcoming_df.empty:
    reserved_essentials = optional_upcoming = total_upcoming = 0.0
  else:
    unpaid = upcoming_df[upcoming_df["is_paid"] == 0]
    reserved_essentials = float(unpaid.loc[unpaid["is_essential"] == 1, "amount"].sum())
    optional_upcoming = float(unpaid.loc[unpaid["is_essential"] == 0, "amount"].sum())
    total_upcoming = reserved_essentials + optional_upcoming

  protected_total = min_balance_required + reserved_essentials
  spendable_balance = max(0.0, current_balance - protected_total)
  shortfall = max(0.0, protected_total - current_balance)
  has_any_data = (not df.empty) or (not upcoming_df.empty) or min_balance_required > 0 or monthly_budget > 0 or opening_balance > 0
  emergency_mode = has_any_data and shortfall > 0

  if not has_any_data:
    health_status = "Ready — Add your income, expenses, or budget to begin"
  elif emergency_mode:
    health_status = "Critical — Emergency Recovery Active"
  elif spendable_balance < 1000 or (monthly_income > 0 and savings_rate_pct < 10):
    health_status = "Tight — Watch Discretionary Spend"
  else:
    health_status = "Healthy — Minimum Balance Protected"

  budget_left = monthly_budget - monthly_expenses if monthly_budget > 0 else None
  safe_to_spend = spendable_balance if budget_left is None else min(spendable_balance, max(0.0, budget_left))

  return {
    "budget_left": budget_left, "safe_to_spend": safe_to_spend, "has_any_data": has_any_data,
    "opening_balance": round(opening_balance, 2), "total_income": round(total_income, 2),
    "total_expenses": round(total_expenses, 2), "recorded_net_position": round(recorded_net_position, 2),
    "negative_position_warning": round(negative_position_warning, 2), "total_balance": round(current_balance, 2),
    "monthly_income": round(monthly_income, 2), "monthly_expenses": round(monthly_expenses, 2),
    "monthly_savings": round(monthly_savings, 2), "savings_rate_pct": savings_rate_pct,
    "budget_used_pct": budget_used_pct, "recurring_expenses": round(recurring_expenses, 2),
    "min_balance_required": round(min_balance_required, 2), "reserved_essentials": round(reserved_essentials, 2),
    "optional_upcoming": round(optional_upcoming, 2), "total_upcoming": round(total_upcoming, 2),
    "protected_total": round(protected_total, 2), "spendable_balance": round(spendable_balance, 2),
    "shortfall": round(shortfall, 2), "emergency_mode": emergency_mode, "health_status": health_status,
    "category_breakdown": category_breakdown, "monthly_trend": monthly_trend,
  }


def simulate_emergency_shock(current_balance: float, emergency_expense: float, min_balance_required: float,
                             reserved_essentials: float, bank_penalty_fee: float = 250.0) -> dict:
  recorded_net_after_shock = float(current_balance) - float(emergency_expense)
  balance_after_shock = max(0.0, recorded_net_after_shock)
  negative_position_warning = max(0.0, -recorded_net_after_shock)
  protected_total = max(0.0, float(min_balance_required)) + max(0.0, float(reserved_essentials))
  spendable_after = max(0.0, balance_after_shock - protected_total)
  shortfall = max(0.0, protected_total - balance_after_shock)
  below_bank_min = balance_after_shock < float(min_balance_required)
  if shortfall > 0:
    recovery_options = [
      f"Pause non-urgent savings goal contributions until the ₹{shortfall:,.2f} shortfall is addressed.",
      f"Review discretionary spending and look for up to ₹{min(shortfall, 1500.0):,.2f} in reductions.",
      f"Consider realistic one-off work such as tutoring or a campus gig; do not count income until received.",
      f"Check your bank's actual minimum-balance policy before considering any breach (illustrative fee: ₹{bank_penalty_fee:,.2f}).",
    ]
  else:
    recovery_options = [
      f"Your buffer absorbs this ₹{emergency_expense:,.2f} shock with ₹{spendable_after:,.2f} spendable balance remaining.",
      "Keep discretionary spending low for the next 7 days to rebuild your cushion.",
    ]
  return {
    "recorded_net_after_shock": round(recorded_net_after_shock, 2),
    "negative_position_warning": round(negative_position_warning, 2),
    "balance_after_shock": round(balance_after_shock, 2), "spendable_after": round(spendable_after, 2),
    "shortfall": round(shortfall, 2), "below_bank_min": below_bank_min,
    "goals_paused": shortfall > 0, "bank_penalty_fee": bank_penalty_fee, "recovery_options": recovery_options,
  }
