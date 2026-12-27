from datetime import datetime, timedelta
import random
from database.db_manager import get_connection, init_db


def seed_database(force_reset: bool = False) -> bool:
  """
  Populate SQLite with realistic synthetic student financial data.
  Returns True if seeded, False if data already existed and force_reset=False.
  """
  init_db()
  conn = get_connection()
  cursor = conn.cursor()

  existing_users = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
  if existing_users > 0 and not force_reset:
    conn.close()
    return False

  if force_reset:
    cursor.execute("DELETE FROM risk_analysis")
    cursor.execute("DELETE FROM upcoming_expenses")
    cursor.execute("DELETE FROM financial_goals")
    cursor.execute("DELETE FROM transactions")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM sqlite_sequence")

  # 1. Create Default Student Profile
  cursor.execute("""
    INSERT INTO users (user_id, name, college, monthly_budget, min_balance_required)
    VALUES (1, 'Aarav Sharma', 'National Institute of Engineering', 12000.0, 1500.0)
  """)

  today = datetime.now().date()
  transactions = []

  # Generate 4 months of realistic student transactions relative to today
  for month_offset in range(3, -1, -1):
    ref_date = today.replace(day=1) - timedelta(days=month_offset * 30)
    year, month = ref_date.year, ref_date.month

    def safe_date(day_num: int) -> str:
      d = min(day_num, 28)
      return f"{year:04d}-{month:02d}-{d:02d}"

    # Monthly parental allowance
    transactions.append((1, safe_date(2), "Income", "Allowance", 9000.0, "Monthly family allowance", 1))

    # Irregular student income (freelancing / scholarship / hackathon)
    if month_offset == 3:
      transactions.append((1, safe_date(14), "Income", "Freelance", 3500.0, "Web design gig payout", 0))
    elif month_offset == 1:
      transactions.append((1, safe_date(18), "Income", "Scholarship", 5000.0, "Merit scholarship installment", 0))

    # Recurring essentials
    transactions.append((1, safe_date(5), "Expense", "Hostel & Rent", 3500.0, "PG / Hostel monthly mess & room", 1))
    transactions.append((1, safe_date(7), "Expense", "Subscriptions", 299.0, "Mobile data & Spotify student plan", 1))
    transactions.append((1, safe_date(10), "Expense", "Transport", 650.0, "Monthly bus pass & metro card", 1))

    # Regular daily/weekly food & study costs
    rng = random.Random(42 + month_offset)
    for week in range(4):
      day_base = 3 + week * 6
      transactions.append((1, safe_date(day_base), "Expense", "Food & Dining", float(rng.randint(280, 460)), "Canteen & groceries", 0))
      transactions.append((1, safe_date(day_base + 2), "Expense", "Academics", float(rng.randint(150, 350)), "Printouts, lab manual & stationery", 0))
      transactions.append((1, safe_date(day_base + 4), "Expense", "Entertainment", float(rng.randint(200, 450)), "Weekend outing with friends", 0))

  # Inject recent anomalies in the current month for ML Isolation Forest demonstration
  curr_ym = today.strftime("%Y-%m")
  transactions.extend([
    (1, f"{curr_ym}-04", "Expense", "Shopping", 4200.0, "Impulse headphones & sneakers sale", 0),
    (1, f"{curr_ym}-09", "Expense", "Food & Dining", 1850.0, "Group birthday dinner treat", 0),
  ])

  # Keep only transactions up to today
  today_str = today.strftime("%Y-%m-%d")
  valid_tx = [t for t in transactions if t[1] <= today_str]

  cursor.executemany("""
    INSERT INTO transactions (user_id, date, type, category, amount, description, is_recurring)
    VALUES (?, ?, ?, ?, ?, ?, ?)
  """, valid_tx)

  # 2. Seed Financial Goals
  goals = [
    (1, "Emergency Buffer Fund", 6000.0, 2500.0, (today + timedelta(days=90)).strftime("%Y-%m-%d"), "High"),
    (1, "New Coding Laptop Upgrade", 25000.0, 6500.0, (today + timedelta(days=240)).strftime("%Y-%m-%d"), "Medium"),
    (1, "Final Year Tech Fest Trip", 4500.0, 1800.0, (today + timedelta(days=60)).strftime("%Y-%m-%d"), "Low"),
  ]
  cursor.executemany("""
    INSERT INTO financial_goals (user_id, title, target_amount, current_saved, deadline, priority)
    VALUES (?, ?, ?, ?, ?, ?)
  """, goals)

  # 3. Seed Upcoming Financial Obligations
  upcoming = [
    (1, "Semester Exam Registration Fee", "Academics", 1800.0, (today + timedelta(days=10)).strftime("%Y-%m-%d"), 1, 0),
    (1, "Next Month Hostel Mess Advance", "Hostel & Rent", 3500.0, (today + timedelta(days=18)).strftime("%Y-%m-%d"), 1, 0),
    (1, "Cloud Hosting & Domain Renewal", "Subscriptions", 650.0, (today + timedelta(days=25)).strftime("%Y-%m-%d"), 0, 0),
  ]
  cursor.executemany("""
    INSERT INTO upcoming_expenses (user_id, title, category, amount, due_date, is_essential, is_paid)
    VALUES (?, ?, ?, ?, ?, ?, ?)
  """, upcoming)

  conn.commit()
  conn.close()
  return True