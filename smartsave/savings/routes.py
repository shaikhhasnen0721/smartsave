from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from smartsave.extensions import db
from smartsave.models import DailySaving
from smartsave.savings.forms import DailySavingForm
from smartsave.utils.analytics import calculate_saving_streak
from smartsave.utils.currency import to_decimal
from smartsave.utils.dates import month_bounds, parse_date_input, today_ist

savings_bp = Blueprint("savings", __name__, url_prefix="/savings")


@savings_bp.route("/")
@login_required
def index():
    start_str = request.args.get("start_date", "").strip()
    end_str = request.args.get("end_date", "").strip()

    query = DailySaving.query.filter_by(user_id=current_user.id)
    start_date = parse_date_input(start_str)
    end_date = parse_date_input(end_str)
    if start_date:
        query = query.filter(DailySaving.date >= start_date)
    if end_date:
        query = query.filter(DailySaving.date <= end_date)

    savings = query.order_by(DailySaving.date.desc(), DailySaving.id.desc()).all()
    filtered_total = sum((to_decimal(s.amount) for s in savings), Decimal("0.00"))

    today = today_ist()
    month_start, month_end = month_bounds(today.year, today.month)

    today_total = to_decimal(
        db.session.query(func.coalesce(func.sum(DailySaving.amount), 0))
        .filter(DailySaving.user_id == current_user.id, DailySaving.date == today)
        .scalar()
    )
    month_total = to_decimal(
        db.session.query(func.coalesce(func.sum(DailySaving.amount), 0))
        .filter(DailySaving.user_id == current_user.id, DailySaving.date >= month_start, DailySaving.date <= month_end)
        .scalar()
    )
    all_time_total = to_decimal(
        db.session.query(func.coalesce(func.sum(DailySaving.amount), 0))
        .filter(DailySaving.user_id == current_user.id)
        .scalar()
    )

    target = to_decimal(current_user.daily_saving_target)
    today_pct = min(round(float(today_total / target) * 100.0, 1), 100.0) if target > 0 else 0.0
    streak = calculate_saving_streak(current_user.id, today)

    return render_template(
        "savings/index.html",
        savings=savings,
        filtered_total=filtered_total,
        today_total=today_total,
        month_total=month_total,
        all_time_total=all_time_total,
        daily_target=target,
        today_pct=today_pct,
        streak=streak,
        filters={"start_date": start_str, "end_date": end_str},
    )


@savings_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = DailySavingForm()
    if form.validate_on_submit():
        entry = DailySaving(
            user_id=current_user.id,
            amount=to_decimal(form.amount.data),
            date=form.date.data,
            saving_method=form.saving_method.data,
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(entry)
        db.session.commit()
        flash("Daily saving recorded! Keep building your habit.", "success")
        return redirect(url_for("savings.index"))

    return render_template("savings/form.html", form=form, mode="Add")


@savings_bp.route("/<int:saving_id>/edit", methods=["GET", "POST"])
@login_required
def edit(saving_id: int):
    entry = db.session.get(DailySaving, saving_id)
    if not entry:
        abort(404)
    if entry.user_id != current_user.id:
        abort(403)

    form = DailySavingForm(obj=entry)
    if form.validate_on_submit():
        entry.amount = to_decimal(form.amount.data)
        entry.date = form.date.data
        entry.saving_method = form.saving_method.data
        entry.notes = (form.notes.data or "").strip() or None
        db.session.commit()
        flash("Saving entry updated.", "success")
        return redirect(url_for("savings.index"))

    return render_template("savings/form.html", form=form, mode="Edit", entry=entry)


@savings_bp.route("/<int:saving_id>/delete", methods=["POST"])
@login_required
def delete(saving_id: int):
    entry = db.session.get(DailySaving, saving_id)
    if not entry:
        abort(404)
    if entry.user_id != current_user.id:
        abort(403)

    db.session.delete(entry)
    db.session.commit()
    flash("Saving entry deleted.", "info")
    return redirect(url_for("savings.index"))
