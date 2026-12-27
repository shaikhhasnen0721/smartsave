import os
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def normalize_database_url(url: str) -> str:
    """Normalize MySQL and PostgreSQL URLs for SQLAlchemy drivers."""
    url = url.strip()
    if url.startswith("mysql://"):
        url = "mysql+pymysql://" + url[len("mysql://"):]
    elif url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    if url.startswith("mysql+pymysql://") and "charset=" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}charset=utf8mb4"
    return url


def _build_engine_options(uri: str) -> dict:
    """Build SQLAlchemy engine options including optional TLS for cloud MySQL (e.g. TiDB Cloud)."""
    options: dict = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }
    if uri.startswith("mysql+pymysql://") and (
        "tidbcloud.com" in uri or os.environ.get("DATABASE_SSL", "").lower() == "true"
    ):
        ca_path = os.environ.get("DATABASE_SSL_CA", "/etc/ssl/certs/ca-certificates.crt")
        if os.path.exists(ca_path):
            options["connect_args"] = {
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
                "ssl_ca": ca_path,
            }
    return options


def _build_mysql_uri() -> str:
    """Build MySQL SQLAlchemy URI from environment variables."""
    if os.environ.get("DATABASE_URL"):
        return normalize_database_url(os.environ["DATABASE_URL"])
    host = os.environ.get("MYSQL_HOST", "127.0.0.1")
    port = os.environ.get("MYSQL_PORT", "3306")
    user = os.environ.get("MYSQL_USER", "root")
    password = os.environ.get("MYSQL_PASSWORD", "")
    database = os.environ.get("MYSQL_DATABASE", "smartsave_db")
    auth = f"{user}:{password}" if password else user
    return f"mysql+pymysql://{auth}@{host}:{port}/{database}?charset=utf8mb4"


class Config:
    """Base application configuration."""

    APP_NAME = "SmartSave"
    APP_TAGLINE = "Expense & Savings Manager"
    SECRET_KEY = os.environ.get("SECRET_KEY", "smartsave-dev-secret-key-change-in-prod")

    # Localization defaults: INR & Asia/Kolkata & DD-MM-YYYY
    CURRENCY_CODE = "INR"
    CURRENCY_SYMBOL = "₹"
    TIMEZONE = "Asia/Kolkata"
    DATE_FORMAT = "%d-%m-%Y"

    # Database
    SQLALCHEMY_DATABASE_URI = _build_mysql_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = _build_engine_options(SQLALCHEMY_DATABASE_URI)

    # Session & CSRF security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=14)
    REMEMBER_COOKIE_HTTPONLY = True
    WTF_CSRF_ENABLED = True

    # File uploads (receipt images)
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "instance", "uploads")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload
    ALLOWED_RECEIPT_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Password reset token expiry (seconds)
    RESET_TOKEN_MAX_AGE = 1800  # 30 minutes

    # Optional Mail configuration
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "").strip()
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "").strip()
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "").strip()
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@smartsave.local")


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "instance", "test_uploads")


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
