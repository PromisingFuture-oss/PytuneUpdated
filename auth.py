from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
import secrets
import hashlib
from pathlib import Path
from typing import Optional, Tuple


DEFAULT_ITERATIONS = 200_000
DB_FILENAME = "app.db"


@dataclass(frozen=True)
class User:
    id: int
    username: str
    created_at: str


def get_db_path(base: Optional[Path] = None) -> Path:
    base = Path(base) if base else Path.cwd()
    return base / DB_FILENAME


def initialize_database(db_path: Path | str) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                iterations INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username ON users(username);")
        conn.commit()


def _hash_password(password: str, salt: Optional[bytes] = None, iterations: int = DEFAULT_ITERATIONS) -> Tuple[str, str, int]:
    """Return (hex_hash, hex_salt, iterations) using PBKDF2-HMAC-SHA256.

    Salt is randomly generated if not provided.
    """
    if salt is None:
        salt = secrets.token_bytes(16)
    elif isinstance(salt, str):  # hex string to bytes
        salt = bytes.fromhex(salt)

    pw_bytes = password.encode("utf-8")
    dk = hashlib.pbkdf2_hmac("sha256", pw_bytes, salt, iterations)
    return dk.hex(), salt.hex(), iterations


def create_user(db_path: Path | str, username: str, password: str) -> User:
    username = username.strip()
    if not username:
        raise ValueError("Username required")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters")

    pwh, salt_hex, iters = _hash_password(password)
    now = datetime.utcnow().isoformat(timespec="seconds") + "Z"

    with sqlite3.connect(db_path) as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users(username, password_hash, salt, iterations, created_at) VALUES (?,?,?,?,?)",
                (username, pwh, salt_hex, iters, now),
            )
            conn.commit()
        except sqlite3.IntegrityError as e:
            # Likely UNIQUE violation
            raise ValueError("Username already exists") from e

        user_id = cur.lastrowid
        return User(id=user_id, username=username, created_at=now)


def verify_user(db_path: Path | str, username: str, password: str) -> bool:
    username = username.strip()
    if not username:
        return False
    with sqlite3.connect(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, password_hash, salt, iterations FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if not row:
        return False

    _id, _username, stored_hash, salt_hex, iters = row
    calc_hash, _, _ = _hash_password(password, salt_hex, int(iters))
    # constant-time compare
    return secrets.compare_digest(stored_hash, calc_hash)


def user_exists(db_path: Path | str, username: str) -> bool:
    username = username.strip()
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone()
    return bool(row)


def has_any_user(db_path: Path | str) -> bool:
    """Return True if at least one user exists in the database."""
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone()
    return bool(row)
