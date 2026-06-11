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
        ('plan',               "TEXT DEFAULT 'free'"),
        ('plan_expires_at',    'TIMESTAMP'),
        ('profit_share_pct',   'REAL DEFAULT 0.0'),
        ('is_admin',           'INTEGER DEFAULT 0'),
        ('totp_secret',        'TEXT'),
        ('totp_enabled',       'INTEGER DEFAULT 0'),
        ('encrypted_api_key',  'TEXT'),
        ('encrypted_api_secret', 'TEXT'),
        ('onboarding_done',    'INTEGER DEFAULT 0'),
        ('terms_accepted',     'INTEGER DEFAULT 0'),
        ('full_name',          'TEXT'),
        ('phone',              'TEXT'),
        ('address',            'TEXT'),
    ]:
        try:
            conn.execute(f'ALTER TABLE users ADD COLUMN {col} {defn}')
            conn.commit()
        except sqlite3.OperationalError:
            pass  # column already exists
    conn.close()

    # Create billing table for profit-share
    from app.profit_share import ensure_billing_table
    ensure_billing_table()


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


def create_user(username, email, password, full_name='', phone='', address=''):
    import config
    token      = _new_token()
    expires    = _token_expiry()
    auto_verify = 0 if config.EMAIL_VERIFICATION_REQUIRED else 1
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            '''INSERT INTO users
               (username, email, password_hash, email_verified, verification_token, token_expires_at,
                full_name, phone, address)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (username.strip(), email.strip().lower(),
             generate_password_hash(password), auto_verify, token, expires,
             full_name.strip() if full_name else '',
             phone.strip() if phone else '',
             address.strip() if address else '')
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


def update_profile(user_id: int, full_name: str, phone: str, address: str, email: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    try:
        existing = conn.execute(
            'SELECT id FROM users WHERE email = ? AND id != ?', (email.strip().lower(), user_id)
        ).fetchone()
        if existing:
            return {'ok': False, 'error': 'Email already in use by another account'}
        conn.execute(
            'UPDATE users SET full_name=?, phone=?, address=?, email=? WHERE id=?',
            (full_name.strip(), phone.strip(), address.strip(), email.strip().lower(), user_id)
        )
        conn.commit()
        return {'ok': True}
    except Exception as e:
        return {'ok': False, 'error': str(e)}
    finally:
        conn.close()


def change_password(user_id: int, current_password: str, new_password: str) -> dict:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()
    if not user:
        return {'ok': False, 'error': 'User not found'}
    if not check_password_hash(user['password_hash'], current_password):
        return {'ok': False, 'error': 'Current password is incorrect'}
    if len(new_password) < 6:
        return {'ok': False, 'error': 'New password must be at least 6 characters'}
    conn = sqlite3.connect(DB_PATH)
    conn.execute('UPDATE users SET password_hash=? WHERE id=?',
                 (generate_password_hash(new_password), user_id))
    conn.commit()
    conn.close()
    return {'ok': True}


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


def setup_2fa(user_id: int) -> dict:
    """Generate a new TOTP secret, persist it (unenabled), return QR code."""
    try:
        import pyotp, qrcode, io, base64 as b64
    except ImportError:
        return {'ok': False, 'error': 'pyotp/qrcode not installed'}

    secret = pyotp.random_base32()
    conn   = sqlite3.connect(DB_PATH)
    conn.execute('UPDATE users SET totp_secret=?, totp_enabled=0 WHERE id=?', (secret, user_id))
    conn.commit()
    row = conn.execute('SELECT username FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()

    username = row[0] if row else f'user{user_id}'
    uri      = pyotp.TOTP(secret).provisioning_uri(username, issuer_name='FlinkTrade')

    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr  = 'data:image/png;base64,' + b64.b64encode(buf.getvalue()).decode()

    return {'ok': True, 'secret': secret, 'qr_code': qr, 'provisioning_uri': uri}


def enable_2fa(user_id: int, code: str) -> dict:
    """Confirm a TOTP code and activate 2FA for the user."""
    try:
        import pyotp
    except ImportError:
        return {'ok': False, 'error': 'pyotp not installed'}

    conn = sqlite3.connect(DB_PATH)
    row  = conn.execute('SELECT totp_secret FROM users WHERE id=?', (user_id,)).fetchone()
    if not row or not row[0]:
        conn.close()
        return {'ok': False, 'error': 'No setup in progress — call setup first'}
    if not pyotp.TOTP(row[0]).verify(str(code), valid_window=1):
        conn.close()
        return {'ok': False, 'error': 'Invalid code'}
    conn.execute('UPDATE users SET totp_enabled=1 WHERE id=?', (user_id,))
    conn.commit()
    conn.close()
    return {'ok': True}


def disable_2fa(user_id: int, code: str) -> dict:
    """Verify a TOTP code then wipe 2FA from the user account."""
    try:
        import pyotp
    except ImportError:
        return {'ok': False, 'error': 'pyotp not installed'}

    conn = sqlite3.connect(DB_PATH)
    row  = conn.execute('SELECT totp_secret, totp_enabled FROM users WHERE id=?', (user_id,)).fetchone()
    if not row or not row[1]:
        conn.close()
        return {'ok': False, 'error': '2FA is not enabled'}
    if not pyotp.TOTP(row[0]).verify(str(code), valid_window=1):
        conn.close()
        return {'ok': False, 'error': 'Invalid code'}
    conn.execute('UPDATE users SET totp_enabled=0, totp_secret=NULL WHERE id=?', (user_id,))
    conn.commit()
    conn.close()
    return {'ok': True}


def verify_2fa(user_id: int, code: str) -> bool:
    """Return True if the TOTP code is valid for this user."""
    try:
        import pyotp
    except ImportError:
        return False

    conn = sqlite3.connect(DB_PATH)
    row  = conn.execute('SELECT totp_secret, totp_enabled FROM users WHERE id=?', (user_id,)).fetchone()
    conn.close()
    if not row or not row[1] or not row[0]:
        return False
    return pyotp.TOTP(row[0]).verify(str(code), valid_window=1)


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
        msg['Subject'] = 'Verify your FlinkTrade account'
        msg['From']    = config.EMAIL_USER
        msg['To']      = to_email

        html = f"""<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#030712;font-family:sans-serif;">
<div style="max-width:480px;margin:40px auto;background:#111827;border:1px solid #1f2937;border-radius:16px;overflow:hidden;">
  <div style="background:#22c55e;padding:24px 32px;">
    <h1 style="margin:0;color:#000;font-size:22px;font-weight:800;">Flink<span style="color:#14532d;">Trade</span></h1>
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
