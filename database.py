import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "placement.db"


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_db_connection()
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            branch TEXT NOT NULL,
            cgpa REAL NOT NULL CHECK (cgpa >= 0 AND cgpa <= 10),
            active_backlogs INTEGER NOT NULL CHECK (active_backlogs >= 0),
            graduation_year INTEGER NOT NULL,
            registration_date TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    admin_columns = {
        row["name"]
        for row in connection.execute("PRAGMA table_info(admins)").fetchall()
    }
    if "full_name" not in admin_columns:
        connection.execute("ALTER TABLE admins ADD COLUMN full_name TEXT")
    if "email" not in admin_columns:
        connection.execute("ALTER TABLE admins ADD COLUMN email TEXT")

    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_admins_username_lower "
        "ON admins(LOWER(username))"
    )
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_admins_email_lower "
        "ON admins(LOWER(email)) WHERE email IS NOT NULL"
    )
    connection.commit()
    connection.close()