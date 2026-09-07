"""
app/email.py — Transactional email via Resend.com API.

Set in .env:
  RESEND_API_KEY=re_...
  EMAIL_FROM=FlinkTrade <noreply@flinktrade.com>
"""

import os

RISK_FOOTER = "Trading involves risk. Past performance does not guarantee future results."


def _app_url() -> str:
    import config
    return getattr(config, 'APP_URL', 'https://flinktrade.com').rstrip('/')


def _from_addr() -> str:
    return os.getenv('EMAIL_FROM', 'FlinkTrade <noreply@flinktrade.com>')


def _html(body_html: str, cta_text: str = None, cta_url: str = None, lang: str = 'en') -> str:
    """Wrap body content in the dark-themed FlinkTrade email shell."""
    cta = ''
    if cta_text and cta_url:
        cta = (
            f'<div style="margin:28px 0 4px;">'
            f'<a href="{cta_url}" style="display:inline-block;background:#1a7a4a;color:#ffffff;'
            f'padding:14px 28px;border-radius:10px;text-decoration:none;font-weight:700;font-size:15px;">'
            f'{cta_text}</a></div>'
        )
    base = _app_url()
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
</head>
<body style="margin:0;padding:0;background:#0f1117;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f1117;padding:40px 16px;">
    <tr><td align="center">
      <table width="100%" style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;box-shadow:0 4px 24px rgba(0,0,0,0.5);">
        <tr>
          <td style="padding:24px 32px;border-bottom:1px solid #f3f4f6;">
            <span style="font-size:22px;font-weight:800;color:#1a7a4a;letter-spacing:-0.5px;">Flink</span><span style="font-size:22px;font-weight:800;color:#111827;letter-spacing:-0.5px;">Trade</span>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            {body_html}
            {cta}
          </td>
        </tr>
        <tr>
          <td style="padding:20px 32px;background:#f9fafb;border-top:1px solid #f3f4f6;">
            <p style="margin:0;font-size:12px;color:#9ca3af;line-height:1.6;">
              {RISK_FOOTER}<br/>
              &copy; FlinkTrade &middot; <a href="{base}/legal/privacy" style="color:#9ca3af;text-decoration:underline;">Privacy Policy</a>
            </p>
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""


def _send(to: str, subject: str, html: str) -> bool:
    api_key = os.getenv('RESEND_API_KEY', '')
    if not api_key:
        print(f'\n{"="*60}')
        print(f'[EMAIL] RESEND_API_KEY not set — email not sent to {to}')
        print(f'Subject: {subject}')
        print(f'{"="*60}\n')
        return False
    try:
        import resend
        resend.api_key = api_key
        params: resend.Emails.SendParams = {
            'from': _from_addr(),
            'to': [to],
            'subject': subject,
            'html': html,
        }
        result = resend.Emails.send(params)
        email_id = getattr(result, 'id', None) or str(result)
        print(f'[Email] Sent "{subject}" → {to}  id={email_id}')
        return True
    except Exception as e:
        print(f'[Email] Failed to send to {to}: {e}')
        return False


def send_verification_email(to: str, token: str, username: str, lang: str = 'en') -> bool:
    import app.i18n as i18n
    e   = i18n.t('email', lang)
    url = f'{_app_url()}/verify-email/{token}'
    body = f"""
<h2 style="margin:0 0 12px;color:#111827;font-size:20px;">{e['verify_h2']}</h2>
<p style="margin:0 0 8px;color:#374151;line-height:1.6;">{e['verify_hi'].format(username=username)}</p>
<p style="margin:0 0 20px;color:#374151;line-height:1.6;">
  {e['verify_intro']}
</p>
<p style="margin:24px 0 0;color:#6b7280;font-size:13px;line-height:1.6;">
  {e['verify_expiry']}
</p>"""
    return _send(to, e['verify_subject'], _html(body, e['verify_cta'], url, lang=lang))


def send_welcome_email(to: str, username: str, lang: str = 'en') -> bool:
    import app.i18n as i18n
    e   = i18n.t('email', lang)
    url = f'{_app_url()}/broker-keys'
    body = f"""
<h2 style="margin:0 0 12px;color:#111827;font-size:20px;">{e['welcome_h2']}</h2>
<p style="margin:0 0 8px;color:#374151;line-height:1.6;">{e['welcome_hi'].format(username=username)}</p>
<p style="margin:0 0 20px;color:#374151;line-height:1.6;">
  {e['welcome_intro']}
</p>
<ul style="margin:0 0 20px;padding-left:20px;color:#374151;line-height:2.2;">
  <li>{e['welcome_li1']}</li>
  <li>{e['welcome_li2']}</li>
  <li>{e['welcome_li3']}</li>
</ul>
<p style="margin:0;color:#6b7280;font-size:13px;">
  {e['welcome_pricing']}
</p>"""
    return _send(to, e['welcome_subject'], _html(body, e['welcome_cta'], url, lang=lang))


def send_profit_share_invoice(to: str, amount: float, month: str, breakdown: dict) -> bool:
    url        = f'{_app_url()}/billing'
    gross      = breakdown.get('gross_profit', 0.0)
    net_above  = breakdown.get('net_above_hwm', breakdown.get('net_above', 0.0))
    # Derive the split from the actual share_pct on the invoice rather than a
    # hardcoded number, so the line items never drift out of sync with
    # whatever's actually being charged (current pricing: 50% of net profit).
    share_pct  = breakdown.get('share_pct', 0.5)
    user_cut   = round(net_above * (1 - share_pct), 2)
    user_pct   = round((1 - share_pct) * 100)
    flink_pct  = round(share_pct * 100)
    body = f"""
<h2 style="margin:0 0 12px;color:#111827;font-size:20px;">Your profit share invoice</h2>
<p style="margin:0 0 20px;color:#374151;line-height:1.6;">
  Your bot had a profitable month. Here is the summary for <strong>{month}</strong>:
</p>
<table width="100%" cellpadding="0" cellspacing="0"
       style="border:1px solid #e5e7eb;border-radius:8px;overflow:hidden;margin-bottom:20px;font-size:14px;">
  <tr style="background:#f9fafb;">
    <td style="padding:11px 16px;color:#6b7280;">Gross profit</td>
    <td style="padding:11px 16px;color:#111827;font-weight:600;text-align:right;">${gross:,.2f}</td>
  </tr>
  <tr>
    <td style="padding:11px 16px;color:#6b7280;">Your share ({user_pct}%)</td>
    <td style="padding:11px 16px;color:#16a34a;font-weight:600;text-align:right;">${user_cut:,.2f}</td>
  </tr>
  <tr style="background:#f9fafb;">
    <td style="padding:11px 16px;color:#6b7280;">FlinkTrade share ({flink_pct}%)</td>
    <td style="padding:11px 16px;color:#111827;font-weight:600;text-align:right;">${amount:,.2f}</td>
  </tr>
  <tr style="border-top:2px solid #e5e7eb;">
    <td style="padding:13px 16px;color:#111827;font-weight:700;">Invoice amount</td>
    <td style="padding:13px 16px;color:#111827;font-weight:700;text-align:right;">${amount:,.2f}</td>
  </tr>
</table>
<p style="margin:0 0 8px;color:#6b7280;font-size:13px;">
  Payment due within <strong style="color:#374151;">14 days</strong>. Your bot will pause if unpaid.
</p>
<p style="margin:0;color:#6b7280;font-size:13px;">
  High watermark: you only pay when you reach new profit highs.
</p>"""
    return _send(to, f'FlinkTrade — Your profit share invoice for {month}', _html(body, 'Pay Invoice', url))


def send_bot_alert(to: str, subject: str, message: str) -> bool:
    url  = f'{_app_url()}/live-portfolio'
    body = f'<p style="margin:0;color:#374151;line-height:1.6;">{message}</p>'
    return _send(to, f'FlinkTrade — {subject}', _html(body, 'Go to Dashboard', url))


def send_password_reset(to: str, token: str) -> bool:
    url  = f'{_app_url()}/reset-password?token={token}'
    body = """
<h2 style="margin:0 0 12px;color:#111827;font-size:20px;">Reset your password</h2>
<p style="margin:0 0 20px;color:#374151;line-height:1.6;">
  We received a request to reset your FlinkTrade password.
  Click the button below to set a new password.
</p>
<p style="margin:0;color:#6b7280;font-size:13px;line-height:1.6;">
  This link expires in <strong style="color:#374151;">1 hour</strong>.
  If you did not request a password reset, you can safely ignore this email.
</p>"""
    return _send(to, 'Reset your FlinkTrade password', _html(body, 'Reset Password', url))
