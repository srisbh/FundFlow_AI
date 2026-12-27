import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_spending_anomalies(transactions_df: pd.DataFrame, min_samples: int = 8) -> dict:
  if transactions_df.empty:
    return {"anomalies_df": pd.DataFrame(), "model_used": "Awaiting expense records", "sample_count": 0}

  exp_df = transactions_df[transactions_df["type"] == "Expense"].copy()
  sample_count = len(exp_df)

  if sample_count == 0:
    return {"anomalies_df": pd.DataFrame(), "model_used": "Awaiting expense records", "sample_count": 0}

  cat_medians = exp_df.groupby("category")["amount"].transform("median")
  exp_df["category_median"] = cat_medians
  exp_df["ratio_to_median"] = (exp_df["amount"] / exp_df["category_median"].replace(0, 1)).round(2)

  if sample_count >= min_samples:
    features = np.column_stack([exp_df["amount"].values, exp_df["ratio_to_median"].values])
    iso = IsolationForest(n_estimators=100, contamination=0.12, random_state=42)
    preds = iso.fit_predict(features)
    scores = iso.decision_function(features)

    exp_df["is_anomaly"] = (preds == -1) & (exp_df["ratio_to_median"] >= 1.5)
    exp_df["anomaly_score"] = (-scores).round(3)
    model_used = f"Scikit-learn IsolationForest ({sample_count} user expense records)"
  else:
    exp_df["is_anomaly"] = exp_df["ratio_to_median"] >= 2.2
    exp_df["anomaly_score"] = exp_df["ratio_to_median"]
    model_used = f"Statistical Ratio Baseline ({sample_count}/{min_samples} expenses logged)"

  anomalies_df = exp_df[exp_df["is_anomaly"]].sort_values("date", ascending=False).copy()
  return {
    "anomalies_df": anomalies_df,
    "all_expenses_flagged": exp_df,
    "model_used": model_used,
    "sample_count": sample_count,
  }


def evaluate_financial_risk(summary: dict, anomaly_result: dict, monthly_budget: float) -> dict:
  if not summary.get("has_any_data", False):
    return {
      "risk_score": 0,
      "risk_level": "Low",
      "factors": [
        {
          "factor": "No Financial Activity Logged Yet",
          "points": 0,
          "impact": "0 pts",
          "severity": "Low",
          "detail": "Enter your income, expenses, or budget in the sidebar or Transactions page to calculate live risk.",
        }
      ],
      "anomaly_count": 0,
    }

  score = 0
  factors = []

  # 1. Spendable Balance & Shortfall (0 - 35 pts)
  if summary["shortfall"] > 0:
    score += 35
    factors.append({
      "factor": "Essential Shortfall Detected",
      "points": 35,
      "impact": "+35 pts",
      "severity": "High",
      "detail": (
        f"Your total balance (₹{summary['total_balance']:,.2f}) cannot cover both your ₹{summary['min_balance_required']:,.2f} "
        f"bank minimum and ₹{summary['reserved_essentials']:,.2f} in essential upcoming bills (shortfall: ₹{summary['shortfall']:,.2f})."
      ),
    })
  elif summary["spendable_balance"] < 1000 and (summary["total_income"] > 0 or summary["total_expenses"] > 0):
    score += 22
    factors.append({
      "factor": "Critically Low Spendable Cushion",
      "points": 22,
      "impact": "+22 pts",
      "severity": "Moderate",
      "detail": f"Only ₹{summary['spendable_balance']:,.2f} remains freely spendable after protected reserves.",
    })
  elif summary["spendable_balance"] < 2500 and (summary["total_income"] > 0 or summary["total_expenses"] > 0):
    score += 10
    factors.append({
      "factor": "Tight Spendable Cushion",
      "points": 10,
      "impact": "+10 pts",
      "severity": "Low",
      "detail": f"Spendable balance is ₹{summary['spendable_balance']:,.2f}; one unexpected expense could tighten cash flow.",
    })

  # 2. Monthly Budget Utilization (0 - 25 pts)
  if monthly_budget > 0:
    budget_pct = summary["budget_used_pct"]
    if budget_pct > 100:
      score += 25
      factors.append({
        "factor": "Monthly Budget Exceeded",
        "points": 25,
        "impact": "+25 pts",
        "severity": "High",
        "detail": f"Current month spending (₹{summary['monthly_expenses']:,.2f}) is {budget_pct:.1f}% of your ₹{monthly_budget:,.2f} budget.",
      })
    elif budget_pct >= 80:
      score += 14
      factors.append({
        "factor": "Approaching Monthly Budget Limit",
        "points": 14,
        "impact": "+14 pts",
        "severity": "Moderate",
        "detail": f"You have used {budget_pct:.1f}% of your ₹{monthly_budget:,.2f} monthly budget.",
      })

  # 3. Savings Rate & Cash Flow Direction (0 - 20 pts)
  if summary["monthly_income"] == 0 and summary["monthly_expenses"] > summary["spendable_balance"]:
    score += 18
    factors.append({
      "factor": "No Income Recorded This Month",
      "points": 18,
      "impact": "+18 pts",
      "severity": "High",
      "detail": f"You have spent ₹{summary['monthly_expenses']:,.2f} this month with ₹0.00 income logged.",
    })
  elif summary["monthly_income"] > 0 and summary["savings_rate_pct"] < 0:
    score += 20
    factors.append({
      "factor": "Negative Monthly Savings",
      "points": 20,
      "impact": "+20 pts",
      "severity": "High",
      "detail": f"Monthly expenses exceed monthly income by ₹{abs(summary['monthly_savings']):,.2f}.",
    })
  elif summary["monthly_income"] > 0 and summary["savings_rate_pct"] < 15:
    score += 10
    factors.append({
      "factor": "Low Savings Buffer Rate",
      "points": 10,
      "impact": "+10 pts",
      "severity": "Moderate",
      "detail": f"Current savings rate is {summary['savings_rate_pct']:.1f}% (recommended student target: >= 15%).",
    })

  # 4. Spending Spikes & Upcoming Obligation Ratio (0 - 20 pts)
  anomalies_df = anomaly_result.get("anomalies_df", pd.DataFrame())
  anomaly_count = len(anomalies_df)
  if anomaly_count >= 2:
    score += 14
    top_cat = anomalies_df.iloc[0]["category"]
    top_amt = anomalies_df.iloc[0]["amount"]
    factors.append({
      "factor": f"{anomaly_count} Unusual Spending Spikes",
      "points": 14,
      "impact": "+14 pts",
      "severity": "Moderate",
      "detail": f"Outlier transactions detected (largest: ₹{top_amt:,.2f} in {top_cat}) via {anomaly_result['model_used']}.",
    })
  elif anomaly_count == 1:
    score += 7
    top_cat = anomalies_df.iloc[0]["category"]
    top_amt = anomalies_df.iloc[0]["amount"]
    factors.append({
      "factor": "1 Unusual Spending Spike",
      "points": 7,
      "impact": "+7 pts",
      "severity": "Low",
      "detail": f"₹{top_amt:,.2f} in {top_cat} stands noticeably above your typical category spending.",
    })

  if summary["reserved_essentials"] > 0 and summary["total_balance"] > 0:
    obligation_ratio = summary["reserved_essentials"] / summary["total_balance"]
    if obligation_ratio >= 0.5:
      score += 6
      factors.append({
        "factor": "High Upcoming Obligation Load",
        "points": 6,
        "impact": "+6 pts",
        "severity": "Moderate",
        "detail": f"Upcoming essential bills reserve {obligation_ratio * 100:.0f}% of your current total balance.",
      })

  score = min(100, max(0, int(round(score))))
  risk_level = "High" if score >= 60 else ("Moderate" if score >= 30 else "Low")

  # Sort factors so the highest point contributor is ALWAYS first (fixes primary driver bug!)
  factors.sort(key=lambda x: x["points"], reverse=True)

  if not factors:
    factors.append({
      "factor": "Healthy Cash Flow & Protected Reserves",
      "points": 0,
      "impact": "0 pts",
      "severity": "Low",
      "detail": "Spending is within budget, minimum balance is safe, and no unusual spikes were detected.",
    })

  return {
    "risk_score": score,
    "risk_level": risk_level,
    "factors": factors,
    "anomaly_count": anomaly_count,
  }