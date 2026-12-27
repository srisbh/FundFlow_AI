import unittest
from datetime import date, timedelta
import pandas as pd
from modules.financial_analysis import compute_financial_summary, simulate_emergency_shock
from modules.expense_prediction import forecast_expenses_and_runway


def tx(income=0, expenses=0, days_ago=0):
    today = date.today()
    rows = []
    if income:
        rows.append({"date": today - timedelta(days=days_ago), "type": "Income", "amount": income,
                     "category": "Income", "is_recurring": 0, "deleted_at": None})
    if expenses:
        rows.append({"date": today - timedelta(days=days_ago), "type": "Expense", "amount": expenses,
                     "category": "Expense", "is_recurring": 0, "deleted_at": None})
    return pd.DataFrame(rows, columns=["date", "type", "amount", "category", "is_recurring", "deleted_at"])


def bills(*rows):
    return pd.DataFrame(rows, columns=["amount", "is_paid", "is_essential"])


class FinancialSummaryTests(unittest.TestCase):
    def summary(self, transactions, obligations, minimum=500, budget=2500, opening=0):
        return compute_financial_summary(transactions, obligations, minimum, budget, opening)

    def test_1_normal_financial_situation(self):
        s = self.summary(tx(income=2500), bills(), 500, 2500)
        self.assertEqual((s["total_balance"], s["safe_to_spend"], s["shortfall"], s["budget_left"]), (2500, 2000, 0, 2500))

    def test_2_normal_spending(self):
        s = self.summary(tx(income=2500, expenses=750), bills((400, 0, 1)))
        self.assertEqual((s["total_balance"], s["safe_to_spend"], s["shortfall"], s["budget_left"]), (1750, 850, 0, 1750))

    def test_3_emergency_situation(self):
        shock = simulate_emergency_shock(1500, 1000, 500, 400)
        self.assertEqual((shock["balance_after_shock"], shock["spendable_after"], shock["shortfall"]), (500, 0, 400))
        self.assertTrue(shock["goals_paused"])

    def test_4_zero_minimum_balance(self):
        s = self.summary(tx(income=1000, expenses=200), bills((300, 0, 1)), 0, 2500)
        self.assertEqual((s["total_balance"], s["safe_to_spend"], s["shortfall"]), (800, 500, 0))

    def test_5_balance_below_minimum(self):
        s = self.summary(tx(income=400), bills(), 500, 2500)
        self.assertEqual((s["total_balance"], s["safe_to_spend"], s["shortfall"]), (400, 0, 100))

    def test_6_negative_position_remains_visible(self):
        s = self.summary(tx(income=2000, expenses=2500), bills(), 500, 2500)
        self.assertEqual((s["recorded_net_position"], s["total_balance"], s["negative_position_warning"], s["shortfall"]), (-500, 0, 500, 500))

    def test_opening_balance_is_separate_from_budget(self):
        s = self.summary(tx(income=1000), bills(), 500, 2500, opening=4000)
        self.assertEqual((s["opening_balance"], s["total_balance"], s["budget_left"]), (4000, 5000, 2500))

    def test_paid_essential_bill_is_not_reserved(self):
        s = self.summary(tx(income=2000), bills((400, 1, 1), (300, 0, 1)))
        self.assertEqual(s["reserved_essentials"], 300)
        self.assertEqual(s["shortfall"], 0)

    def test_zero_income_and_empty_transactions_are_safe(self):
        s = self.summary(tx(), bills(), 0, 2500)
        self.assertEqual(s["savings_rate_pct"], 0)
        self.assertEqual(s["total_balance"], 0)

    def test_forecast_uses_actual_daily_quantiles(self):
        today = date.today()
        rows = [{"date": today - timedelta(days=i), "type": "Expense", "amount": float(90 - i),
                 "category": "Daily", "deleted_at": None} for i in range(90)]
        result = forecast_expenses_and_runway(pd.DataFrame(rows), 9000)
        daily = pd.Series(range(1, 91), dtype=float)
        self.assertAlmostEqual(result["median_daily_spend"], daily.median())
        self.assertAlmostEqual(result["upper_quartile_daily_spend"], daily.quantile(.75))
        self.assertNotAlmostEqual(result["upper_quartile_daily_spend"], result["average_daily_spend"] * 1.5)


if __name__ == "__main__":
    unittest.main()
