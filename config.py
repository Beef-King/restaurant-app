import os

class Config:
    # Never hardcode secrets — read them from environment variables.
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-key-change-me")

    # Example format for Postgres:
    # postgresql://username:password@host:port/database_name
    #
    # Locally this points at a Postgres instance on your machine.
    # On AWS, you will set DATABASE_URL as an environment variable
    # pointing at your RDS endpoint instead — no code changes needed.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/restaurant_db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Simple single-admin password for the menu admin page.
    # Change this via env var — never leave the default in production.
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "changeme")
