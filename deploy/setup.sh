#!/bin/bash
# ─────────────────────────────────────────────────────────────────────────────
#  deploy/setup.sh  —  One-time Hetzner Ubuntu 22.04 / 24.04 server setup
#
#  Usage (as root on a fresh VPS):
#    bash deploy/setup.sh yourdomain.com your@email.com
#
#  What it does:
#    1. System updates + packages (python3.12, nginx, certbot, ufw, fail2ban)
#    2. Creates 'cryptobot' system user at /opt/cryptobot
#    3. Clones repo, creates venv, installs all Python deps
#    4. Copies / creates .env (you MUST fill in secrets before starting)
#    5. Generates ENCRYPTION_KEY automatically if not already set
#    6. Installs all systemd services: web app, trading bot, billing cron, payment checker
#    7. Configures nginx reverse proxy
#    8. Issues Let's Encrypt SSL certificate
#    9. Sets up weekly ML retrain cron (Sunday 01:00 UTC)
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

DOMAIN=${1:-"yourdomain.com"}
EMAIL=${2:-"admin@yourdomain.com"}
APP_DIR="/opt/cryptobot"
REPO_URL="https://github.com/YOUR_USERNAME/crypto-bot.git"   # ← update before using

echo ""
echo "========================================"
echo " CryptoBot Pro — Server Setup"
echo " Domain : $DOMAIN"
echo " Email  : $EMAIL"
echo " App dir: $APP_DIR"
echo "========================================"
echo ""

# ── 1. System packages ────────────────────────────────────────────────────────
apt-get update -y
apt-get upgrade -y -o Dpkg::Options::="--force-confdef" -o Dpkg::Options::="--force-confold"
apt-get install -y \
    python3.12 python3.12-venv python3-pip \
    nginx certbot python3-certbot-nginx \
    git curl ufw fail2ban \
    build-essential libssl-dev libffi-dev

# ── 2. Firewall ───────────────────────────────────────────────────────────────
ufw allow OpenSSH
ufw allow 'Nginx Full'
ufw --force enable
echo "Firewall configured."

# ── 3. System user ────────────────────────────────────────────────────────────
id cryptobot &>/dev/null || useradd -r -s /bin/bash -d "$APP_DIR" cryptobot
echo "System user 'cryptobot' ready."

# ── 4. App directory + code ───────────────────────────────────────────────────
mkdir -p "$APP_DIR"
if [ -d "$APP_DIR/.git" ]; then
    echo "Repo already exists — pulling latest..."
    cd "$APP_DIR" && git pull origin main
else
    git clone "$REPO_URL" "$APP_DIR"
    cd "$APP_DIR"
fi

python3.12 -m venv venv
source venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo "Python dependencies installed."

# Create required directories
mkdir -p "$APP_DIR/data" "$APP_DIR/logs"
touch "$APP_DIR/logs/service.log" "$APP_DIR/logs/bot.log" \
      "$APP_DIR/logs/access.log"  "$APP_DIR/logs/error.log" \
      "$APP_DIR/logs/retrain.log"

# ── 5. Environment file ───────────────────────────────────────────────────────
if [ ! -f "$APP_DIR/.env" ]; then
    cp "$APP_DIR/.env.example" "$APP_DIR/.env"
    echo ""
    echo "⚠️  .env created from .env.example."
    echo "   You MUST edit it before starting the bot:"
    echo "   nano $APP_DIR/.env"
    echo ""
fi

# Auto-generate ENCRYPTION_KEY if still placeholder
if grep -q 'ENCRYPTION_KEY=generate_with_fernet\|ENCRYPTION_KEY=$' "$APP_DIR/.env"; then
    GENERATED_KEY=$(cd "$APP_DIR" && source venv/bin/activate && \
        python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")
    sed -i "s|ENCRYPTION_KEY=.*|ENCRYPTION_KEY=$GENERATED_KEY|" "$APP_DIR/.env"
    echo "✓ ENCRYPTION_KEY auto-generated and saved to .env"
fi

# ── 6. Systemd services ───────────────────────────────────────────────────────
echo "Installing systemd services..."

# Web dashboard
cp "$APP_DIR/deploy/cryptobot.service"     /etc/systemd/system/cryptobot.service

# Trading bot
cp "$APP_DIR/deploy/cryptobot-bot.service" /etc/systemd/system/cryptobot-bot.service

# Billing cron (1st of month, 01:00 UTC)
cp "$APP_DIR/deploy/billing-cron.service"  /etc/systemd/system/billing-cron.service
cp "$APP_DIR/deploy/billing-cron.timer"    /etc/systemd/system/billing-cron.timer

# Payment checker (daily, 08:00 UTC)
cp "$APP_DIR/deploy/check-payments.service" /etc/systemd/system/check-payments.service
cp "$APP_DIR/deploy/check-payments.timer"   /etc/systemd/system/check-payments.timer

chown -R cryptobot:cryptobot "$APP_DIR"
chmod 600 "$APP_DIR/.env"

systemctl daemon-reload
systemctl enable cryptobot cryptobot-bot billing-cron.timer check-payments.timer
echo "Services installed and enabled."

# ── 7. Nginx ──────────────────────────────────────────────────────────────────
sed "s/DOMAIN_PLACEHOLDER/$DOMAIN/g" "$APP_DIR/deploy/nginx.conf" \
    > /etc/nginx/sites-available/cryptobot
ln -sf /etc/nginx/sites-available/cryptobot /etc/nginx/sites-enabled/cryptobot
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx
echo "nginx configured."

# ── 8. SSL via Let's Encrypt ──────────────────────────────────────────────────
certbot --nginx -d "$DOMAIN" \
    --non-interactive --agree-tos \
    -m "$EMAIL" --redirect
echo "SSL certificate issued."

# ── 9. Weekly ML retrain (Sunday 01:00 UTC) ────────────────────────────────────
CRON_LINE="0 1 * * 0 cd $APP_DIR && source venv/bin/activate && python retrain.py >> logs/retrain.log 2>&1"
(crontab -u cryptobot -l 2>/dev/null | grep -v retrain.py; echo "$CRON_LINE") \
    | crontab -u cryptobot -
echo "Weekly retrain cron installed."

# ── Done ──────────────────────────────────────────────────────────────────────
echo ""
echo "========================================"
echo " ✓ Setup complete!"
echo ""
echo " Next steps:"
echo "   1. Edit secrets:  nano $APP_DIR/.env"
echo "   2. Start the app: systemctl start cryptobot"
echo "   3. Start the bot: systemctl start cryptobot-bot"
echo "   4. View app logs: journalctl -u cryptobot -f"
echo "   5. View bot logs: journalctl -u cryptobot-bot -f"
echo ""
echo " App URL:  https://$DOMAIN"
echo " Admin:    https://$DOMAIN/admin"
echo "========================================"
