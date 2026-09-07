import sqlite3, os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')

# Notification types: info | trade_open | trade_win | trade_loss | warning


def ensure_table():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS notifications (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    INTEGER,
        type       TEXT    DEFAULT 'info',
        title      TEXT    NOT NULL,
        body       TEXT    DEFAULT '',
        link       TEXT,
        is_read    INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    conn.close()


def push(title: str, body: str = '', type_: str = 'info', link: str = None, user_id: int = None):
    """Insert a notification. user_id=None means broadcast to all users."""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            'INSERT INTO notifications (user_id, type, title, body, link) VALUES (?, ?, ?, ?, ?)',
            (user_id, type_, title, body or '', link)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def push_bilingual(user_id: int, en: dict, de: dict, type_: str = 'info', link: str = None) -> None:
    """Push a per-user notification worded in the user's stored ACCOUNT
    language (users.preferred_language) — same precedent as
    app.report_pdf's PDF language and app.routes' verification-email
    language: an account-level preference, not the current page's lang
    toggle/session. en/de are {'title': str, 'body': str}. Never raises
    (matches push()'s own swallow-everything contract) — a lookup failure
    just falls back to English."""
    lang = 'en'
    try:
        from app.auth import get_user
        u = get_user(user_id)
        if u and u.get('preferred_language') == 'de':
            lang = 'de'
    except Exception:
        pass
    text = de if lang == 'de' else en
    push(title=text.get('title', ''), body=text.get('body', ''), type_=type_, link=link, user_id=user_id)


def get_recent(user_id: int, limit: int = 20) -> list[dict]:
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            '''SELECT * FROM notifications
               WHERE user_id IS NULL OR user_id = ?
               ORDER BY created_at DESC LIMIT ?''',
            (user_id, limit)
        ).fetchall()
        conn.close()
        return [dict(r) for r in rows]
    except Exception:
        return []


def count_unread(user_id: int) -> int:
    try:
        conn = sqlite3.connect(DB_PATH)
        n = conn.execute(
            '''SELECT COUNT(*) FROM notifications
               WHERE (user_id IS NULL OR user_id = ?) AND is_read = 0''',
            (user_id,)
        ).fetchone()[0]
        conn.close()
        return n
    except Exception:
        return 0


def mark_all_read(user_id: int):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            '''UPDATE notifications SET is_read = 1
               WHERE (user_id IS NULL OR user_id = ?) AND is_read = 0''',
            (user_id,)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass


def mark_read(notif_id: int, user_id: int):
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            '''UPDATE notifications SET is_read = 1
               WHERE id = ? AND (user_id IS NULL OR user_id = ?)''',
            (notif_id, user_id)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass
