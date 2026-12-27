import os
from datetime import timedelta
from decimal import Decimal

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_

from smartsave.expenses.forms import ExpenseForm
from smartsave.extensions import db
from smartsave.models import EXPENSE_CATEGORIES, PAYMENT_METHODS, Expense
from smartsave.utils.currency import to_decimal
from smartsave.utils.dates import month_bounds, parse_date_input, today_ist
from smartsave.utils.uploads import delete_receipt_image, save_receipt_image

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")


@expenses_bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    payment_method = request.args.get("payment_method", "").strip()
    start_str = request.args.get("start_date", "").strip()
    end_str = request.args.get("end_date", "").strip()
    sort_by = request.args.get("sort", "date_desc").strip()

    query = Expense.query.filter_by(user_id=current_user.id)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Expense.title.ilike(pattern),
                Expense.description.ilike(pattern),
                Expense.category.ilike(pattern),
            )
        )
    if category and category in EXPENSE_CATEGORIES:
        query = query.filter(Expense.category == category)
    if payment_method and payment_method in PAYMENT_METHODS:
        query = query.filter(Expense.payment_method == payment_method)

    start_date = parse_date_input(start_str)
    end_date = parse_date_input(end_str)
    if start_date:
        query = query.filter(Expense.date >= start_date)
    if end_date:
        query = query.filter(Expense.date <= end_date)

    if sort_by == "amount_desc":
        query = query.order_by(Expense.amount.desc(), Expense.date.desc())
    elif sort_by == "amount_asc":
        query = query.order_by(Expense.amount.asc(), Expense.date.desc())
    elif sort_by == "date_asc":
        query = query.order_by(Expense.date.asc(), Expense.id.asc())
    else:
        query = query.order_by(Expense.date.desc(), Expense.id.desc())

    expenses = query.all()
    filtered_total = sum((to_decimal(e.amount) for e in expenses), Decimal("0.00"))

    today = today_ist()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    month_start, month_end = month_bounds(today.year, today.month)

    day_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == current_user.id, Expense.date == today)
        .scalar()
    )
    week_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == current_user.id, Expense.date >= week_start, Expense.date <= week_end)
        .scalar()
    )
    month_total = to_decimal(
        db.session.query(func.coalesce(func.sum(Expense.amount), 0))
        .filter(Expense.user_id == current_user.id, Expense.date >= month_start, Expense.date <= month_end)
        .scalar()
    )

    return render_template(
        "expenses/index.html",
        expenses=expenses,
        categories=EXPENSE_CATEGORIES,
        payment_methods=PAYMENT_METHODS,
        filtered_total=filtered_total,
        day_total=day_total,
        week_total=week_total,
        month_total=month_total,
        filters={
            "q": search,
            "category": category,
            "payment_method": payment_method,
            "start_date": start_str,
            "end_date": end_str,
            "sort": sort_by,
        },
    )


@expenses_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = ExpenseForm()
    if form.validate_on_submit():
        receipt_name = None
        if form.receipt.data and form.receipt.data.filename:
            receipt_name, err = save_receipt_image(form.receipt.data, current_user.id)
            if err:
                flash(err, "danger")
                return render_template("expenses/form.html", form=form, mode="Add")

        expense = Expense(
            user_id=current_user.id,
            title=form.title.data.strip(),
            amount=to_decimal(form.amount.data),
            category=form.category.data,
            date=form.date.data,
            payment_method=form.payment_method.data,
            description=(form.description.data or "").strip() or None,
            receipt_filename=receipt_name,
        )
        db.session.add(expense)
        db.session.commit()
        flash("Expense recorded successfully.", "success")
        return redirect(url_for("expenses.index"))

    return render_template("expenses/form.html", form=form, mode="Add")


@expenses_bp.route("/<int:expense_id>/edit", methods=["GET", "POST"])
@login_required
def edit(expense_id: int):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    if expense.user_id != current_user.id:
        abort(403)

    form = ExpenseForm(obj=expense)
    if form.validate_on_submit():
        if form.receipt.data and form.receipt.data.filename:
            new_name, err = save_receipt_image(form.receipt.data, current_user.id)
            if err:
                flash(err, "danger")
                return render_template("expenses/form.html", form=form, mode="Edit", expense=expense)
            delete_receipt_image(current_user.id, expense.receipt_filename)
            expense.receipt_filename = new_name

        expense.title = form.title.data.strip()
        expense.amount = to_decimal(form.amount.data)
        expense.category = form.category.data
        expense.date = form.date.data
        expense.payment_method = form.payment_method.data
        expense.description = (form.description.data or "").strip() or None
        db.session.commit()
        flash("Expense updated successfully.", "success")
        return redirect(url_for("expenses.index"))

    return render_template("expenses/form.html", form=form, mode="Edit", expense=expense)


@expenses_bp.route("/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete(expense_id: int):
    expense = db.session.get(Expense, expense_id)
    if not expense:
        abort(404)
    if expense.user_id != current_user.id:
        abort(403)

    delete_receipt_image(current_user.id, expense.receipt_filename)
    db.session.delete(expense)
    db.session.commit()
    flash("Expense deleted.", "info")
    return redirect(url_for("expenses.index"))


@expenses_bp.route("/<int:expense_id>/receipt")
@login_required
def view_receipt(expense_id: int):
    expense = db.session.get(Expense, expense_id)
    if not expense or not expense.receipt_filename:
        abort(404)
    if expense.user_id != current_user.id:
        abort(403)

    user_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], str(current_user.id))
    safe_name = os.path.basename(expense.receipt_filename)
    return send_from_directory(user_dir, safe_name)
