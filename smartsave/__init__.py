import os

from flask import Flask, jsonify, render_template
from werkzeug.middleware.proxy_fix import ProxyFix

from smartsave.config import config_by_name
from smartsave.extensions import csrf, db, login_manager, migrate
from smartsave.utils.currency import format_inr, format_inr_compact
from smartsave.utils.dates import format_date_ist, today_ist


def create_app(config_name: str | None = None) -> Flask:
    """Application factory for SmartSave – Expense & Savings Manager."""
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")
    if config_name not in config_by_name:
        config_name = "development"

    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_by_name[config_name])

    if not app.debug and not app.testing:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    # Ensure instance and upload folders exist
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Initialize Flask extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)

    # Import models so Alembic / Flask-Migrate discovers all tables
    from smartsave import models  # noqa: F401

    # Register Blueprints
    from smartsave.auth import auth_bp
    from smartsave.bills import bills_bp
    from smartsave.budgets import budgets_bp
    from smartsave.dashboard import dashboard_bp
    from smartsave.expenses import expenses_bp
    from smartsave.goals import goals_bp
    from smartsave.income import income_bp
    from smartsave.reports import reports_bp
    from smartsave.savings import savings_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(income_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(savings_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(bills_bp)
    app.register_blueprint(reports_bp)

    # Register Jinja2 filters & template globals
    app.jinja_env.filters["inr"] = format_inr
    app.jinja_env.filters["inr_compact"] = format_inr_compact
    app.jinja_env.filters["format_date"] = format_date_ist

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config["APP_NAME"],
            "app_tagline": app.config["APP_TAGLINE"],
            "currency_code": app.config["CURRENCY_CODE"],
            "currency_symbol": app.config["CURRENCY_SYMBOL"],
            "today_ist": today_ist(),
        }

    @app.route("/healthz")
    def healthz():
        return jsonify({"status": "ok", "app": app.config["APP_NAME"]}), 200

    @app.cli.command("seed-demo")
    def seed_demo_command():
        """Seed the demo INR user into the configured database."""
        from seed import seed_demo_data
        seed_demo_data()

    # Error Handlers
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    return app
