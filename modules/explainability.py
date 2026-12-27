import pandas as pd


def explain_transaction_anomaly(row: pd.Series) -> str:
  cat = row["category"]
  amt = float(row["amount"])
  med = float(row.get("category_median", amt))
  ratio = float(row.get("ratio_to_median", 1.0))
  desc = row.get("description", "")

  return (
    f"**₹{amt:,.2f} in {cat}** ({desc or 'No description'}) is **{ratio:.1f}x** your typical "
    f"median spend of ₹{med:,.2f} in this category. Flagged as a statistical outlier for review."
  )


def build_executive_explanation(summary: dict, risk_result: dict, forecast_result: dict) -> list[str]:
  if not summary.get("has_any_data", False):
    return [
      "**Welcome to FundFlow:** Your dashboard starts clean at ₹0.00. Head to **Income & Expenses** to add your income and expenses, or set your Monthly Budget and Bank Minimum Balance in **Profile & Settings**."
    ]

  insights = []

  if summary["emergency_mode"]:
    insights.append(
      f"**Emergency Recovery Mode Active:** Your ₹{summary['total_balance']:,.2f} balance is short by "
      f"**₹{summary['shortfall']:,.2f}** to cover both your ₹{summary['min_balance_required']:,.2f} bank minimum "
      f"and ₹{summary['reserved_essentials']:,.2f} in upcoming essential bills."
    )
  else:
    insights.append(
      f"**Protected Balance Status:** After reserving ₹{summary['min_balance_required']:,.2f} for bank minimum "
      f"balance and ₹{summary['reserved_essentials']:,.2f} for essential upcoming bills, you have "
      f"**₹{summary['spendable_balance']:,.2f}** safely available to spend."
    )

  top_factor = risk_result["factors"][0]
  insights.append(
    f"**Financial Risk Score ({risk_result['risk_score']}/100 — {risk_result['risk_level']}):** "
    f"Top factor is *{top_factor['factor']}* ({top_factor['impact']})."
  )

  if forecast_result["median_daily_spend"] > 0:
    insights.append(
      f"**Runway Estimate:** At your median daily spend of ₹{forecast_result['median_daily_spend']:,.2f}/day, "
      f"your spendable balance will last approximately **{forecast_result['runway_days_median']} days**."
    )

  return insights