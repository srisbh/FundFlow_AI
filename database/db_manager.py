import os
import sqlite3
import hashlib
import base64
import hmac
import secrets
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

DB_PATH = Path(os.environ.get("FUNDFLOW_DB_PATH", Path(__file__).resolve().parent / "finance.db"))


def get_connection() -> sqlite3.Connection:
  DB_PATH.parent.mkdir(parents=True, exist_ok=True)
  conn = sqlite3.connect(DB_PATH, check_same_thread=False)
  conn.row_factory = sqlite3.Row
  conn.execute("PRAGMA foreign_keys = ON;")
  return conn


_PASSWORD_ITERATIONS = 310_000


def hash_password(password: str) -> str:
  salt = secrets.token_bytes(16)
  digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS)
  salt_text = base64.urlsafe_b64encode(salt).decode("ascii").rstrip("=")
  digest_text = base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
  return "pbkdf2_sha256$" + str(_PASSWORD_ITERATIONS) + "$" + salt_text + "$" + digest_text


def verify_password(password: str, stored_hash: str) -> bool:
  if stored_hash.startswith("pbkdf2_sha256$"):
    try:
      _, iterations, salt_text, digest_text = stored_hash.split("$", 3)
      salt = base64.urlsafe_b64decode(salt_text + "=" * (-len(salt_text) % 4))
      expected = base64.urlsafe_b64decode(digest_text + "=" * (-len(digest_text) % 4))
      actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
      return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
      return False
  legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
  return hmac.compare_digest(legacy, stored_hash)


def seed_judge_accounts(cursor: sqlite3.Cursor) -> None:
  """Creates 5 distinct realistic student demo profiles (4 populated + 1 completely blank for live judge entry)."""
  today = datetime.now().date()
  today_str = today.strftime("%Y-%m-%d")
  pwd = hash_password("demo123")

  # Account 1: Aarav Sharma (Full Hostel + Allowance + Exam Fee — ₹10,000 budget, ₹1,500 min bal)
  if not cursor.execute("SELECT user_id FROM users WHERE email = 'aarav@example.test'").fetchone():
    cursor.execute(
      "INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required) VALUES (?, ?, ?, ?, ?, ?, ?)",
      ("Aarav Sharma", "aarav@example.test", "+91 9876543210", pwd, "NIE Mysuru", 10000.0, 1500.0),
    )
    u1 = cursor.lastrowid
    cursor.executemany(
      "INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring) VALUES (?, ?, ?, ?, ?, ?, ?)",
      [
        (u1, today_str, "Income", "Allowance", 8500.00, "Monthly family allowance", 1),
        (u1, today_str, "Expense", "Hostel & Rent", 3200.00, "Hostel room & mess fee", 1),
        (u1, today_str, "Expense", "Food & Dining", 420.50, "Canteen & evening snacks", 0),
        (u1, today_str, "Expense", "Shopping", 2650.00, "Headphones & backpack", 0),
      ],
    )
    cursor.execute(
      "INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid) VALUES (?, ?, ?, ?, ?, 1, 0)",
      (u1, "Semester Exam Fee", "Academics", 1500.00, (today + timedelta(days=10)).strftime("%Y-%m-%d")),
    )
    cursor.execute(
      "INSERT INTO financial_goals (user_id, title, target_amount, current_saved, deadline, priority) VALUES (?, ?, ?, ?, ?, 'High')",
      (u1, "Emergency Student Buffer", 5000.00, 1500.00, (today + timedelta(days=90)).strftime("%Y-%m-%d")),
    )

  # Account 2: Rohan Verma (Parents pay hostel/college fees; tracks ₹3,000 pocket budget & ₹1,000 min bal)
  if not cursor.execute("SELECT user_id FROM users WHERE email = 'rohan@example.test'").fetchone():
    cursor.execute(
      "INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required) VALUES (?, ?, ?, ?, ?, ?, ?)",
      ("Rohan Verma", "rohan@example.test", "+91 9123456780", pwd, "SJCE Mysuru", 3000.0, 1000.0),
    )
    u2 = cursor.lastrowid
    cursor.executemany(
      "INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring) VALUES (?, ?, ?, ?, ?, ?, ?)",
      [
        (u2, today_str, "Income", "Allowance", 3200.00, "Monthly pocket money (hostel paid by parents)", 1),
        (u2, today_str, "Expense", "Food & Dining", 650.00, "Canteen lunch & coffee", 0),
        (u2, today_str, "Expense", "Transport", 320.00, "City bus pass", 1),
        (u2, today_str, "Expense", "Academics", 240.00, "Lab record book & printouts", 0),
      ],
    )
    cursor.execute(
      "INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid) VALUES (?, ?, ?, ?, ?, 1, 0)",
      (u2, "University Exam Registration Fee", "Academics", 850.00, (today + timedelta(days=14)).strftime("%Y-%m-%d")),
    )
    cursor.execute(
      "INSERT INTO financial_goals (user_id, title, target_amount, current_saved, deadline, priority) VALUES (?, ?, ?, ?, ?, 'Medium')",
      (u2, "Coding Workshop Pass", 2000.00, 600.00, (today + timedelta(days=60)).strftime("%Y-%m-%d")),
    )

  # Account 3: Kabir Nair (₹3,000 budget, ₹500 min bal — Tight exam fee shortfall where parents haven't sent extra yet)
  if not cursor.execute("SELECT user_id FROM users WHERE email = 'kabir@example.test'").fetchone():
    cursor.execute(
      "INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required) VALUES (?, ?, ?, ?, ?, ?, ?)",
      ("Kabir Nair", "kabir@example.test", "+91 9988776655", pwd, "VVCE Mysuru", 3000.0, 500.0),
    )
    u3 = cursor.lastrowid
    cursor.executemany(
      "INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring) VALUES (?, ?, ?, ?, ?, ?, ?)",
      [
        (u3, today_str, "Income", "Allowance", 2200.00, "Monthly pocket allowance", 1),
        (u3, today_str, "Income", "Freelance", 800.00, "Poster design gig", 0),
        (u3, today_str, "Expense", "Food & Dining", 920.00, "Meals & snacks", 0),
        (u3, today_str, "Expense", "Entertainment", 680.00, "Movie & weekend outing", 0),
      ],
    )
    cursor.execute(
      "INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid) VALUES (?, ?, ?, ?, ?, 1, 0)",
      (u3, "Semester Examination Fee (Self-Managed)", "Academics", 1250.00, (today + timedelta(days=7)).strftime("%Y-%m-%d")),
    )

  # Account 4: Vikram Rao (₹2,000 budget, ₹500 min bal — Day-scholar commuter, zero hostel rent)
  if not cursor.execute("SELECT user_id FROM users WHERE email = 'vikram@example.test'").fetchone():
    cursor.execute(
      "INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required) VALUES (?, ?, ?, ?, ?, ?, ?)",
      ("Vikram Rao", "vikram@example.test", "+91 9012345678", pwd, "MIT Manipal", 2000.0, 500.0),
    )
    u4 = cursor.lastrowid
    cursor.executemany(
      "INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring) VALUES (?, ?, ?, ?, ?, ?, ?)",
      [
        (u4, today_str, "Income", "Allowance", 2500.00, "Monthly commuter allowance", 1),
        (u4, today_str, "Expense", "Transport", 450.00, "Daily bus & auto fare", 1),
        (u4, today_str, "Expense", "Food & Dining", 380.00, "College canteen lunch", 0),
        (u4, today_str, "Expense", "Subscriptions", 149.00, "Student cloud storage", 1),
      ],
    )
    cursor.execute(
      "INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid) VALUES (?, ?, ?, ?, ?, 1, 0)",
      (u4, "Practical Exam & Lab Fee", "Academics", 600.00, (today + timedelta(days=12)).strftime("%Y-%m-%d")),
    )

  # Account 5: Ananya Kulkarni (COMPLETELY BLANK ACCOUNT — Ready for live manual data entry in front of judges!)
  if not cursor.execute("SELECT user_id FROM users WHERE email = 'ananya@example.test'").fetchone():
    cursor.execute(
      "INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required) VALUES (?, ?, ?, ?, ?, ?, ?)",
      ("Ananya Kulkarni", "ananya@example.test", "+91 9845012345", pwd, "JSS Science & Technology University, Mysuru", 0.0, 0.0),
    )


def init_db() -> None:
  conn = get_connection()
  cursor = conn.cursor()

  cols = [row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()]
  if cols and "email" not in cols:
    conn.close()
    raise RuntimeError("The existing users table uses an unsupported legacy schema. No tables were deleted; back up and migrate it before launch.")

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
      user_id INTEGER PRIMARY KEY AUTOINCREMENT,
      name TEXT NOT NULL,
      email TEXT NOT NULL UNIQUE,
      phone TEXT DEFAULT '',
      password_hash TEXT NOT NULL,
      college TEXT DEFAULT '',
      monthly_budget REAL DEFAULT 0.0,
      min_balance_required REAL DEFAULT 0.0,
      opening_balance REAL NOT NULL DEFAULT 0.0 CHECK(opening_balance >= 0),
      created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
  """)

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
      transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      date TEXT NOT NULL,
      type TEXT NOT NULL CHECK(type IN ('Income', 'Expense')),
      category TEXT NOT NULL,
      amount REAL NOT NULL CHECK(amount > 0),
      description TEXT,
      is_recurring INTEGER DEFAULT 0,
      deleted_at TEXT DEFAULT NULL,
      FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
  """)

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS financial_goals (
      goal_id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      title TEXT NOT NULL,
      target_amount REAL NOT NULL CHECK(target_amount > 0),
      current_saved REAL NOT NULL DEFAULT 0.0 CHECK(current_saved >= 0),
      deadline TEXT NOT NULL,
      priority TEXT DEFAULT 'Medium' CHECK(priority IN ('Low', 'Medium', 'High')),
      FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
  """)

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS upcoming_expenses (
      expense_id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      title TEXT NOT NULL,
      category TEXT NOT NULL,
      amount REAL NOT NULL CHECK(amount > 0),
      due_date TEXT NOT NULL,
      is_essential INTEGER DEFAULT 1,
      is_paid INTEGER DEFAULT 0,
      FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
  """)

  cursor.execute("""
    CREATE TABLE IF NOT EXISTS risk_analysis (
      analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id INTEGER NOT NULL,
      analyzed_at TEXT DEFAULT CURRENT_TIMESTAMP,
      risk_score REAL NOT NULL,
      risk_level TEXT NOT NULL,
      factors_summary TEXT NOT NULL,
      FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
    )
  """)

  user_cols = {row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()}
  if "opening_balance" not in user_cols:
    cursor.execute("ALTER TABLE users ADD COLUMN opening_balance REAL NOT NULL DEFAULT 0.0")

  seed_judge_accounts(cursor)
  conn.commit()
  conn.close()


def register_user(name: str, email: str, phone: str, password: str, college: str = "") -> tuple[bool, str, int | None]:
  init_db()
  conn = get_connection()
  clean_email = email.strip().lower()
  clean_phone = phone.strip()

  try:
    if clean_phone:
      dup_phone = conn.execute("SELECT user_id FROM users WHERE phone = ?", (clean_phone,)).fetchone()
      if dup_phone:
        conn.close()
        return False, "This phone number is already registered. Please sign in.", None

    cur = conn.execute(
      """
      INSERT INTO users (name, email, phone, password_hash, college, monthly_budget, min_balance_required, opening_balance)
      VALUES (?, ?, ?, ?, ?, 2500.0, 500.0, 0.0)
      """,
      (name.strip(), clean_email, clean_phone, hash_password(password), college.strip()),
    )
    conn.commit()
    uid = cur.lastrowid
    conn.close()
    return True, "Account created successfully!", uid
  except sqlite3.IntegrityError:
    conn.close()
    return False, "An account with this email already exists. Please sign in.", None


def authenticate_user(identifier: str, password: str) -> dict | None:
  init_db()
  conn = get_connection()
  ident = identifier.strip().lower()
  row = conn.execute(
    "SELECT * FROM users WHERE LOWER(email) = ? OR phone = ? OR REPLACE(phone, ' ', '') = ?",
    (ident, identifier.strip(), identifier.strip().replace(" ", "")),
  ).fetchone()
  if not row or not verify_password(password, row["password_hash"]):
    conn.close()
    return None
  user = dict(row)
  if not row["password_hash"].startswith("pbkdf2_sha256$"):
    upgraded_hash = hash_password(password)
    conn.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (upgraded_hash, row["user_id"]))
    conn.commit()
    user["password_hash"] = upgraded_hash
  conn.close()
  return user


def delete_user(user_id: int) -> None:
  conn = get_connection()
  with conn:
    for table in ("transactions", "financial_goals", "upcoming_expenses", "risk_analysis", "users"):
      conn.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
  conn.close()


def get_user(user_id: int) -> dict:
  conn = get_connection()
  row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
  conn.close()
  return dict(row) if row else {}


def update_user_profile(user_id: int, name: str, phone: str, college: str, monthly_budget: float, min_balance_required: float, opening_balance: float | None = None) -> None:
  values = (float(monthly_budget), float(min_balance_required))
  if any(value < 0 for value in values) or (opening_balance is not None and float(opening_balance) < 0):
    raise ValueError("Budget, minimum balance, and opening balance must be zero or greater.")
  conn = get_connection()
  conn.execute(
    """
    UPDATE users
    SET name = ?, phone = ?, college = ?, monthly_budget = ?, min_balance_required = ?,
        opening_balance = COALESCE(?, opening_balance)
    WHERE user_id = ?
    """,
    (name.strip(), phone.strip(), college.strip(), values[0], values[1],
     None if opening_balance is None else float(opening_balance), user_id),
  )
  conn.commit()
  conn.close()


def add_transaction(user_id: int, date: str, t_type: str, category: str, amount: float, description: str, is_recurring: bool = False) -> None:
  conn = get_connection()
  conn.execute(
    """
    INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring, deleted_at)
    VALUES (?, ?, ?, ?, ?, ?, ?, NULL)
    """,
    (user_id, date, t_type, category.strip(), round(float(amount), 2), description.strip(), int(is_recurring)),
  )
  conn.commit()
  conn.close()


def update_transaction(user_id: int, transaction_id: int, date: str, t_type: str, category: str, amount: float, description: str, is_recurring: bool) -> None:
  conn = get_connection()
  conn.execute(
    """
    UPDATE transactions
    SET date = ?, type = ?, category = ?, amount = ?, description = ?, is_recurring = ?
    WHERE transaction_id = ? AND user_id = ?
    """,
    (date, t_type, category.strip(), round(float(amount), 2), description.strip(), int(is_recurring), transaction_id, user_id),
  )
  conn.commit()
  conn.close()


def soft_delete_transaction(user_id: int, transaction_id: int) -> None:
  conn = get_connection()
  now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  conn.execute(
    "UPDATE transactions SET deleted_at = ? WHERE transaction_id = ? AND user_id = ?",
    (now_str, transaction_id, user_id),
  )
  conn.commit()
  conn.close()


def restore_transaction(user_id: int, transaction_id: int) -> None:
  conn = get_connection()
  conn.execute(
    "UPDATE transactions SET deleted_at = NULL WHERE transaction_id = ? AND user_id = ?",
    (transaction_id, user_id),
  )
  conn.commit()
  conn.close()


def permanently_delete_transaction(user_id: int, transaction_id: int) -> None:
  conn = get_connection()
  conn.execute("DELETE FROM transactions WHERE transaction_id = ? AND user_id = ?", (transaction_id, user_id))
  conn.commit()
  conn.close()


def get_transactions_df(user_id: int) -> pd.DataFrame:
  conn = get_connection()
  df = pd.read_sql_query(
    "SELECT * FROM transactions WHERE user_id = ? AND deleted_at IS NULL ORDER BY date DESC, transaction_id DESC",
    conn,
    params=(user_id,),
  )
  conn.close()
  if not df.empty:
    df["date"] = pd.to_datetime(df["date"])
  return df


def get_deleted_transactions_df(user_id: int) -> pd.DataFrame:
  conn = get_connection()
  conn.execute("DELETE FROM transactions WHERE user_id = ? AND deleted_at < datetime('now', 'localtime', '-30 days')", (user_id,))
  conn.commit()
  df = pd.read_sql_query(
    "SELECT * FROM transactions WHERE user_id = ? AND deleted_at IS NOT NULL ORDER BY deleted_at DESC",
    conn,
    params=(user_id,),
  )
  conn.close()
  return df


def add_goal(user_id: int, title: str, target_amount: float, current_saved: float, deadline: str, priority: str = "Medium") -> None:
  conn = get_connection()
  conn.execute(
    """
    INSERT INTO financial_goals (user_id, title, target_amount, current_saved, deadline, priority)
    VALUES (?, ?, ?, ?, ?, ?)
    """,
    (user_id, title.strip(), round(float(target_amount), 2), round(float(current_saved), 2), deadline, priority),
  )
  conn.commit()
  conn.close()


def update_goal_progress(user_id: int, goal_id: int, new_saved: float) -> None:
  conn = get_connection()
  conn.execute(
    "UPDATE financial_goals SET current_saved = ? WHERE goal_id = ? AND user_id = ?",
    (round(float(new_saved), 2), goal_id, user_id),
  )
  conn.commit()
  conn.close()


def delete_goal(user_id: int, goal_id: int) -> None:
  conn = get_connection()
  conn.execute("DELETE FROM financial_goals WHERE goal_id = ? AND user_id = ?", (goal_id, user_id))
  conn.commit()
  conn.close()


def get_goals_df(user_id: int) -> pd.DataFrame:
  conn = get_connection()
  df = pd.read_sql_query("SELECT * FROM financial_goals WHERE user_id = ? ORDER BY deadline ASC", conn, params=(user_id,))
  conn.close()
  return df


def add_upcoming_expense(user_id: int, title: str, category: str, amount: float, due_date: str, is_essential: bool = True) -> None:
  conn = get_connection()
  conn.execute(
    """
    INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid)
    VALUES (?, ?, ?, ?, ?, ?, 0)
    """,
    (user_id, title.strip(), category.strip(), round(float(amount), 2), due_date, int(is_essential)),
  )
  conn.commit()
  conn.close()


def mark_upcoming_paid(user_id: int, expense_id: int, log_as_transaction: bool = True) -> None:
  conn = get_connection()
  with conn:
    row = conn.execute(
      "SELECT * FROM upcoming_expenses WHERE expense_id = ? AND user_id = ? AND is_paid = 0",
      (expense_id, user_id),
    ).fetchone()
    if row:
      conn.execute(
        "UPDATE upcoming_expenses SET is_paid = 1 WHERE expense_id = ? AND user_id = ? AND is_paid = 0",
        (expense_id, user_id),
      )
      if log_as_transaction:
        today_str = datetime.now().strftime("%Y-%m-%d")
        conn.execute(
          """
          INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring, deleted_at)
          VALUES (?, ?, 'Expense', ?, ?, ?, 0, NULL)
          """,
          (user_id, today_str, row["category"], row["amount"], f"Paid Obligation: {row['title']}"),
        )
  conn.close()


def delete_upcoming_expense(user_id: int, expense_id: int) -> None:
  conn = get_connection()
  conn.execute("DELETE FROM upcoming_expenses WHERE expense_id = ? AND user_id = ?", (expense_id, user_id))
  conn.commit()
  conn.close()


def get_upcoming_expenses_df(user_id: int, include_paid: bool = False) -> pd.DataFrame:
  conn = get_connection()
  query = "SELECT * FROM upcoming_expenses WHERE user_id = ?"
  if not include_paid:
    query += " AND is_paid = 0"
  query += " ORDER BY due_date ASC"
  df = pd.read_sql_query(query, conn, params=(user_id,))
  conn.close()
  return df


def log_risk_analysis(user_id: int, risk_score: float, risk_level: str, factors_summary: str) -> None:
  conn = get_connection()
  conn.execute(
    """
    INSERT INTO risk_analysis (user_id, risk_score, risk_level, factors_summary)
    VALUES (?, ?, ?, ?)
    """,
    (user_id, float(risk_score), risk_level, factors_summary),
  )
  conn.commit()
  conn.close()
