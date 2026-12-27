import hashlib
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch
import database.db_manager as db


class DatabaseSafetyTests(unittest.TestCase):
    def test_new_registration_uses_student_defaults_and_can_sign_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "finance.db"
            with patch.object(db, "DB_PATH", path):
                db.init_db()
                ok, message, user_id = db.register_user(
                    "New Student", "fresh@example.test", "", "long-password"
                )
                self.assertTrue(ok, message)
                self.assertIsNotNone(user_id)
                signed_in = db.authenticate_user("fresh@example.test", "long-password")
                self.assertIsNotNone(signed_in)
                user = db.get_user(user_id)
                self.assertEqual(user["monthly_budget"], 2500.0)
                self.assertEqual(user["min_balance_required"], 500.0)
                self.assertEqual(user["opening_balance"], 0.0)

    def test_legacy_password_is_upgraded_after_successful_login(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "finance.db"
            with patch.object(db, "DB_PATH", path):
                db.init_db()
                conn = db.get_connection()
                legacy = hashlib.sha256("old-demo-password".encode()).hexdigest()
                conn.execute("INSERT INTO users (name,email,password_hash) VALUES (?,?,?)",
                             ("Legacy", "legacy@example.test", legacy))
                conn.commit()
                conn.close()
                self.assertIsNone(db.authenticate_user("legacy@example.test", "wrong"))
                self.assertIsNotNone(db.authenticate_user("legacy@example.test", "old-demo-password"))
                user = db.authenticate_user("legacy@example.test", "old-demo-password")
                self.assertTrue(db.get_user(user["user_id"])["password_hash"].startswith("pbkdf2_sha256$"))

    def test_mark_paid_is_idempotent_and_user_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "finance.db"
            with patch.object(db, "DB_PATH", path):
                db.init_db()
                _, _, uid = db.register_user("One", "one@example.test", "", "long-password")
                _, _, other_uid = db.register_user("Two", "two@example.test", "", "long-password")
                db.add_upcoming_expense(uid, "Exam fee", "Academics", 400, "2030-01-01", True)
                conn = db.get_connection()
                expense_id = conn.execute("SELECT expense_id FROM upcoming_expenses WHERE user_id=?", (uid,)).fetchone()[0]
                conn.close()
                db.mark_upcoming_paid(other_uid, expense_id)
                self.assertEqual(len(db.get_transactions_df(uid)), 0)
                db.mark_upcoming_paid(uid, expense_id)
                db.mark_upcoming_paid(uid, expense_id)
                self.assertEqual(len(db.get_transactions_df(uid)), 1)
                self.assertEqual(len(db.get_upcoming_expenses_df(uid)), 0)

    def test_expired_recycle_bin_cleanup_is_user_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "finance.db"
            with patch.object(db, "DB_PATH", path):
                db.init_db()
                _, _, first_uid = db.register_user("One", "first@example.test", "", "long-password")
                _, _, second_uid = db.register_user("Two", "second@example.test", "", "long-password")
                conn = db.get_connection()
                expired = (date.today() - timedelta(days=31)).isoformat() + " 12:00:00"
                for uid in (first_uid, second_uid):
                    conn.execute(
                        "INSERT INTO transactions (user_id,date,type,category,amount,deleted_at) VALUES (?,?,?,?,?,?)",
                        (uid, date.today().isoformat(), "Expense", "Test", 10.0, expired),
                    )
                conn.commit()
                conn.close()
                self.assertTrue(db.get_deleted_transactions_df(first_uid).empty)
                conn = db.get_connection()
                remaining = conn.execute(
                    "SELECT COUNT(*) FROM transactions WHERE user_id=? AND deleted_at IS NOT NULL",
                    (second_uid,),
                ).fetchone()[0]
                conn.close()
                self.assertEqual(remaining, 1)

    def test_init_db_does_not_drop_legacy_user_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "finance.db"
            conn = sqlite3.connect(path)
            conn.execute("CREATE TABLE users (user_id INTEGER PRIMARY KEY, name TEXT NOT NULL)")
            conn.execute("INSERT INTO users VALUES (1, 'Keep me')")
            conn.commit()
            conn.close()
            with patch.object(db, "DB_PATH", path):
                with self.assertRaises(RuntimeError):
                    db.init_db()
            conn = sqlite3.connect(path)
            self.assertEqual(conn.execute("SELECT name FROM users WHERE user_id=1").fetchone()[0], "Keep me")
            conn.close()


if __name__ == "__main__":
    unittest.main()
