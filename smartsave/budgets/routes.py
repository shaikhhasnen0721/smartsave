import calendar
from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from smartsave.budgets.forms import BudgetForm
from smartsave.extensions import db
from smartsave.models import Budget, Expense
from smartsave.utils.analytics import get_budget_alerts, get_effective_monthly_budget
from smartsave.utils.currency import to_decimal
from smartsave.utils.dates import month_bounds, today_ist

budgets_bp = Blueprint("budgets", __name__, url_prefix="/budgets")


@budgets_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    today = today_ist()
    month = request.args.get("month", type=int) or today.month
    year = request.args.get("year", type=int) or today.year
    if not (1 <= month <= 12):
        month = today.month

    form = BudgetForm(month=month, year=year)
    if form.validate_on_submit():
        target_month = form.month.data
        target_year = form.year.data
        existing = Budget.query.filter_by(
            user_id=current_user.id,
            month=target_month,
            year=target_year,
            category=form.category.data,
        ).first()
        if existing:
            existing.amount = to_decimal(form.amount.data)
            existing.alert_threshold = form.alert_threshold.data
            flash(f"Updated {form.category.data} budget for {calendar.month_name[target_month]} {target_year}.", "success")
        else:
            budget = Budget(
                user_id=current_user.id,
                month=target_month,
                year=target_year,
                category=form.category.data,
                amount=to_decimal(form.amount.data),
                alert_threshold=form.alert_threshold.data,
            )
            db.session.add(budget)
            flash(f"Set {form.category.data} budget for {calendar.month_name[target_month]} {target_year}.", "success")
        db.session.commit()
        return redirect(url_for("budgets.index", month=target_month, year=target_year))

    start_m, end_m = month_bounds(year, month)
    cat_rows = (
        db.session.query(Expense.category, func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == current_user.id, Expense.date >= start_m, Expense.date <= end_m)
        .group_by(Expense.category)
        .all()
    )
    spent_map = {cat: to_decimal(amt) for cat, amt in cat_rows}
    total_spent = sum(spent_map.values(), Decimal("0.00"))

    overall_limit = get_effective_monthly_budget(current_user, month, year)
    remaining_overall = overall_limit - total_spent

    if year == today.year and month == today.month:
        remaining_days = max(1, (end_m - today).days + 1)
    else:
        remaining_days = calendar.monthrange(year, month)[1]
    daily_limit = to_decimal(remaining_overall / remaining_days) if remaining_overall > 0 else Decimal("0.00")

    budgets = Budget.query.filter_by(user_id=current_user.id, month=month, year=year).all()
    budget_rows = []
    for b in budgets:
        spent = total_spent if b.category == "Overall" else spent_map.get(b.category, Decimal("0.00"))
        limit_amt = to_decimal(b.amount)
        pct = round(float(spent / limit_amt) * 100.0, 1) if limit_amt > 0 else 0.0
        status = "danger" if pct >= 100 else ("warning" if pct >= b.alert_threshold else "success")
        budget_rows.append({
            "budget": b,
            "spent": spent,
            "remaining": limit_amt - spent,
            "percent": min(pct, 100.0),
            "raw_percent": pct,
            "status": status,
        })

    alerts = get_budget_alerts(current_user, month, year)

    return render_template(
        "budgets/index.html",
        form=form,
        month=month,
        year=year,
        month_name=calendar.month_name[month],
        overall_limit=overall_limit,
        total_spent=total_spent,
        remaining_overall=remaining_overall,
        remaining_days=remaining_days,
        daily_limit=daily_limit,
        budget_rows=budget_rows,
        alerts=alerts,
        months_list=[(i, calendar.month_name[i]) for i in range(1, 13)],
    )


@budgets_bp.route("/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete(budget_id: int):
    budget = db.session.get(Budget, budget_id)
    if not budget:
        abort(404)
    if budget.user_id != current_user.id:
        abort(403)

    month, year = budget.month, budget.year
    db.session.delete(budget)
    db.session.commit()
    flash("Budget removed.", "info")
    return redirect(url_for("budgets.index", month=month, year=year))
