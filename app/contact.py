import os, sqlite3, smtplib, logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

DB_PATH      = os.path.join(os.path.dirname(__file__), '..', 'data', 'users.db')
CONTACT_TO   = os.getenv('CONTACT_TO_EMAIL', 'nhcp@live.com')
SMTP_HOST    = os.getenv('SMTP_HOST', 'smtp.office365.com')
SMTP_PORT    = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER    = os.getenv('SMTP_USER', '')
SMTP_PASS    = os.getenv('SMTP_PASS', '')

log = logging.getLogger(__name__)


def init_contact_table():
    conn = sqlite3.connect(DB_PATH)
    conn.execute('''CREATE TABLE IF NOT EXISTS contact_messages (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT NOT NULL,
        email      TEXT NOT NULL,
        subject    TEXT,
        message    TEXT NOT NULL,
        created_at TEXT NOT NULL,
        sent       INTEGER DEFAULT 0
    )''')
    conn.commit()
    conn.close()


def save_message(name, email, subject, message):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        'INSERT INTO contact_messages (name, email, subject, message, created_at) VALUES (?,?,?,?,?)',
        (name, email, subject or '(no subject)', message, datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()


def send_contact_email(name, from_email, subject, message):
    if not SMTP_USER or not SMTP_PASS:
        log.info('SMTP not configured — contact message stored in DB only')
        return False
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'[FlinkTrade Contact] {subject or "New message"}'
        msg['From']    = SMTP_USER
        msg['To']      = CONTACT_TO
        msg['Reply-To'] = from_email

        body = (
            f'Name:    {name}\n'
            f'Email:   {from_email}\n'
            f'Subject: {subject}\n\n'
            f'{message}'
        )
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, CONTACT_TO, msg.as_string())

        conn = sqlite3.connect(DB_PATH)
        conn.execute(
            'UPDATE contact_messages SET sent=1 WHERE email=? ORDER BY id DESC LIMIT 1',
            (from_email,)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        log.error(f'Contact email send failed: {e}')
        return False
