import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


def forecast_expenses_and_runway(transactions_df: pd.DataFrame, spendable_balance: float) -> dict:
  empty_months = pd.DataFrame(columns=["month", "amount", "month_idx"])
  if transactions_df.empty:
    return {
      "predicted_next_month": 0.0, "method_used": "Insufficient Data",
      "runway_days_median": 0, "runway_days_conservative": 0,
      "average_daily_spend": 0.0, "median_daily_spend": 0.0, "upper_quartile_daily_spend": 0.0,
      "monthly_history": empty_months, "limitations": "No expense records available yet. Add transactions to unlock forecasting.",
    }

  exp_df = transactions_df[transactions_df["type"] == "Expense"].copy()
  if "deleted_at" in exp_df.columns:
    exp_df = exp_df[exp_df["deleted_at"].isna()]
  exp_df["date"] = pd.to_datetime(exp_df["date"])
  today = pd.Timestamp.today().normalize()
  exp_df = exp_df[exp_df["date"] <= today]
  if exp_df.empty:
    return {
      "predicted_next_month": 0.0, "method_used": "Insufficient Data",
      "runway_days_median": 0, "runway_days_conservative": 0,
      "average_daily_spend": 0.0, "median_daily_spend": 0.0, "upper_quartile_daily_spend": 0.0,
      "monthly_history": empty_months, "limitations": "No completed expense records are available yet.",
    }

  recent = exp_df[(exp_df["date"] > today - pd.Timedelta(days=90)) & (exp_df["date"] <= today)]
  if recent.empty:
    recent = exp_df
  start_day = max(recent["date"].min().normalize(), today - pd.Timedelta(days=89))
  daily_index = pd.date_range(start=start_day, end=today, freq="D")
  daily_totals = recent.assign(day=recent["date"].dt.normalize()).groupby("day")["amount"].sum().reindex(daily_index, fill_value=0.0)
  average_daily = float(daily_totals.mean()) if len(daily_totals) else 0.0
  median_daily = float(daily_totals.median()) if len(daily_totals) else 0.0
  q75_daily = float(daily_totals.quantile(0.75)) if len(daily_totals) else 0.0
  balance = max(0.0, float(spendable_balance))
  runway_median = int(balance // median_daily) if median_daily > 0 else 0
  runway_conservative = int(balance // q75_daily) if q75_daily > 0 else 0

  exp_df["month"] = exp_df["date"].dt.to_period("M").astype(str)
  monthly_grp = exp_df.groupby("month", as_index=False)["amount"].sum().sort_values("month")
  complete = monthly_grp[monthly_grp["month"] < str(today.to_period("M"))]
  if not complete.empty:
    monthly_grp = complete.copy()
  monthly_grp["month_idx"] = np.arange(len(monthly_grp))
  n_months = len(monthly_grp)
  if n_months >= 3:
    model = LinearRegression()
    model.fit(monthly_grp[["month_idx"]].values, monthly_grp["amount"].values)
    raw_pred = float(model.predict(np.array([[n_months]]))[0])
    predicted_next_month = max(0.0, round(raw_pred, 2))
    slope = float(model.coef_[0])
    trend_dir = "increasing" if slope > 150 else ("decreasing" if slope < -150 else "stable")
    method_used = f"Scikit-learn Linear Regression ({n_months} months history, {trend_dir} trend)"
  elif n_months:
    predicted_next_month = round(float(monthly_grp["amount"].mean()), 2)
    method_used = f"Simple Moving Average ({n_months} month(s) available; >=3 needed for Linear Regression)"
  else:
    predicted_next_month = 0.0
    method_used = "Insufficient Data"

  limitations = (
    f"Forecast uses {n_months} month(s) of recorded expenses ({len(exp_df)} transactions). "
    "Daily median and 75th percentile include zero-spend days in the observed period. "
    "Irregular one-time fees and future income are not inferred; track obligations explicitly."
  )
  return {
    "predicted_next_month": predicted_next_month, "method_used": method_used,
    "runway_days_median": runway_median, "runway_days_conservative": runway_conservative,
    "average_daily_spend": round(average_daily, 2), "median_daily_spend": round(median_daily, 2),
    "upper_quartile_daily_spend": round(q75_daily, 2), "monthly_history": monthly_grp,
    "limitations": limitations,
  }
