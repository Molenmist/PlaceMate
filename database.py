import os
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(os.environ.get("PLACEMATE_DB_PATH", str(Path(__file__).resolve().parent / "placemate.db")))
PBKDF2_ITERATIONS = 600_000


@contextmanager
def get_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _hash_password(password: str, salt: bytes | None = None):
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return salt.hex(), digest.hex()


def _create_or_update_admin(conn, user_id: str, password: str):
    salt_hex, password_hash = _hash_password(password)
    conn.execute(
        """
        INSERT INTO admin_users (user_id, salt, password_hash)
        VALUES (?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            salt = excluded.salt,
            password_hash = excluded.password_hash
        """,
        (user_id, salt_hex, password_hash),
    )


def verify_admin_credentials(user_id: str, password: str) -> bool:
    if not user_id or not password:
        return False

    with get_db() as conn:
        row = conn.execute(
            "SELECT salt, password_hash FROM admin_users WHERE user_id = ?",
            (user_id.strip(),),
        ).fetchone()

    if row is None:
        # Do a dummy hash to reduce user-ID timing differences.
        _hash_password(password, b"placemate-dummy!")
        return False

    salt = bytes.fromhex(row["salt"])
    _, candidate = _hash_password(password, salt)
    return hmac.compare_digest(candidate, row["password_hash"])


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT NOT NULL,
                skills TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_name TEXT NOT NULL,
                job_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'applied',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id)
            )
        """)

        # Safe migration: add email to existing application databases.
        application_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(applications)").fetchall()
        }
        if "email" not in application_columns:
            conn.execute("ALTER TABLE applications ADD COLUMN email TEXT")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS admin_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL UNIQUE,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)

        count = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        if count == 0:
            jobs = [
                ("Junior Python Developer", "TechNova", "Chennai", "python, sql"),
                ("Data Analyst Trainee", "InsightWorks", "Hyderabad", "excel, sql, power bi"),
                ("ML Engineer Intern", "VisionAI", "Bengaluru", "python, pytorch"),
            ]
            conn.executemany(
                """
                INSERT INTO jobs (title, company, location, skills)
                VALUES (?, ?, ?, ?)
                """,
                jobs,
            )

        # Configure the admin using environment variables, never hard-code a password.
        admin_user_id = os.environ.get("ADMIN_USER_ID", "").strip()
        admin_password = os.environ.get("ADMIN_PASSWORD", "")
        if admin_user_id and admin_password:
            _create_or_update_admin(conn, admin_user_id, admin_password)


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully!")
    print("Database location:", DB_PATH)
    if os.environ.get("ADMIN_USER_ID") and os.environ.get("ADMIN_PASSWORD"):
        print("Admin account configured from environment variables.")
    else:
        print("No admin account configured. Set ADMIN_USER_ID and ADMIN_PASSWORD.")
