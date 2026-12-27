"""Seed SmartSave with a sample demo account and realistic INR data (Asia/Kolkata)."""
from datetime import timedelta
from decimal import Decimal

from smartsave import create_app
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
from smartsave.utils.dates import today_ist


def seed_demo_data():
    app = create_app("development")
    with app.app_context():
        demo_email = "demo@smartsave.in"
        user = User.query.filter_by(email=demo_email).first()
        if user:
            print(f"Demo user already exists: {demo_email}")
            return

        today = today_ist()
        user = User(
            full_name="Aarav Sharma",
            email=demo_email,
            profile_type="Student",
            monthly_budget_default=Decimal("18000.00"),
            daily_saving_target=Decimal("150.00"),
        )
        user.set_password("SmartSave@123")
        db.session.add(user)
        db.session.flush()

        # Incomes
        incomes = [
            Income(user_id=user.id, amount=Decimal("15000.00"), category="Pocket Money", description="Monthly Allowance", date=today.replace(day=1), payment_method="Bank Transfer"),
            Income(user_id=user.id, amount=Decimal("8500.00"), category="Freelancing", description="Python Script Project", date=today - timedelta(days=5), payment_method="UPI"),
            Income(user_id=user.id, amount=Decimal("2000.00"), category="Gift", description="Festival Cash Gift", date=today - timedelta(days=32), payment_method="Cash"),
        ]
        db.session.add_all(incomes)

        # Expenses
        expenses = [
            Expense(user_id=user.id, title="Hostel Monthly Rent", amount=Decimal("6500.00"), category="Hostel & Rent", date=today.replace(day=2), payment_method="UPI"),
            Expense(user_id=user.id, title="College Canteen & Mess", amount=Decimal("2400.00"), category="Food", date=today - timedelta(days=3), payment_method="UPI"),
            Expense(user_id=user.id, title="Petrol Refill", amount=Decimal("950.00"), category="Petrol & Transport", date=today - timedelta(days=2), payment_method="UPI"),
            Expense(user_id=user.id, title="Jio Mobile Recharge", amount=Decimal("719.00"), category="Internet & Mobile Recharge", date=today - timedelta(days=1), payment_method="UPI"),
            Expense(user_id=user.id, title="Python Reference Book", amount=Decimal("680.00"), category="Education", date=today, payment_method="Debit Card"),
        ]
        db.session.add_all(expenses)

        # Daily Savings (3-day streak)
        savings = [
            DailySaving(user_id=user.id, amount=Decimal("150.00"), date=today - timedelta(days=2), saving_method="UPI AutoSave / Jar", notes="Skipped snacks"),
            DailySaving(user_id=user.id, amount=Decimal("200.00"), date=today - timedelta(days=1), saving_method="Bank Savings Account", notes="Cooked dinner"),
            DailySaving(user_id=user.id, amount=Decimal("150.00"), date=today, saving_method="Cash / Piggy Bank", notes="Daily target met"),
        ]
        db.session.add_all(savings)

        # Monthly Budgets
        budgets = [
            Budget(user_id=user.id, month=today.month, year=today.year, category="Overall", amount=Decimal("18000.00"), alert_threshold=80),
            Budget(user_id=user.id, month=today.month, year=today.year, category="Food", amount=Decimal("4000.00"), alert_threshold=80),
        ]
        db.session.add_all(budgets)

        # Saving Goals
        goals = [
            SavingGoal(user_id=user.id, title="Emergency Fund", target_amount=Decimal("25000.00"), saved_amount=Decimal("8500.00"), target_date=today + timedelta(days=120), priority="High"),
            SavingGoal(user_id=user.id, title="New Laptop Upgrade", target_amount=Decimal("55000.00"), saved_amount=Decimal("12000.00"), target_date=today + timedelta(days=240), priority="Medium"),
        ]
        db.session.add_all(goals)

        # Upcoming Bills
        bills = [
            UpcomingBill(user_id=user.id, title="Electricity Bill", amount=Decimal("850.00"), due_date=today + timedelta(days=4), category="Electricity", frequency="Monthly"),
            UpcomingBill(user_id=user.id, title="Wi-Fi Broadband", amount=Decimal("599.00"), due_date=today + timedelta(days=9), category="Internet & Mobile Recharge", frequency="Monthly"),
        ]
        db.session.add_all(bills)

        db.session.commit()
        print("Seeded SmartSave demo user: demo@smartsave.in / SmartSave@123")


if __name__ == "__main__":
    seed_demo_data()
