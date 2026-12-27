from flask import Flask
from flask_wtf import FlaskForm
from wtforms import BooleanField, DecimalField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, ValidationError

from smartsave.models import USER_PROFILE_TYPES, User


class RegistrationForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
        render_kw={"placeholder": "e.g. Aarav Sharma"},
    )
    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email(), Length(max=150)],
        render_kw={"placeholder": "aarav@example.com"},
    )
    profile_type = SelectField(
        "Profile Type",
        choices=[(p, p) for p in USER_PROFILE_TYPES],
        default="Individual",
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=6, max=128)],
        render_kw={"placeholder": "Minimum 6 characters"},
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(),
            EqualTo("password", message="Passwords must match."),
        ],
        render_kw={"placeholder": "Re-enter password"},
    )
    submit = SubmitField("Create Account")

    def validate_email(self, field):
        existing = User.query.filter_by(email=field.data.strip().lower()).first()
        if existing:
            raise ValidationError("An account with this email address already exists.")


class LoginForm(FlaskForm):
    email = StringField(
        "Email Address",
        validators=[DataRequired(), Email()],
        render_kw={"placeholder": "Enter your email"},
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired()],
        render_kw={"placeholder": "Enter your password"},
    )
    remember_me = BooleanField("Keep me signed in")
    submit = SubmitField("Sign In")


class ForgotPasswordForm(FlaskForm):
    email = StringField(
        "Registered Email Address",
        validators=[DataRequired(), Email()],
        render_kw={"placeholder": "Enter your registered email"},
    )
    submit = SubmitField("Generate Recovery Link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField(
        "New Password",
        validators=[DataRequired(), Length(min=6, max=128)],
    )
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")],
    )
    submit = SubmitField("Reset Password")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField("Current Password", validators=[DataRequired()])
    new_password = PasswordField(
        "New Password",
        validators=[DataRequired(), Length(min=6, max=128)],
    )
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[DataRequired(), EqualTo("new_password", message="Passwords must match.")],
    )
    submit = SubmitField("Update Password")


class ProfileForm(FlaskForm):
    full_name = StringField(
        "Full Name",
        validators=[DataRequired(), Length(min=2, max=120)],
    )
    profile_type = SelectField(
        "User Category",
        choices=[(p, p) for p in USER_PROFILE_TYPES],
    )
    monthly_budget_default = DecimalField(
        "Default Monthly Budget (₹)",
        validators=[DataRequired(), NumberRange(min=0, message="Budget cannot be negative.")],
        places=2,
    )
    daily_saving_target = DecimalField(
        "Daily Saving Target (₹)",
        validators=[DataRequired(), NumberRange(min=0, message="Target cannot be negative.")],
        places=2,
    )
    dark_mode = BooleanField("Enable Dark Mode by Default")
    submit = SubmitField("Save Profile Changes")
