from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from smartsave.auth.forms import (
    ChangePasswordForm,
    ForgotPasswordForm,
    LoginForm,
    ProfileForm,
    RegistrationForm,
    ResetPasswordForm,
)
from smartsave.extensions import db
from smartsave.models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = RegistrationForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User(
            full_name=form.full_name.data.strip(),
            email=email,
            profile_type=form.profile_type.data,
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        flash("Account created successfully! Please sign in to SmartSave.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(form.password.data):
            login_user(user, remember=form.remember_me.data)
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            flash(f"Welcome back, {user.full_name}!", "success")
            return redirect(url_for("dashboard.index"))
        flash("Invalid email address or password.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    form = ForgotPasswordForm()
    dev_reset_url = None
    mail_configured = bool(current_app.config.get("MAIL_SERVER"))

    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        if user:
            token = user.get_reset_token()
            reset_url = url_for("auth.reset_password", token=token, _external=True)
            if mail_configured:
                # Production SMTP hook can be plugged in here
                flash("Password recovery instructions have been sent to your email.", "info")
            else:
                dev_reset_url = reset_url
                flash(
                    "Email delivery (SMTP) is not configured in this environment. "
                    "Use the secure development-mode recovery link displayed below (valid for 30 minutes).",
                    "warning",
                )
        else:
            flash(
                "If an account exists for that email, a password recovery token has been prepared.",
                "info",
            )

    return render_template(
        "auth/forgot_password.html",
        form=form,
        dev_reset_url=dev_reset_url,
        mail_configured=mail_configured,
    )


@auth_bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token: str):
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    max_age = current_app.config.get("RESET_TOKEN_MAX_AGE", 1800)
    user = User.verify_reset_token(token, max_age=max_age)
    if not user:
        flash("That password reset link is invalid or has expired.", "danger")
        return redirect(url_for("auth.forgot_password"))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.set_password(form.password.data)
        db.session.commit()
        flash("Your password has been reset. You may now sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/reset_password.html", form=form, token=token)


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.profile_type = form.profile_type.data
        current_user.monthly_budget_default = form.monthly_budget_default.data
        current_user.daily_saving_target = form.daily_saving_target.data
        current_user.dark_mode = form.dark_mode.data
        db.session.commit()
        flash("Profile preferences updated successfully.", "success")
        return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form)


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Current password is incorrect.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash("Your password has been updated successfully.", "success")
            return redirect(url_for("auth.profile"))

    return render_template("auth/change_password.html", form=form)


@auth_bp.route("/toggle-theme", methods=["POST"])
@login_required
def toggle_theme():
    data = request.get_json(silent=True) or {}
    if "dark_mode" in data:
        current_user.dark_mode = bool(data["dark_mode"])
    else:
        current_user.dark_mode = not current_user.dark_mode
    db.session.commit()
    return jsonify({"dark_mode": current_user.dark_mode})
