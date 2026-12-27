# SmartSave – Expense & Savings Manager

SmartSave is a full-stack **Personal Finance Management Web Application** built with Python, Flask, SQLAlchemy, MySQL, Bootstrap 5, Chart.js, Pandas, and OpenPyXL.

- **Default Currency:** Indian Rupee (`INR`, `₹`) with Indian number grouping (e.g., `₹1,50,000.00`)
- **Timezone:** `Asia/Kolkata` (IST)
- **Date Format:** `DD-MM-YYYY`

## Architecture (Blueprints)
- `smartsave/auth/` – Registration, Login, Logout, Token-based Forgot/Reset Password, Change Password, Profile & Dark Mode preferences
- `smartsave/dashboard/` – 8 live summary cards, Chart.js analytics, date range filters, budget alerts, saving recommendations, Financial Health Score
- `smartsave/income/` – Income CRUD, day/week/month summaries, search & category/date filters
- `smartsave/expenses/` – Expense CRUD, 12 default categories, receipt image upload/viewing, search, filters & sorting
- `smartsave/savings/` – Daily savings log, saving streak & daily progress
- `smartsave/budgets/` – Monthly overall & category budgets, daily spending limit calculator, alerts
- `smartsave/goals/` – Saving goals with contributions and progress bars
- `smartsave/bills/` – Upcoming payments with overdue alerts and one-click pay-and-log
- `smartsave/reports/` – Pandas habit insights, CSV export, and Excel (`.xlsx`) export

## Setup Instructions

1. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Configure environment variables:
   Copy `.env.example` to `.env` and update your MySQL credentials and `SECRET_KEY`.

3. Ensure MySQL is running and create the database:
   ```sql
   CREATE DATABASE IF NOT EXISTS smartsave_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```

4. Run database migrations:
   ```powershell
   $env:FLASK_APP="run.py"
   flask db upgrade
   ```

5. (Optional) Seed demo data:
   ```powershell
   python seed.py
   ```

6. Run the application (accessible on laptop, tablet, and phone on the same Wi-Fi):
   ```powershell
   python run.py
   ```
   - On your **Laptop**: open `http://127.0.0.1:5000`
   - On your **Phone / Tablet** (same Wi-Fi): open the `SmartSave Mobile/Tablet LAN URL` printed in the terminal (e.g. `http://192.168.x.x:5000`), and tap **Add to Home Screen** / **Install App** to run SmartSave like a native mobile app.

7. Run the full test suite:
   ```powershell
   pytest -v
   ```

## Free 24/7 Cloud Deployment (GitHub + Render)

This repository includes [render.yaml](render.yaml), [Procfile](Procfile), [wsgi.py](wsgi.py), and [requirements.txt](requirements.txt) (with `gunicorn`, `PyMySQL`, and `psycopg[binary]`) ready for 1-click Render Blueprint hosting:

1. **GitHub:** Pushed to `shaikhhasnen0721/smartsave`.
2. **Render (App + Free Database in 1 Click):**
   - Open `https://render.com/deploy?repo=https://github.com/shaikhhasnen0721/smartsave`
   - Sign in with GitHub and click **Apply**.
   - Render automatically provisions the free `smartsave-db` database, injects `DATABASE_URL`, runs `flask --app run.py db upgrade`, and launches `smartsave-app`.
   - *(Note: Render's free PostgreSQL tier has a 30-day limit; for an external persistent free DB, swap `DATABASE_URL` to TiDB Cloud or Neon.)*

