"""
Модуль для работы с базой данных SQLite.
Хранит пользователей, их ключи платформ и историю постов.
"""
import sqlite3
import os
from contextlib import contextmanager

# Определяем путь к БД — предпочитаем рядом с приложением, fallback в /tmp
_app_dir = os.path.dirname(os.path.abspath(__file__))
_local_db = os.path.join(_app_dir, "socialpost.db")
try:
    import sqlite3 as _sq
    _c = _sq.connect(_local_db)
    _c.execute("CREATE TABLE IF NOT EXISTS _test (x INTEGER)")
    _c.execute("DROP TABLE _test")
    _c.close()
    DB_PATH = _local_db
except Exception:
    DB_PATH = "/tmp/socialpost.db"



def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def db():
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Создаёт таблицы при первом запуске."""
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    UNIQUE NOT NULL,
            email       TEXT    UNIQUE,
            password_hash TEXT  NOT NULL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS platform_keys (
            id                      INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id                 INTEGER NOT NULL,
            platform                TEXT    NOT NULL,
            account_name            TEXT    NOT NULL,
            posting_key_encrypted   TEXT,
            access_token_encrypted  TEXT,
            extra_data              TEXT,
            is_active               INTEGER DEFAULT 1,
            created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(user_id, platform)
        );

        CREATE TABLE IF NOT EXISTS posts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL,
            title       TEXT    NOT NULL,
            body        TEXT    NOT NULL,
            tags        TEXT    DEFAULT '[]',
            image_paths TEXT    DEFAULT '[]',
            platforms   TEXT    DEFAULT '[]',
            status      TEXT    DEFAULT 'draft',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS post_results (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id       INTEGER NOT NULL,
            platform      TEXT    NOT NULL,
            status        TEXT    NOT NULL,
            result_url    TEXT,
            result_data   TEXT,
            error_message TEXT,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE
        );
        """)


# ─── Users ────────────────────────────────────────────────────────────────────

def create_user(username: str, password_hash: str, email: str | None = None) -> int:
    with db() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        return cur.lastrowid


def get_user_by_username(username: str):
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int):
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        return dict(row) if row else None


# ─── Platform Keys ────────────────────────────────────────────────────────────

def upsert_platform_key(user_id: int, platform: str, account_name: str,
                         posting_key_encrypted: str | None = None,
                         access_token_encrypted: str | None = None,
                         extra_data: str | None = None):
    with db() as conn:
        conn.execute("""
            INSERT INTO platform_keys
                (user_id, platform, account_name, posting_key_encrypted, access_token_encrypted, extra_data)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id, platform) DO UPDATE SET
                account_name            = excluded.account_name,
                posting_key_encrypted   = excluded.posting_key_encrypted,
                access_token_encrypted  = excluded.access_token_encrypted,
                extra_data              = excluded.extra_data,
                is_active               = 1
        """, (user_id, platform, account_name,
              posting_key_encrypted, access_token_encrypted, extra_data))


def get_platform_keys(user_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM platform_keys WHERE user_id = ? AND is_active = 1", (user_id,)
        ).fetchall()
        return [dict(r) for r in rows]


def get_platform_key(user_id: int, platform: str) -> dict | None:
    with db() as conn:
        row = conn.execute(
            "SELECT * FROM platform_keys WHERE user_id = ? AND platform = ? AND is_active = 1",
            (user_id, platform)
        ).fetchone()
        return dict(row) if row else None


def delete_platform_key(user_id: int, platform: str):
    with db() as conn:
        conn.execute(
            "UPDATE platform_keys SET is_active = 0 WHERE user_id = ? AND platform = ?",
            (user_id, platform)
        )


# ─── Posts ────────────────────────────────────────────────────────────────────

def create_post(user_id: int, title: str, body: str, tags: str,
                image_paths: str, platforms: str) -> int:
    with db() as conn:
        cur = conn.execute(
            """INSERT INTO posts (user_id, title, body, tags, image_paths, platforms, status)
               VALUES (?, ?, ?, ?, ?, ?, 'publishing')""",
            (user_id, title, body, tags, image_paths, platforms)
        )
        return cur.lastrowid


def update_post_status(post_id: int, status: str):
    with db() as conn:
        conn.execute("UPDATE posts SET status = ? WHERE id = ?", (status, post_id))


def add_post_result(post_id: int, platform: str, status: str,
                    result_url: str | None = None,
                    result_data: str | None = None,
                    error_message: str | None = None):
    with db() as conn:
        conn.execute(
            """INSERT INTO post_results
               (post_id, platform, status, result_url, result_data, error_message)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (post_id, platform, status, result_url, result_data, error_message)
        )


def get_user_posts(user_id: int, limit: int = 50) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM posts WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]


def get_post_results(post_id: int) -> list[dict]:
    with db() as conn:
        rows = conn.execute(
            "SELECT * FROM post_results WHERE post_id = ? ORDER BY created_at",
            (post_id,)
        ).fetchall()
        return [dict(r) for r in rows]
