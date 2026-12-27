from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from smartsave.bills.forms import UpcomingBillForm
from smartsave.extensions import db
from smartsave.models import Expense, UpcomingBill
from smartsave.utils.currency import to_decimal
from smartsave.utils.dates import today_ist

bills_bp = Blueprint("bills", __name__, url_prefix="/bills")


@bills_bp.route("/")
@login_required
def index():
    status_filter = request.args.get("status", "unpaid")
    query = UpcomingBill.query.filter_by(user_id=current_user.id)
    if status_filter == "unpaid":
        query = query.filter_by(is_paid=False)
    elif status_filter == "paid":
        query = query.filter_by(is_paid=True)

    bills = query.order_by(UpcomingBill.is_paid.asc(), UpcomingBill.due_date.asc()).all()
    today = today_ist()

    unpaid_bills = UpcomingBill.query.filter_by(user_id=current_user.id, is_paid=False).all()
    total_due = sum((to_decimal(b.amount) for b in unpaid_bills), Decimal("0.00"))
    overdue_count = sum(1 for b in unpaid_bills if b.due_date < today)

    return render_template(
        "bills/index.html",
        bills=bills,
        status_filter=status_filter,
        total_due=total_due,
        overdue_count=overdue_count,
        unpaid_count=len(unpaid_bills),
        today=today,
    )


@bills_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = UpcomingBillForm()
    if form.validate_on_submit():
        bill = UpcomingBill(
            user_id=current_user.id,
            title=form.title.data.strip(),
            amount=to_decimal(form.amount.data),
            due_date=form.due_date.data,
            category=form.category.data,
            payment_method=form.payment_method.data,
            frequency=form.frequency.data,
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(bill)
        db.session.commit()
        flash("Upcoming bill scheduled.", "success")
        return redirect(url_for("bills.index"))

    return render_template("bills/form.html", form=form, mode="Add")


@bills_bp.route("/<int:bill_id>/edit", methods=["GET", "POST"])
@login_required
def edit(bill_id: int):
    bill = db.session.get(UpcomingBill, bill_id)
    if not bill:
        abort(404)
    if bill.user_id != current_user.id:
        abort(403)

    form = UpcomingBillForm(obj=bill)
    if form.validate_on_submit():
        bill.title = form.title.data.strip()
        bill.amount = to_decimal(form.amount.data)
        bill.due_date = form.due_date.data
        bill.category = form.category.data
        bill.payment_method = form.payment_method.data
        bill.frequency = form.frequency.data
        bill.notes = (form.notes.data or "").strip() or None
        db.session.commit()
        flash("Bill updated.", "success")
        return redirect(url_for("bills.index"))

    return render_template("bills/form.html", form=form, mode="Edit", bill=bill)


@bills_bp.route("/<int:bill_id>/mark-paid", methods=["POST"])
@login_required
def mark_paid(bill_id: int):
    bill = db.session.get(UpcomingBill, bill_id)
    if not bill:
        abort(404)
    if bill.user_id != current_user.id:
        abort(403)

    if not bill.is_paid:
        today = today_ist()
        bill.is_paid = True
        bill.paid_date = today

        # Optionally record as an Expense when paying the bill (default yes)
        log_expense = request.form.get("log_expense", "1") == "1"
        if log_expense:
            exp = Expense(
                user_id=current_user.id,
                title=bill.title,
                amount=to_decimal(bill.amount),
                category=bill.category,
                date=today,
                payment_method=bill.payment_method,
                description=f"Paid upcoming bill ({bill.frequency})",
            )
            db.session.add(exp)

        db.session.commit()
        flash(f"'{bill.title}' marked as paid" + (" and added to expenses." if log_expense else "."), "success")

    return redirect(url_for("bills.index"))


@bills_bp.route("/<int:bill_id>/delete", methods=["POST"])
@login_required
def delete(bill_id: int):
    bill = db.session.get(UpcomingBill, bill_id)
    if not bill:
        abort(404)
    if bill.user_id != current_user.id:
        abort(403)

    db.session.delete(bill)
    db.session.commit()
    flash("Bill deleted.", "info")
    return redirect(url_for("bills.index"))
