import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    # Local SQLite database. No PostgreSQL server is required.
    DATABASE_PATH = os.path.join(BASE_DIR, "data", "safeguard.db")
    SECRET_KEY = os.environ.get(
        "SECRET_KEY",
        "safeguard-ai-demo-secret-key-change-in-production"
    )
    # Override this on hosted deployments before the database is first created.
    ADMIN_PASSWORD = os.environ.get("SAFEGUARDAI_ADMIN_PASSWORD", "admin123")
