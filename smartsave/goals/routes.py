from decimal import Decimal

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from smartsave.extensions import db
from smartsave.goals.forms import GoalContributionForm, SavingGoalForm
from smartsave.models import GoalContribution, SavingGoal
from smartsave.utils.currency import to_decimal

goals_bp = Blueprint("goals", __name__, url_prefix="/goals")


@goals_bp.route("/")
@login_required
def index():
    goals = (
        SavingGoal.query.filter_by(user_id=current_user.id)
        .order_by(SavingGoal.status.asc(), SavingGoal.created_at.desc())
        .all()
    )
    total_target = sum((to_decimal(g.target_amount) for g in goals), Decimal("0.00"))
    total_saved = sum((to_decimal(g.saved_amount) for g in goals), Decimal("0.00"))
    contrib_form = GoalContributionForm()
    return render_template(
        "goals/index.html",
        goals=goals,
        total_target=total_target,
        total_saved=total_saved,
        contrib_form=contrib_form,
    )


@goals_bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    form = SavingGoalForm()
    if form.validate_on_submit():
        saved = to_decimal(form.saved_amount.data or 0)
        target = to_decimal(form.target_amount.data)
        status = "Completed" if saved >= target else form.status.data
        goal = SavingGoal(
            user_id=current_user.id,
            title=form.title.data.strip(),
            target_amount=target,
            saved_amount=saved,
            target_date=form.target_date.data,
            priority=form.priority.data,
            status=status,
            notes=(form.notes.data or "").strip() or None,
        )
        db.session.add(goal)
        db.session.commit()
        flash("Saving goal created!", "success")
        return redirect(url_for("goals.index"))

    return render_template("goals/form.html", form=form, mode="Add")


@goals_bp.route("/<int:goal_id>/edit", methods=["GET", "POST"])
@login_required
def edit(goal_id: int):
    goal = db.session.get(SavingGoal, goal_id)
    if not goal:
        abort(404)
    if goal.user_id != current_user.id:
        abort(403)

    form = SavingGoalForm(obj=goal)
    if form.validate_on_submit():
        goal.title = form.title.data.strip()
        goal.target_amount = to_decimal(form.target_amount.data)
        goal.saved_amount = to_decimal(form.saved_amount.data or 0)
        goal.target_date = form.target_date.data
        goal.priority = form.priority.data
        goal.status = "Completed" if goal.saved_amount >= goal.target_amount else form.status.data
        goal.notes = (form.notes.data or "").strip() or None
        db.session.commit()
        flash("Saving goal updated.", "success")
        return redirect(url_for("goals.index"))

    return render_template("goals/form.html", form=form, mode="Edit", goal=goal)


@goals_bp.route("/<int:goal_id>/contribute", methods=["POST"])
@login_required
def contribute(goal_id: int):
    goal = db.session.get(SavingGoal, goal_id)
    if not goal:
        abort(404)
    if goal.user_id != current_user.id:
        abort(403)

    form = GoalContributionForm()
    if form.validate_on_submit():
        amount = to_decimal(form.amount.data)
        contrib = GoalContribution(
            goal_id=goal.id,
            user_id=current_user.id,
            amount=amount,
            date=form.date.data,
            notes=(form.notes.data or "").strip() or None,
        )
        goal.saved_amount = to_decimal(goal.saved_amount) + amount
        if goal.saved_amount >= to_decimal(goal.target_amount):
            goal.status = "Completed"
        db.session.add(contrib)
        db.session.commit()
        flash(f"Added contribution to '{goal.title}'!", "success")
    else:
        flash("Please enter a valid positive contribution amount.", "danger")

    return redirect(url_for("goals.index"))


@goals_bp.route("/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id: int):
    goal = db.session.get(SavingGoal, goal_id)
    if not goal:
        abort(404)
    if goal.user_id != current_user.id:
        abort(403)

    db.session.delete(goal)
    db.session.commit()
    flash("Saving goal deleted.", "info")
    return redirect(url_for("goals.index"))
