# FundFlow AI

A local student finance dashboard built with Streamlit and SQLite.

## Run in VS Code

1. Open this folder (`G:\Student_Finance_AI`) in VS Code.
2. Select the project interpreter: `.venv\Scripts\python.exe`.
3. Start the app from the integrated terminal:

   ```powershell
   python -m streamlit run app.py
   ```

   Or press **F5** and choose **FundFlow AI: Run Streamlit**.

4. Open the local address Streamlit prints in the terminal (usually `http://localhost:8501`).

## Run the checks

```powershell
python -m unittest discover -s tests -v
```

## Project map

- `app.py` — app entry point and navigation
- `views/` — dashboard pages
- `modules/` — financial calculations, forecasts, and decision support
- `database/` — SQLite access and account handling
- `assets/` — styles
- `tests/` — automated checks
- `docs/` — audit, architecture, test, and presentation guides
- `backups/` — preserved pre-audit project snapshot

`database/finance.db` holds local account data. Keep it private and make a separate copy before changing or replacing it. The files in `backups/` are preserved snapshots, not live application data.
