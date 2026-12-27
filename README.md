# FundFlow AI

**Budget smarter, stress less.**

FundFlow AI is a student-focused personal finance dashboard. It helps students record income and expenses, plan for upcoming costs, set savings goals, and understand how their spending affects their available balance.

This is an educational prototype. It uses manually entered data and does not connect to bank accounts. SIP results are illustrative and are not investment advice.

## What you can do

### Dashboard
- Review monthly income, expenses, and net savings
- See budget usage and an estimated safe-to-spend balance
- View recent transactions and spending by category

### Income and expenses
- Record income and expenses with dates, categories, amounts, and notes
- Add recurring monthly transactions
- Create custom categories
- Recover deleted transactions from the recycle bin

### Risk insights and forecast
- View a financial risk score and its contributing factors
- Review spending anomaly insights
- Estimate a cash runway from the entered financial data

### Decision support
- Test a planned purchase before spending
- Explore emergency recovery scenarios and their impact on protected balances

### Goals and obligations
- Set savings goals with target amounts, saved amounts, deadlines, and priorities
- Track upcoming bills and mark essential obligations for reserve calculations

### SIP learning
- Explore an educational SIP simulator
- Compare illustrative outcomes using different assumed returns and durations
- Read basic mutual fund learning material

## How it works

FundFlow AI is a local Streamlit application. The interface collects user-entered data, Python modules calculate budgets and financial insights, and a local SQLite database stores account and transaction records. Plotly is used for interactive charts.

## Technology

- Python
- Streamlit
- SQLite
- pandas and NumPy
- scikit-learn
- Plotly

## Run locally on Windows

### 1. Clone the repository

```powershell
git clone https://github.com/srisbh/FundFlow_AI.git
cd FundFlow_AI
```

### 2. Create and activate a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies and start the app

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL shown in the terminal, usually `http://localhost:8501`.

## Demo access

The project includes local demo profiles and a demo account switcher. For a fresh local database, the Rohan demo profile uses:

- Email: `rohan@example.test`
- Demo password: `demo123`

The demo password is intentionally simple for local demonstration only. Don’t reuse it for a real account.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Data and privacy

Account, profile, and transaction data are stored locally in `database/finance.db`. This database is excluded from Git, so it is not included in the repository.

Use fictional information while testing. Don’t commit real financial data, passwords, API keys, or other private information.

## Project structure

```text
.
├── app.py
├── assets/
│   └── style.css
├── database/
│   ├── db_manager.py
│   └── __init__.py
├── modules/
│   ├── decision_support.py
│   ├── expense_prediction.py
│   ├── explainability.py
│   ├── financial_analysis.py
│   ├── risk_detection.py
│   └── ui_helpers.py
├── tests/
├── views/
└── requirements.txt
```

## Project scope

FundFlow AI is a student learning and demonstration project. Financial insights depend on the data entered by the user. The application does not provide professional financial advice, guarantee investment returns, or perform real bank transactions.
