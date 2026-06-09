import sqlite3, os, secrets, smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH  = os.path.join(BASE_DIR, 'data', 'users.db')


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
        id                  INTEGER PRIMARY KEY AUTOINCREMENT,
        username            TEXT    UNIQUE NOT NULL,
        email               TEXT    UNIQUE NOT NULL,
        password_hash       TEXT    NOT NULL,
        email_verified      INTEGER DEFAULT 0,
        verification_token  TEXT,
        token_expires_at    TIMESTAMP,
        created_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    conn.commit()
    # Migrate existing DBs that don't have the new columns yet
    for col, defn in [
        ('email_verified',     'INTEGER DEFAULT 0'),
        ('verification_token', 'TEXT'),
        ('token_expires_at',   'TIMESTAMP'),
    ]:
        try:
            conn.execute(f'ALTER TABLE users ADD COLUMN {col} {defn}')
            conn.commit()
        except sqlite3.OperationalError:
            pass  # column already exists
    conn.close()


def get_secret_key():
    key_file = os.path.join(BASE_DIR, 'data', '.secret_key')
    os.makedirs(os.path.dirname(key_file), exist_ok=True)
    if os.path.exists(key_file):
        with open(key_file) as f:
            return f.read().strip()
    key = secrets.token_hex(32)
    with open(key_file, 'w') as f:
        f.write(key)
    return key


def _new_token():
    return secrets.token_urlsafe(32)

def _token_expiry():
    return datetime.utcnow() + timedelta(hours=24)


def create_user(username, email, password):
    token   = _new_token()
    expires = _token_expiry()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            '''INSERT INTO users
               (username, email, password_hash, email_verified, verification_token, token_expires_at)
               VALUES (?, ?, ?, 0, ?, ?)''',
            (username.strip(), email.strip().lower(),
             generate_password_hash(password), token, expires)
        )
        conn.commit()
        return {'ok': True, 'token': token, 'email': email.strip().lower()}
    except sqlite3.IntegrityError as e:
        msg = str(e)
        if 'email' in msg:
            return {'ok': False, 'error': 'Email already registered'}
        return {'ok': False, 'error': 'Username already taken'}
    finally:
        conn.close()


def verify_email_token(token):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute(
        'SELECT * FROM users WHERE verification_token = ?', (token,)
    ).fetchone()
    if not user:
        conn.close()
        return None
    if user['token_expires_at']:
        try:
            exp = datetime.fromisoformat(str(user['token_expires_at']))
            if datetime.utcnow() > exp:
                conn.close()
                return 'expired'
        except Exception:
            pass
    conn.execute(
        'UPDATE users SET email_verified = 1, verification_token = NULL, token_expires_at = NULL WHERE id = ?',
        (user['id'],)
    )
    conn.commit()
    conn.close()
    return dict(user)


def new_verification_token(email):
    """Issue a fresh token (for resend-verification)."""
    token   = _new_token()
    expires = _token_expiry()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute(
        'SELECT * FROM users WHERE email = ?', (email.strip().lower(),)
    ).fetchone()
    if not user or user['email_verified']:
        conn.close()
        return None
    conn.execute(
        'UPDATE users SET verification_token = ?, token_expires_at = ? WHERE id = ?',
        (token, expires, user['id'])
    )
    conn.commit()
    conn.close()
    return token


def verify_user(email, password):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute(
        'SELECT * FROM users WHERE email = ?', (email.strip().lower(),)
    ).fetchone()
    conn.close()
    if user and check_password_hash(user['password_hash'], password):
        return dict(user)
    return None


def get_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return dict(user) if user else None


def send_verification_email(to_email, token):
    import config
    verify_url = f"{config.APP_URL}/verify-email/{token}"

    if not config.EMAIL_USER or not config.EMAIL_PASS:
        print('\n' + '='*60)
        print(f'[EMAIL] Verification link for {to_email}:')
        print(verify_url)
        print('='*60 + '\n')
        return True

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = 'Verify your CryptoBot Pro account'
        msg['From']    = config.EMAIL_USER
        msg['To']      = to_email

        html = f"""<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#030712;font-family:sans-serif;">
<div style="max-width:480px;margin:40px auto;background:#111827;border:1px solid #1f2937;border-radius:16px;overflow:hidden;">
  <div style="background:#22c55e;padding:24px 32px;">
    <h1 style="margin:0;color:#000;font-size:22px;font-weight:800;">CryptoBot <span style="color:#14532d;">Pro</span></h1>
  </div>
  <div style="padding:32px;">
    <h2 style="color:#f9fafb;margin:0 0 12px;">Verify your email</h2>
    <p style="color:#9ca3af;line-height:1.6;margin:0 0 28px;">
      Click the button below to verify your email address and activate your account.
      This link expires in <strong style="color:#f9fafb;">24 hours</strong>.
    </p>
    <a href="{verify_url}"
       style="display:inline-block;background:#22c55e;color:#000;padding:14px 28px;border-radius:10px;text-decoration:none;font-weight:700;font-size:15px;">
      Verify Email Address
    </a>
    <p style="color:#4b5563;font-size:12px;margin-top:28px;word-break:break-all;">
      Or copy this link:<br/>{verify_url}
    </p>
  </div>
</div>
</body></html>"""

        msg.attach(MIMEText(html, 'html'))

        with smtplib.SMTP(config.EMAIL_HOST, config.EMAIL_PORT, timeout=10) as server:
            server.starttls()
            server.login(config.EMAIL_USER, config.EMAIL_PASS)
            server.sendmail(config.EMAIL_USER, to_email, msg.as_string())
        print(f'[Email] Verification sent to {to_email}')
        return True
    except Exception as e:
        print(f'[Email] Failed to send to {to_email}: {e}')
        print(f'[Email] Manual link: {verify_url}')
        return False
