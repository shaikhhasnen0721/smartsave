import calendar
from datetime import date, timedelta
from decimal import Decimal

import pandas as pd
from sqlalchemy import func

from smartsave.extensions import db
from smartsave.models import (
    Budget,
    DailySaving,
    Expense,
    Income,
    SavingGoal,
    UpcomingBill,
    User,
)
from smartsave.utils.currency import format_inr, to_decimal
from smartsave.utils.dates import format_date_ist, month_bounds, today_ist


def _sum_query(model, user_id: int, start_date: date | None = None, end_date: date | None = None) -> Decimal:
    query = db.session.query(func.coalesce(func.sum(model.amount), 0)).filter(model.user_id == user_id)
    if start_date is not None:
        query = query.filter(model.date >= start_date)
    if end_date is not None:
        query = query.filter(model.date <= end_date)
    result = query.scalar()
    return to_decimal(result)


def calculate_saving_streak(user_id: int, ref_date: date | None = None) -> int:
    """Count consecutive days (ending today or yesterday) with at least one DailySaving entry."""
    today = ref_date or today_ist()
    dates_rows = (
        db.session.query(DailySaving.date)
        .filter(DailySaving.user_id == user_id, DailySaving.date <= today)
        .distinct()
        .order_by(DailySaving.date.desc())
        .all()
    )
    saved_dates = {row[0] for row in dates_rows}
    if not saved_dates:
        return 0

    cursor = today if today in saved_dates else (today - timedelta(days=1))
    if cursor not in saved_dates:
        return 0

    streak = 0
    while cursor in saved_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_effective_monthly_budget(user: User, month: int, year: int) -> Decimal:
    """Return user's explicit Overall budget for month/year, or fall back to user's default monthly budget."""
    budget = Budget.query.filter_by(
        user_id=user.id, month=month, year=year, category="Overall"
    ).first()
    if budget:
        return to_decimal(budget.amount)
    return to_decimal(user.monthly_budget_default)


def calculate_financial_health_score(
    income: Decimal,
    expenses: Decimal,
    savings: Decimal,
    monthly_budget: Decimal,
    month_expenses: Decimal,
    overdue_bills_count: int,
    active_goals_progress: float,
) -> dict:
    """
    Compute Financial Health Score (0-100) from real user metrics:
    - Savings Rate (max 35 pts)
    - Budget Adherence (max 30 pts)
    - Expense-to-Income Ratio (max 20 pts)
    - Bill Discipline & Goal Momentum (max 15 pts)
    """
    score = 0
    notes = []

    # 1. Savings rate (savings / income)
    if income > 0:
        savings_rate = float(savings / income) * 100.0
        if savings_rate >= 25:
            score += 35
            notes.append("Excellent savings rate (25%+)")
        elif savings_rate >= 15:
            score += 27
            notes.append("Good savings rate (15-24%)")
        elif savings_rate >= 5:
            score += 18
            notes.append("Moderate savings rate (5-14%)")
        elif savings > 0:
            score += 10
            notes.append("Low savings rate (<5%)")
    elif savings > 0:
        score += 20
        notes.append("Savings recorded")

    # 2. Budget adherence
    if monthly_budget > 0:
        budget_used_pct = float(month_expenses / monthly_budget) * 100.0
        if budget_used_pct <= 75:
            score += 30
        elif budget_used_pct <= 95:
            score += 22
        elif budget_used_pct <= 105:
            score += 12
        else:
            score += 4
    else:
        score += 15

    # 3. Expense vs Income control
    if income > 0:
        spend_ratio = float(expenses / income) * 100.0
        if spend_ratio <= 60:
            score += 20
        elif spend_ratio <= 80:
            score += 14
        elif spend_ratio <= 100:
            score += 8
        else:
            score += 2
    elif expenses == 0:
        score += 15

    # 4. Bills & Goals
    bill_pts = 10 if overdue_bills_count == 0 else max(0, 10 - overdue_bills_count * 4)
    goal_pts = 5 if active_goals_progress >= 25 else (3 if active_goals_progress > 0 else 1)
    score += bill_pts + goal_pts

    score = max(0, min(100, int(round(score))))
    if score >= 80:
        label, badge = "Excellent", "success"
    elif score >= 60:
        label, badge = "Good", "primary"
    elif score >= 40:
        label, badge = "Fair", "warning"
    else:
        label, badge = "Needs Attention", "danger"

    return {
        "score": score,
        "label": label,
        "badge": badge,
        "notes": notes,
    }


def get_budget_alerts(user: User, month: int, year: int) -> list[dict]:
    """Generate alerts for overall and category-wise monthly budgets."""
    start_m, end_m = month_bounds(year, month)
    budgets = Budget.query.filter_by(user_id=user.id, month=month, year=year).all()

    # Aggregate month expenses by category
    cat_rows = (
        db.session.query(Expense.category, func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == user.id, Expense.date >= start_m, Expense.date <= end_m)
        .group_by(Expense.category)
        .all()
    )
    spent_by_cat = {cat: to_decimal(amt) for cat, amt in cat_rows}
    total_month_spent = sum(spent_by_cat.values(), Decimal("0.00"))

    alerts = []
    has_overall = any(b.category == "Overall" for b in budgets)

    if not has_overall and user.monthly_budget_default > 0:
        overall_amt = to_decimal(user.monthly_budget_default)
        pct = float(total_month_spent / overall_amt) * 100.0
        if pct >= 100:
            alerts.append({
                "level": "danger",
                "category": "Overall Monthly Budget",
                "message": f"You have exceeded your monthly budget of {format_inr(overall_amt)} (spent {format_inr(total_month_spent)}).",
                "percent": round(pct, 1),
            })
        elif pct >= 80:
            alerts.append({
                "level": "warning",
                "category": "Overall Monthly Budget",
                "message": f"You have used {round(pct, 1)}% of your monthly budget ({format_inr(total_month_spent)} of {format_inr(overall_amt)}).",
                "percent": round(pct, 1),
            })

    for b in budgets:
        limit_amt = to_decimal(b.amount)
        if limit_amt <= 0:
            continue
        spent = total_month_spent if b.category == "Overall" else spent_by_cat.get(b.category, Decimal("0.00"))
        pct = float(spent / limit_amt) * 100.0
        label = "Overall Monthly Budget" if b.category == "Overall" else f"{b.category} Budget"
        if pct >= 100:
            alerts.append({
                "level": "danger",
                "category": label,
                "message": f"{label} exceeded: {format_inr(spent)} spent vs {format_inr(limit_amt)} limit ({round(pct, 1)}%).",
                "percent": round(pct, 1),
            })
        elif pct >= b.alert_threshold:
            alerts.append({
                "level": "warning",
                "category": label,
                "message": f"{label} reached {round(pct, 1)}%: {format_inr(spent)} of {format_inr(limit_amt)} used.",
                "percent": round(pct, 1),
            })

    return alerts


def generate_saving_recommendations(
    user: User,
    period_income: Decimal,
    period_expenses: Decimal,
    period_savings: Decimal,
    remaining_budget: Decimal,
    daily_spending_limit: Decimal,
    category_breakdown: list[dict],
    streak: int,
) -> list[dict]:
    """Generate dynamic, data-driven personal finance recommendations in INR."""
    recs = []

    if period_income > 0:
        savings_rate = float(period_savings / period_income) * 100.0
        if savings_rate < 20:
            target_extra = to_decimal(period_income * Decimal("0.20") - period_savings)
            recs.append({
                "icon": "bi-piggy-bank",
                "color": "success",
                "title": "Boost Your 20% Savings Target",
                "detail": f"Your savings rate is {savings_rate:.1f}%. Saving {format_inr(target_extra)} more brings you to the 20% benchmark.",
            })
        else:
            recs.append({
                "icon": "bi-award",
                "color": "success",
                "title": "Strong Saving Discipline",
                "detail": f"Great job! You are saving {savings_rate:.1f}% of your income in this period.",
            })

    if category_breakdown:
        top_cat = category_breakdown[0]
        if period_expenses > 0 and (top_cat["amount"] / float(period_expenses)) >= 0.35:
            potential_save = to_decimal(Decimal(str(top_cat["amount"])) * Decimal("0.10"))
            recs.append({
                "icon": "bi-graph-down-arrow",
                "color": "warning",
                "title": f"High Spending on {top_cat['category']}",
                "detail": f"{top_cat['category']} accounts for {top_cat['share']}% of expenses. Cutting it by 10% saves {format_inr(potential_save)}.",
            })

    if remaining_budget <= 0:
        recs.append({
            "icon": "bi-exclamation-triangle",
            "color": "danger",
            "title": "Monthly Budget Exhausted",
            "detail": "Pause non-essential purchases and review recurring expenses before month-end.",
        })
    else:
        recs.append({
            "icon": "bi-calendar-check",
            "color": "primary",
            "title": "Safe Daily Spending Limit",
            "detail": f"Stay within {format_inr(daily_spending_limit)}/day for the rest of the month to remain inside your budget.",
        })

    if streak == 0:
        recs.append({
            "icon": "bi-fire",
            "color": "warning",
            "title": "Start a Daily Saving Streak",
            "detail": f"Save at least {format_inr(user.daily_saving_target)} today to begin building a consistent daily saving habit.",
        })
    elif streak >= 3:
        recs.append({
            "icon": "bi-fire",
            "color": "success",
            "title": f"{streak}-Day Saving Streak Active",
            "detail": "Keep your streak alive with a quick daily deposit into your emergency jar or savings goal.",
        })

    return recs[:4]


def get_monthly_trend_series(user_id: int, months: int = 6, ref_date: date | None = None) -> dict:
    """Return last N months labels and Income/Expense/Savings totals for Chart.js."""
    today = ref_date or today_ist()
    labels = []
    income_series = []
    expense_series = []
    savings_series = []

    # Build chronological list of (year, month)
    ym_list = []
    y, m = today.year, today.month
    for _ in range(months):
        ym_list.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    ym_list.reverse()

    for year_val, month_val in ym_list:
        start_m, end_m = month_bounds(year_val, month_val)
        labels.append(f"{calendar.month_abbr[month_val]} {year_val}")
        income_series.append(float(_sum_query(Income, user_id, start_m, end_m)))
        expense_series.append(float(_sum_query(Expense, user_id, start_m, end_m)))
        savings_series.append(float(_sum_query(DailySaving, user_id, start_m, end_m)))

    return {
        "labels": labels,
        "income": income_series,
        "expenses": expense_series,
        "savings": savings_series,
    }


def get_dashboard_data(user: User, start_date: date, end_date: date) -> dict:
    """Compute all real-time financial summary cards, charts, alerts, and recommendations."""
    today = today_ist()
    month_start, month_end = month_bounds(today.year, today.month)

    # Period-filtered totals
    period_income = _sum_query(Income, user.id, start_date, end_date)
    period_expenses = _sum_query(Expense, user.id, start_date, end_date)
    period_savings = _sum_query(DailySaving, user.id, start_date, end_date)

    # All-time available balance = all income - all expenses - all goal/daily savings allocated or total income - expenses
    all_income = _sum_query(Income, user.id)
    all_expenses = _sum_query(Expense, user.id)
    all_savings = _sum_query(DailySaving, user.id)
    available_balance = all_income - all_expenses - all_savings

    # Monthly budget & remaining budget (always current month in Asia/Kolkata)
    monthly_budget = get_effective_monthly_budget(user, today.year if False else today.month, today.year)
    current_month_income = _sum_query(Income, user.id, month_start, month_end)
    current_month_expenses = _sum_query(Expense, user.id, month_start, month_end)
    current_month_savings = _sum_query(DailySaving, user.id, month_start, month_end)
    remaining_budget = monthly_budget - current_month_expenses

    remaining_days = max(1, (month_end - today).days + 1)
    daily_spending_limit = (
        to_decimal(remaining_budget / remaining_days) if remaining_budget > 0 else Decimal("0.00")
    )

    # Daily saving progress (today vs target)
    today_saved = _sum_query(DailySaving, user.id, today, today)
    daily_target = to_decimal(user.daily_saving_target)
    daily_saving_pct = (
        min(round(float(today_saved / daily_target) * 100.0, 1), 100.0) if daily_target > 0 else 0.0
    )
    streak = calculate_saving_streak(user.id, today)

    # Category-wise expense breakdown for selected range
    cat_rows = (
        db.session.query(Expense.category, func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == user.id, Expense.date >= start_date, Expense.date <= end_date)
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
        .all()
    )
    total_exp_float = float(period_expenses) if period_expenses > 0 else 0.0
    category_breakdown = []
    for cat, amt in cat_rows:
        amt_f = float(to_decimal(amt))
        share = round((amt_f / total_exp_float) * 100.0, 1) if total_exp_float > 0 else 0.0
        category_breakdown.append({"category": cat, "amount": amt_f, "share": share})

    # Recent transactions (combine last 10 across Income, Expense, DailySaving)
    recent_incomes = (
        Income.query.filter_by(user_id=user.id).order_by(Income.date.desc(), Income.id.desc()).limit(5).all()
    )
    recent_expenses = (
        Expense.query.filter_by(user_id=user.id).order_by(Expense.date.desc(), Expense.id.desc()).limit(6).all()
    )
    recent_savings = (
        DailySaving.query.filter_by(user_id=user.id).order_by(DailySaving.date.desc(), DailySaving.id.desc()).limit(4).all()
    )

    recent_transactions = []
    for inc in recent_incomes:
        recent_transactions.append({
            "type": "income",
            "title": inc.description,
            "category": inc.category,
            "amount": inc.amount,
            "date": inc.date,
            "payment_method": inc.payment_method,
            "id": inc.id,
        })
    for exp in recent_expenses:
        recent_transactions.append({
            "type": "expense",
            "title": exp.title,
            "category": exp.category,
            "amount": exp.amount,
            "date": exp.date,
            "payment_method": exp.payment_method,
            "id": exp.id,
        })
    for sav in recent_savings:
        recent_transactions.append({
            "type": "saving",
            "title": sav.notes or "Daily Saving",
            "category": sav.saving_method,
            "amount": sav.amount,
            "date": sav.date,
            "payment_method": sav.saving_method,
            "id": sav.id,
        })
    recent_transactions.sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    recent_transactions = recent_transactions[:8]

    # Upcoming unpaid bills
    upcoming_bills = (
        UpcomingBill.query.filter_by(user_id=user.id, is_paid=False)
        .order_by(UpcomingBill.due_date.asc())
        .limit(5)
        .all()
    )
    overdue_bills_count = sum(1 for b in upcoming_bills if b.due_date < today)

    # Saving goals
    saving_goals = (
        SavingGoal.query.filter_by(user_id=user.id)
        .order_by(SavingGoal.status.asc(), SavingGoal.created_at.desc())
        .limit(4)
        .all()
    )
    active_goals = [g for g in saving_goals if g.status == "Active"]
    avg_goal_progress = (
        sum(g.progress_percent for g in active_goals) / len(active_goals) if active_goals else 0.0
    )

    health_score = calculate_financial_health_score(
        income=period_income,
        expenses=period_expenses,
        savings=period_savings,
        monthly_budget=monthly_budget,
        month_expenses=current_month_expenses,
        overdue_bills_count=overdue_bills_count,
        active_goals_progress=avg_goal_progress,
    )

    budget_alerts = get_budget_alerts(user, today.month, today.year)
    recommendations = generate_saving_recommendations(
        user=user,
        period_income=period_income,
        period_expenses=period_expenses,
        period_savings=period_savings,
        remaining_budget=remaining_budget,
        daily_spending_limit=daily_spending_limit,
        category_breakdown=category_breakdown,
        streak=streak,
    )

    monthly_trend = get_monthly_trend_series(user.id, months=6, ref_date=today)

    return {
        "cards": {
            "total_income": period_income,
            "total_expenses": period_expenses,
            "total_savings": period_savings,
            "available_balance": available_balance,
            "monthly_budget": monthly_budget,
            "remaining_budget": remaining_budget,
            "daily_spending_limit": daily_spending_limit,
            "today_saved": today_saved,
            "daily_target": daily_target,
            "daily_saving_pct": daily_saving_pct,
            "saving_streak": streak,
            "health_score": health_score,
        },
        "monthly_summary": {
            "month_label": today.strftime("%B %Y"),
            "income": current_month_income,
            "expenses": current_month_expenses,
            "savings": current_month_savings,
            "net_cashflow": current_month_income - current_month_expenses,
            "budget_used_pct": round(
                float(current_month_expenses / monthly_budget) * 100.0, 1
            ) if monthly_budget > 0 else 0.0,
            "remaining_days": remaining_days,
            "daily_spending_limit": daily_spending_limit,
        },
        "charts": {
            "monthly_trend": monthly_trend,
            "category_labels": [c["category"] for c in category_breakdown],
            "category_values": [c["amount"] for c in category_breakdown],
        },
        "category_breakdown": category_breakdown,
        "recent_transactions": recent_transactions,
        "upcoming_bills": upcoming_bills,
        "saving_goals": saving_goals,
        "budget_alerts": budget_alerts,
        "recommendations": recommendations,
        "today": today,
    }


def build_financial_dataframes(user_id: int, start_date: date | None = None, end_date: date | None = None) -> dict:
    """Build Pandas DataFrames and habit insights for Reports & Exports."""
    inc_q = Income.query.filter_by(user_id=user_id)
    exp_q = Expense.query.filter_by(user_id=user_id)
    sav_q = DailySaving.query.filter_by(user_id=user_id)

    if start_date:
        inc_q = inc_q.filter(Income.date >= start_date)
        exp_q = exp_q.filter(Expense.date >= start_date)
        sav_q = sav_q.filter(DailySaving.date >= start_date)
    if end_date:
        inc_q = inc_q.filter(Income.date <= end_date)
        exp_q = exp_q.filter(Expense.date <= end_date)
        sav_q = sav_q.filter(DailySaving.date <= end_date)

    incomes = inc_q.order_by(Income.date.desc()).all()
    expenses = exp_q.order_by(Expense.date.desc()).all()
    savings = sav_q.order_by(DailySaving.date.desc()).all()

    inc_df = pd.DataFrame([
        {
            "Date": format_date_ist(i.date),
            "Category": i.category,
            "Description": i.description,
            "Payment Method": i.payment_method,
            "Amount (INR)": float(i.amount),
            "Notes": i.notes or "",
        }
        for i in incomes
    ])
    exp_df = pd.DataFrame([
        {
            "Date": format_date_ist(e.date),
            "Title": e.title,
            "Category": e.category,
            "Payment Method": e.payment_method,
            "Amount (INR)": float(e.amount),
            "Description": e.description or "",
        }
        for e in expenses
    ])
    sav_df = pd.DataFrame([
        {
            "Date": format_date_ist(s.date),
            "Method": s.saving_method,
            "Amount (INR)": float(s.amount),
            "Notes": s.notes or "",
        }
        for s in savings
    ])

    # Habit analytics using Pandas
    habits = {
        "total_income": float(inc_df["Amount (INR)"].sum()) if not inc_df.empty else 0.0,
        "total_expense": float(exp_df["Amount (INR)"].sum()) if not exp_df.empty else 0.0,
        "total_savings": float(sav_df["Amount (INR)"].sum()) if not sav_df.empty else 0.0,
        "expense_count": len(exp_df),
        "avg_expense": float(exp_df["Amount (INR)"].mean()) if not exp_df.empty else 0.0,
        "max_expense": float(exp_df["Amount (INR)"].max()) if not exp_df.empty else 0.0,
        "top_category": None,
        "top_payment_method": None,
        "weekend_vs_weekday": {"weekday": 0.0, "weekend": 0.0},
        "category_summary": [],
    }

    if not exp_df.empty:
        cat_grp = (
            exp_df.groupby("Category")["Amount (INR)"]
            .agg(["sum", "count", "mean"])
            .sort_values("sum", ascending=False)
        )
        habits["top_category"] = cat_grp.index[0]
        habits["category_summary"] = [
            {
                "category": idx,
                "total": round(float(row["sum"]), 2),
                "count": int(row["count"]),
                "average": round(float(row["mean"]), 2),
            }
            for idx, row in cat_grp.iterrows()
        ]
        pm_grp = exp_df.groupby("Payment Method")["Amount (INR)"].sum().sort_values(ascending=False)
        habits["top_payment_method"] = pm_grp.index[0]

        # Weekday vs Weekend spending
        weekday_sum = sum(float(e.amount) for e in expenses if e.date.weekday() < 5)
        weekend_sum = sum(float(e.amount) for e in expenses if e.date.weekday() >= 5)
        habits["weekend_vs_weekday"] = {"weekday": round(weekday_sum, 2), "weekend": round(weekend_sum, 2)}

    return {
        "income_df": inc_df,
        "expense_df": exp_df,
        "saving_df": sav_df,
        "habits": habits,
    }
