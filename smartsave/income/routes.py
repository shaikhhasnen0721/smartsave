from datetime import timedelta
from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from smartsave.extensions import db
from smartsave.income.forms import IncomeForm
from smartsave.models import INCOME_CATEGORIES, Income
from smartsave.utils.currency import to_decimal
from smartsave.utils.dates import month_bounds, parse_date_input, today_ist

income_bp = Blueprint("income", __name__, url_prefix="/income")


@income_bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    start_str = request.args.get("start_date", "").strip()
    end_str = request.args.get("end_date", "").strip()

    query = Income.query.filter_by(user_id=current_user.id)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Income.description.ilike(pattern),
                Income.notes.ilike(pattern),
                Income.category.ilike(pattern),
            )
        )
    if category and category in INCOME_CATEGORIES:
        query = query.filter(Income.category == category)

    start_date = parse_date_input(start_str)
    end_date = parse_date_input(end_str)
    if start_date:
        query = query.filter(Income.date >= start_date)
    if end_date:
        query = query.filter(Income.date <= end_date)

    incomes = query.order_by(Income.date.desc(), Income.id.desc()).all()
    filtered_total = sum((to_decimal(i.amount) for i in incomes), Decimal("0.00"))

    # Day, Week, Month totals (Asia/Kolkata)
    today = today_ist()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    month_start, month_end = month_bounds(today.year, today.month)

    day_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Income.amount), 0))
        .filter(Income.user_id == current_user.id, Income.date == today)
        .scalar()
    )
    week_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Income.amount), 0))
        .filter(Income.user_id == current_user.id, Income.date >= week_start, Income.date <= week_end)
        .scalar()
    )
    month_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Income.amount), 0))
        .filter(Income.user_id == current_user.id, Income.date >= month_start, Income.date <= month_end)
        .scalar()
    )

    return render_template(
        "income/index.html",
        incomes=incomes,
        categories=INCOME_CATEGORIES,
        filtered_total=filtered_total,
        day_total=day_total,
        week_total=week_total,
        month_total=month_total,
        filters={
            "q": search,
            "category": category,
            "start_date": start_str,
            "end_date": end_str,
        },
    )


@income_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = IncomeForm()
    if form.validate_on_submit():
        income = Income(
            user_id=current_user.id,
            amount=to_decimal(form.amount.data),
            category=form.category.data,
            description=form.description.data.strip(),
            date=form.date.data,
            payment_method=form.payment_method.data,
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(income)
        db.session.commit()
        flash("Income record added successfully.", "success")
        return redirect(url_for("income.index"))

    return render_template("income/form.html", form=form, mode="Add")


@income_bp.route("/<int:income_id>/edit", methods=["GET", "POST"])
@login_required
def edit(income_id: int):
    income = db.session.get(Income, income_id)
    if not income:
        abort(404)
    if income.user_id != current_user.id:
        abort(403)

    form = IncomeForm(obj=income)
    if form.validate_on_submit():
        income.amount = to_decimal(form.amount.data)
        income.category = form.category.data
        income.description = form.description.data.strip()
        income.date = form.date.data
        income.payment_method = form.payment_method.data
        income.notes = (form.notes.data or "").strip() or None
        db.session.commit()
        flash("Income record updated.", "success")
        return redirect(url_for("income.index"))

    return render_template("income/form.html", form=form, mode="Edit", income=income)


@income_bp.route("/<int:income_id>/delete", methods=["POST"])
@login_required
def delete(income_id: int):
    income = db.session.get(Income, income_id)
    if not income:
        abort(404)
    if income.user_id != current_user.id:
        abort(403)

    db.session.delete(income)
    db.session.commit()
    flash("Income record deleted.", "info")
    return redirect(url_for("income.index"))
