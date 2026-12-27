from datetime import datetime
import pandas as pd


def evaluate_purchase_decision(
  item_name: str,
  purchase_amount: float,
  summary: dict,
  goals_df: pd.DataFrame,
  extra_income: float = 0.0,
  expense_cut: float = 0.0,
) -> dict:
  """
  Simulates a planned student purchase + optional income/expense adjustments.
  Returns verdict ('Safe', 'Caution', 'Not Recommended'), post-purchase balances,
  goal delay impact, and actionable guidance.
  """
  item_name = str(item_name or "Planned Purchase").strip() or "Planned Purchase"
  adjusted_spendable = summary["spendable_balance"] + float(extra_income) + float(expense_cut)
  remaining_after = adjusted_spendable - float(purchase_amount)

  breaches_essentials_or_min = remaining_after < 0
  leaves_thin_buffer = 0 <= remaining_after < 1000

  # Calculate impact on highest-priority active goal
  goal_impact_text = "No active financial goals found."
  delay_months = 0.0

  if not goals_df.empty:
    # Pick highest priority incomplete goal
    priority_map = {"High": 1, "Medium": 2, "Low": 3}
    g_df = goals_df.copy()
    g_df["remaining"] = (g_df["target_amount"] - g_df["current_saved"]).clip(lower=0)
    incomplete = g_df[g_df["remaining"] > 0].copy()

    if not incomplete.empty:
      incomplete["p_rank"] = incomplete["priority"].map(priority_map).fillna(2)
      top_goal = incomplete.sort_values(["p_rank", "deadline"]).iloc[0]

      capacity = summary["monthly_savings"] + float(extra_income) + float(expense_cut)
      if capacity > 0:
        delay_months = round(float(purchase_amount) / capacity, 1)
        goal_impact_text = f"This equals about {delay_months} month(s) of savings for '{top_goal['title']}' (₹{top_goal['remaining']:,.0f} left)."
      else:
        goal_impact_text = f"You have no monthly surplus, so this would set back '{top_goal['title']}'."

  if summary["emergency_mode"] and (extra_income + expense_cut) <= summary["shortfall"]:
    verdict = "Not Recommended"
    color = "red"
    headline = "Blocked: Emergency Recovery Mode Is Active"
    reason = (
      f"You currently have an essential shortfall of ₹{summary['shortfall']:,.0f}. "
      "Making a discretionary purchase right now will dip into your bank minimum balance or unpaid essential bills."
    )
  elif breaches_essentials_or_min:
    verdict = "Not Recommended"
    color = "red"
    deficit = abs(remaining_after)
    headline = f"Over Budget by ₹{deficit:,.0f}"
    reason = (
      f"Even with simulated adjustments, ₹{purchase_amount:,.0f} exceeds your ₹{adjusted_spendable:,.0f} "
      f"spendable balance. You would fall ₹{deficit:,.0f} short of your reserved upcoming bills or bank minimum balance."
    )
  elif summary.get("budget_left") is not None and float(purchase_amount) > max(0.0, summary["budget_left"]):
    verdict = "Caution"
    color = "amber"
    headline = "Goes over your monthly budget"
    reason = (
      f"You have the cash, but only ₹{max(0.0, summary['budget_left']):,.0f} of this month's budget is left."
    )
  elif leaves_thin_buffer:
    verdict = "Caution"
    color = "amber"
    headline = f"Tight Fit — Leaves Only ₹{remaining_after:,.0f} Buffer"
    reason = (
      f"You can technically afford '{item_name}', and your ₹{summary['min_balance_required']:,.0f} bank minimum "
      f"plus ₹{summary['reserved_essentials']:,.0f} essential bills stay covered—but your free cushion drops to ₹{remaining_after:,.0f}."
    )
  else:
    verdict = "Safe"
    color = "green"
    headline = f"Affordable — ₹{remaining_after:,.0f} Spendable Balance Remains"
    reason = (
      f"'{item_name}' fits comfortably within your spendable balance while keeping your bank minimum balance "
      f"and all upcoming essential obligations 100% protected."
    )

  return {
    "item_name": item_name,
    "purchase_amount": round(float(purchase_amount), 2),
    "adjusted_spendable_before": round(adjusted_spendable, 2),
    "remaining_spendable_after": round(remaining_after, 2),
    "verdict": verdict,
    "color": color,
    "headline": headline,
    "reason": reason,
    "goal_impact_text": goal_impact_text,
    "delay_months": delay_months,
  }


def calculate_goal_metrics(goals_df: pd.DataFrame, monthly_savings_capacity: float, emergency_mode: bool) -> pd.DataFrame:
  """Enriches goals DataFrame with progress %, days left, required monthly savings, and feasibility advice."""
  if goals_df.empty:
    return pd.DataFrame()

  today = datetime.now().date()
  rows = []
  for _, g in goals_df.iterrows():
    target = float(g["target_amount"])
    saved = float(g["current_saved"])
    remaining = max(0.0, target - saved)
    progress_pct = min(100.0, round((saved / target) * 100, 1)) if target > 0 else 0.0

    due = datetime.strptime(str(g["deadline"])[:10], "%Y-%m-%d").date()
    days_left = max(1, (due - today).days)
    # Keep the fractional 30-day months until after division. Rounding the
    # duration first can make a goal's monthly target too low (for example,
    # 182 days becomes 6.1 months and ₹3,000 / 6.1 rounds down to ₹492).
    months_left = max(1.0, days_left / 30.0)
    required_monthly = round(remaining / months_left, 2)

    if remaining == 0:
      advice = "Goal Completed!"
    elif emergency_mode:
      advice = "Paused automatically until Emergency Recovery shortfall is resolved."
    elif monthly_savings_capacity >= required_monthly:
      advice = f"On Track — Save ₹{required_monthly:,.0f}/mo to hit deadline."
    else:
      gap = required_monthly - max(0.0, monthly_savings_capacity)
      advice = f"Needs ₹{required_monthly:,.0f}/mo (trim ₹{gap:,.0f}/mo discretionary spend or extend deadline)."

    rows.append({
      **g.to_dict(),
      "remaining": remaining,
      "progress_pct": progress_pct,
      "days_left": days_left,
      "required_monthly": required_monthly,
      "advice": advice,
    })

  return pd.DataFrame(rows)
