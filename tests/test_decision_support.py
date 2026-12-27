import unittest
from datetime import date, timedelta
import pandas as pd
from modules.decision_support import calculate_goal_metrics, evaluate_purchase_decision


class DecisionSupportTests(unittest.TestCase):
    def test_blank_purchase_name_has_a_useful_fallback(self):
        summary = {
            "spendable_balance": 3000.0,
            "monthly_savings": 500.0,
            "emergency_mode": False,
            "shortfall": 0.0,
            "budget_left": 2500.0,
            "min_balance_required": 500.0,
            "reserved_essentials": 0.0,
        }
        result = evaluate_purchase_decision("", 100.0, summary, pd.DataFrame())
        self.assertEqual(result["item_name"], "Planned Purchase")
        self.assertIn("Planned Purchase", result["reason"])

    def test_goal_required_monthly_is_based_on_remaining_and_deadline(self):
        deadline = date.today() + timedelta(days=90)
        goals = pd.DataFrame([{
            "goal_id": 1,
            "title": "Emergency buffer",
            "target_amount": 5000.0,
            "current_saved": 100.0,
            "deadline": deadline.isoformat(),
            "priority": "Medium",
        }])
        result = calculate_goal_metrics(goals, 0.0, False).iloc[0]
        self.assertEqual(result["days_left"], 90)
        self.assertEqual(result["required_monthly"], 1633.33)
        self.assertIn("₹1,633/mo", result["advice"])

    def test_goal_monthly_target_does_not_round_deadline_duration_first(self):
        deadline = date.today() + timedelta(days=182)
        goals = pd.DataFrame([{
            "goal_id": 2,
            "title": "Six-month buffer",
            "target_amount": 3000.0,
            "current_saved": 0.0,
            "deadline": deadline.isoformat(),
            "priority": "Medium",
        }])
        result = calculate_goal_metrics(goals, 0.0, False).iloc[0]
        self.assertEqual(result["required_monthly"], 494.51)
        self.assertIn("₹495/mo", result["advice"])


if __name__ == "__main__":
    unittest.main()
