# ─────────────────────────────────────────────────────────────────────────────
#  report_pdf.py — Phase 4 on-demand PDF portfolio report for /live-portfolio
#
#  Renders a bilingual (EN/DE), print-quality PDF summarizing one user's OWN
#  real trading activity for a selected period (daily/weekly/monthly). Pure
#  presentation layer: every figure comes from app.live_execution /
#  app.broker_credentials / app.profit_share, exactly the same functions the
#  live dashboard and /performance already read — this module reimplements
#  no P&L, win-rate, or equity-curve math of its own (it added two small,
#  backward-compatible since/until filter params to live_execution's
#  existing functions, plus one new get_user_equity_curve() there, rather
#  than duplicating their logic here).
#
#  IDOR: generate_portfolio_report_pdf's only identity input is user_id,
#  which every caller (app/routes.py) must pass as current_user_id() — the
#  SESSION's user. There is no code path here that accepts or looks up a
#  caller-supplied user id, matching the discipline documented in
#  app.broker_credentials / app.live_execution / app.portfolio_view.
#
#  LANGUAGE: the PDF's content language is the user's stored
#  preferred_language (users.preferred_language), NOT the page's lang
#  toggle / request path — same precedent as transactional email (see
#  app/routes.py's send_verification_email(..., lang=ulang) call, which
#  reads u.get('preferred_language')). A user's account-level language
#  preference follows them to every generated document, independent of
#  which page (/live-portfolio vs /de/live-portfolio) they happened to
#  click "Download PDF" from.
#
#  NUMBER/DATE FORMATTING: deliberately more strictly localized than the
#  live dashboard's own JS. live_portfolio.html's pct() helper uses
#  JS Number.toFixed(), which is NOT locale-aware (it always renders a
#  '.' decimal separator, even when the page's LOCALE is 'de-DE') — only
#  its money() helper (via toLocaleString) gets real German grouping.
#  This report was asked to genuinely respect German convention for BOTH
#  currency and percentages, so _fmt_num below is used for every number in
#  the document, not just dollar figures. The underlying numeric VALUES are
#  identical to what /live-portfolio shows for the same period — only the
#  decimal/thousands punctuation differs for 'de', by design.
# ─────────────────────────────────────────────────────────────────────────────

import html
import io
from datetime import datetime, timedelta, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Flowable, HRFlowable, KeepTogether
)
from reportlab.pdfgen import canvas as pdfcanvas

import app.i18n as i18n
import app.broker_credentials as bc
import app.live_execution as ex
import app.auth as auth
from app.profit_share import get_user_share_pct

PERIODS = {
    'daily':   timedelta(days=1),
    'weekly':  timedelta(days=7),
    'monthly': timedelta(days=30),
}

GREEN      = colors.HexColor('#1a7a4a')
DARK       = colors.HexColor('#111827')
GRAY       = colors.HexColor('#6b7280')
LIGHT_GRAY = colors.HexColor('#f3f4f6')
BORDER     = colors.HexColor('#e5e7eb')
RED        = colors.HexColor('#b91c1c')

MONTHS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

PAGE_SIZE = A4
MARGIN = 18 * mm


# ── Localized number/date formatting ────────────────────────────────────────

def _fmt_num(value: float, decimals: int, lang: str) -> str:
    """US grouping ('1,234.56') built first, then swapped to German
    convention ('1.234,56') for lang='de' — a placeholder swap rather than
    the `locale` module, which depends on locale data being installed on
    the host and isn't needed for a fixed two-language swap."""
    sign = '-' if value < 0 else ''
    s = f"{abs(value):,.{decimals}f}"
    if lang == 'de':
        s = s.replace(',', '\x00').replace('.', ',').replace('\x00', '.')
    return sign + s


def fmt_money(value, lang: str) -> str:
    if value is None:
        return '—'
    sign = '+' if value >= 0 else '-'
    return f"{sign}${_fmt_num(abs(value), 2, lang)}"


def fmt_pct(value, lang: str, decimals: int = 3) -> str:
    if value is None:
        return '—'
    prefix = '+' if value >= 0 else ''
    return f"{prefix}{_fmt_num(value, decimals, lang)}%"


def fmt_cost_pct(value, lang: str, decimals: int = 3) -> str:
    """Fee/slippage: always rendered as a cost (leading '-'), regardless of
    the stored sign — matches live_portfolio.html's JS convention for these
    two columns specifically (gross/net keep their real sign; fee/slippage
    don't)."""
    if not value:
        return '—'
    return f"-{_fmt_num(abs(value), decimals, lang)}%"


def fmt_date(dt: datetime, lang: str) -> str:
    if lang == 'de':
        return dt.strftime('%d.%m.%Y')
    return f"{MONTHS_EN[dt.month - 1]} {dt.day}, {dt.year}"


def fmt_datetime(dt: datetime, lang: str) -> str:
    return f"{fmt_date(dt, lang)}, {dt.strftime('%H:%M')} UTC"


def _parse_ts(ts: str | None) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace('Z', '+00:00'))
    except Exception:
        return None


def _t(strings: dict, key: str, **kwargs) -> str:
    """strings[key] with this module's own {placeholder} substitution
    applied (str.format, matching how every key used with kwargs here was
    written: {page}, {total}, {date} ...). Left HTML-escaped ('&amp;' etc,
    as the i18n dict stores it for Jinja's `| safe`) ON PURPOSE — every
    caller of this feeds the result into a reportlab Paragraph, which
    parses its input as mini-XML/HTML and decodes '&amp;' itself; a raw
    unescaped '&' fed into a Paragraph instead trips its entity parser
    (observed as a stray 'Net P&L;' — an extra semicolon — in an earlier
    version of this function that called html.unescape() first). Plain
    canvas.drawString() text (no XML parsing) must use _t_plain below
    instead."""
    s = strings[key]
    return s.format(**kwargs) if kwargs else s


def _t_plain(strings: dict, key: str, **kwargs) -> str:
    """Like _t, but HTML-unescapes first — for the few call sites that
    draw directly to the canvas (e.g. the page footer) rather than through
    a Paragraph. Paragraph decodes '&amp;' itself; canvas.drawString()
    does not, so text drawn that way must be unescaped here instead."""
    s = html.unescape(strings[key])
    return s.format(**kwargs) if kwargs else s


# ── Equity curve chart (hand-drawn — no chart lib dependency) ──────────────

class EquityCurveFlowable(Flowable):
    """Cumulative-$-P&L line chart over [since_dt, until_dt], x-position
    proportional to elapsed time (matching /performance's time-series
    equity chart, not a naive per-trade index) — see performance_data.py's
    'Pooled equity curve' comment for the same choice there."""

    def __init__(self, points: list[tuple[datetime, float]], since_dt: datetime,
                 until_dt: datetime, lang: str, ylabel: str,
                 width=170 * mm, height=52 * mm):
        Flowable.__init__(self)
        self.points = points
        self.since_dt = since_dt
        self.until_dt = until_dt
        self.lang = lang
        self.ylabel = ylabel
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        pad_l, pad_r, pad_t, pad_b = 46, 8, 8, 22
        plot_w = self.width - pad_l - pad_r
        plot_h = self.height - pad_t - pad_b

        values = [v for _, v in self.points]
        vmin, vmax = min(0.0, min(values)), max(0.0, max(values))
        if vmax - vmin < 1e-9:
            pad = max(1.0, abs(vmax) * 0.1 or 1.0)
            vmin, vmax = vmin - pad, vmax + pad
        span_t = (self.until_dt - self.since_dt).total_seconds() or 1.0

        def xpos(dt):
            frac = (dt - self.since_dt).total_seconds() / span_t
            frac = min(1.0, max(0.0, frac))
            return pad_l + frac * plot_w

        def ypos(v):
            frac = (v - vmin) / (vmax - vmin)
            return pad_b + frac * plot_h

        # Gridlines + $ axis labels
        c.setLineWidth(0.6)
        for i in range(5):
            v = vmin + (vmax - vmin) * i / 4
            y = pad_b + plot_h * i / 4
            c.setStrokeColor(BORDER)
            c.line(pad_l, y, pad_l + plot_w, y)
            c.setFillColor(GRAY)
            c.setFont('Helvetica', 6.5)
            c.drawRightString(pad_l - 4, y - 2, fmt_money(v, self.lang))

        # Zero-line emphasis when the curve crosses it
        if vmin < 0 < vmax:
            y0 = ypos(0.0)
            c.setStrokeColor(colors.HexColor('#9ca3af'))
            c.setDash([2, 2], 0)
            c.line(pad_l, y0, pad_l + plot_w, y0)
            c.setDash([], 0)

        # X-axis date labels (start / end)
        c.setFillColor(GRAY)
        c.setFont('Helvetica', 6.5)
        c.drawString(pad_l, 4, fmt_date(self.since_dt, self.lang))
        c.drawRightString(pad_l + plot_w, 4, fmt_date(self.until_dt, self.lang))

        # The line itself
        end_positive = self.points[-1][1] >= 0
        line_color = GREEN if end_positive else RED
        c.setStrokeColor(line_color)
        c.setLineWidth(1.4)
        path = c.beginPath()
        x0, y0v = xpos(self.points[0][0]), ypos(self.points[0][1])
        path.moveTo(x0, y0v)
        for dt, v in self.points[1:]:
            path.lineTo(xpos(dt), ypos(v))
        c.drawPath(path, stroke=1, fill=0)

        # Start/end markers
        c.setFillColor(line_color)
        for dt, v in (self.points[0], self.points[-1]):
            c.circle(xpos(dt), ypos(v), 1.6, stroke=0, fill=1)

        # Plot border
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.6)
        c.rect(pad_l, pad_b, plot_w, plot_h, stroke=1, fill=0)

        # Rotated y-axis title
        c.saveState()
        c.setFillColor(GRAY)
        c.setFont('Helvetica', 6.5)
        c.translate(10, pad_b + plot_h / 2)
        c.rotate(90)
        c.drawCentredString(0, 0, self.ylabel)
        c.restoreState()


# ── Page footer / page numbers ──────────────────────────────────────────────

def _make_footer_canvas(footer_prefix: str, link_text: str, risk_url: str,
                         page_label_fmt: str):
    """Returns a Canvas subclass bound to this document's footer strings via
    closure (SimpleDocTemplate's canvasmaker is called by BaseDocTemplate
    with only (filename, pagesize=..., ...) — no room to pass lang-specific
    text through — so the class is built fresh per render instead). Uses
    the standard reportlab two-pass 'Page X of Y' recipe: showPage() defers
    the real page emission and just snapshots state + advances
    _pageNumber; save() replays every snapshot once the true page count is
    known, drawing the footer into each before actually emitting it."""

    class _NumberedCanvas(pdfcanvas.Canvas):
        def __init__(self, *args, **kwargs):
            pdfcanvas.Canvas.__init__(self, *args, **kwargs)
            self._saved_page_states = []

        def showPage(self):
            self._saved_page_states.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved_page_states)
            for state in self._saved_page_states:
                self.__dict__.update(state)
                self._draw_footer(total)
                pdfcanvas.Canvas.showPage(self)
            pdfcanvas.Canvas.save(self)

        def _draw_footer(self, total):
            # No clickable linkURL() annotation here: the standard two-pass
            # NumberedCanvas recipe restores each page's PRE-footer
            # __dict__ snapshot before drawing, which includes reportlab's
            # internal annotation-name counter — restoring that same
            # counter on every page replay makes every page try to create
            # an annotation named 'Annot.NUMBER1', which the PDF writer
            # rejects as a duplicate object. A plain colored URL string
            # avoids that collision entirely and still tells a reader
            # exactly where to go.
            page_num = self._pageNumber
            page_w = PAGE_SIZE[0]
            self.saveState()
            self.setStrokeColor(BORDER)
            self.setLineWidth(0.6)
            self.line(MARGIN, 16 * mm, page_w - MARGIN, 16 * mm)

            self.setFont('Helvetica', 7)
            self.setFillColor(GRAY)
            full_footer = f"{footer_prefix} {link_text} ({risk_url})"
            self.drawString(MARGIN, 10 * mm, full_footer)

            self.setFillColor(GRAY)
            self.drawRightString(page_w - MARGIN, 10 * mm,
                                  page_label_fmt.format(page=page_num, total=total))
            self.restoreState()

    return _NumberedCanvas


# ── Paragraph styles ─────────────────────────────────────────────────────

def _styles():
    return {
        'brand':        ParagraphStyle('brand', fontName='Helvetica-Bold', fontSize=19, leading=22),
        'doc_title':    ParagraphStyle('doc_title', fontName='Helvetica', fontSize=10.5, textColor=GRAY, leading=13),
        'meta_label':   ParagraphStyle('meta_label', fontName='Helvetica-Bold', fontSize=7.5, textColor=GRAY, leading=10),
        'meta_value':   ParagraphStyle('meta_value', fontName='Helvetica', fontSize=9.5, textColor=DARK, leading=13),
        'section_h':    ParagraphStyle('section_h', fontName='Helvetica-Bold', fontSize=12, textColor=DARK, spaceBefore=4, spaceAfter=6),
        'subtitle':     ParagraphStyle('subtitle', fontName='Helvetica', fontSize=8.5, textColor=GRAY, spaceAfter=8),
        'stat_label':   ParagraphStyle('stat_label', fontName='Helvetica-Bold', fontSize=7.5, textColor=GRAY, alignment=TA_LEFT),
        'stat_value':   ParagraphStyle('stat_value', fontName='Helvetica-Bold', fontSize=16, textColor=DARK, alignment=TA_LEFT, spaceBefore=2),
        'body':         ParagraphStyle('body', fontName='Helvetica', fontSize=9, textColor=DARK, leading=13),
        'notice':       ParagraphStyle('notice', fontName='Helvetica', fontSize=9.5, textColor=DARK, leading=14),
        'disclaimer':   ParagraphStyle('disclaimer', fontName='Helvetica', fontSize=7.5, textColor=GRAY, leading=11),
        'th':           ParagraphStyle('th', fontName='Helvetica-Bold', fontSize=7.5, textColor=colors.white, alignment=TA_LEFT),
        'th_r':         ParagraphStyle('th_r', fontName='Helvetica-Bold', fontSize=7.5, textColor=colors.white, alignment=TA_RIGHT),
        'td':           ParagraphStyle('td', fontName='Helvetica', fontSize=8, textColor=DARK, alignment=TA_LEFT),
        'td_r':         ParagraphStyle('td_r', fontName='Helvetica', fontSize=8, textColor=DARK, alignment=TA_RIGHT),
        # Slippage column only: visually detached from the Gross/Fee/Net
        # waterfall (muted + italic, like live_portfolio.html's treatment)
        # so it doesn't read as a P&L component that sums with the rest.
        'td_r_muted':   ParagraphStyle('td_r_muted', fontName='Helvetica-Oblique', fontSize=8, textColor=GRAY, alignment=TA_RIGHT),
        'th_r_muted':   ParagraphStyle('th_r_muted', fontName='Helvetica-BoldOblique', fontSize=7.5, textColor=colors.white, alignment=TA_RIGHT),
    }


# ── Main entry point ────────────────────────────────────────────────────

def generate_portfolio_report_pdf(user_id: int, period: str, lang: str) -> tuple[bytes, str]:
    """Builds the report for THIS user_id only (caller must pass the
    session's user id — see module docstring's IDOR note). Returns
    (pdf_bytes, filename). Never raises for "no data" — the zero-trade
    case is rendered as an explicit, honest empty report, not an error."""
    period = period if period in PERIODS else 'monthly'
    lang = lang if lang in i18n.SUPPORTED_LANGS else i18n.DEFAULT_LANG
    t = i18n.t('live_portfolio_report', lang)
    S = _styles()

    now = datetime.now(timezone.utc)
    since_dt = now - PERIODS[period]
    since = since_dt.strftime('%Y-%m-%dT%H:%M:%SZ')
    until = now.strftime('%Y-%m-%dT%H:%M:%SZ')

    user = auth.get_user(user_id) or {}
    connections = bc.list_connections(user_id)
    trades = ex.list_user_trades(user_id, limit=10000, since=since, until=until)
    closed_trades = [tr for tr in trades if tr.get('net_pct') is not None]  # already DESC (most recent first)
    summary = ex.get_user_performance_summary(user_id, since=since, until=until)
    curve_raw = ex.get_user_equity_curve(user_id, since=since, until=until)

    share_pct = get_user_share_pct(user_id)  # fraction, e.g. 0.5
    net_pnl = summary['total_pnl_usd']
    estimated_fee = round(net_pnl * share_pct, 2) if net_pnl > 0 else 0.0

    broker_pairs = sorted({f"{c['broker']} · {c['selected_pair']}" for c in connections})
    broker_pairs_str = ', '.join(broker_pairs) if broker_pairs else _t(t, 'no_connections')

    account_name = (user.get('full_name') or user.get('username') or '').strip()
    account_email = user.get('email') or ''
    account_str = f"{account_name} ({account_email})" if account_name else account_email

    period_label = _t(t, f'period_{period}')
    period_range = f"{fmt_datetime(since_dt, lang)} – {fmt_datetime(now, lang)}"

    filename = _t(t, f'filename_{period}', date=now.strftime('%Y-%m-%d'))

    story = []

    # ── Header ──────────────────────────────────────────────────────────
    header_row = Table(
        [[
            Paragraph(
                f'<font color="#1a7a4a">{_t(t, "brand_flink")}</font>'
                f'<font color="#111827">{_t(t, "brand_trade")}</font>',
                S['brand']),
            Paragraph(_t(t, 'doc_title'), S['doc_title']),
        ]],
        colWidths=[60 * mm, None],
    )
    header_row.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(header_row)
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width='100%', thickness=1.2, color=GREEN, spaceAfter=10))

    meta_pairs = [
        (_t(t, 'label_account'), account_str),
        (_t(t, 'label_period'), f"{period_label}\n{period_range}"),
        (_t(t, 'label_broker_pairs'), broker_pairs_str),
        (_t(t, 'label_generated'), fmt_datetime(now, lang)),
    ]
    meta_cells = []
    for label, value in meta_pairs:
        cell = [Paragraph(label.upper(), S['meta_label'])]
        for line in value.split('\n'):
            cell.append(Paragraph(line, S['meta_value']))
        meta_cells.append(cell)
    meta_table = Table([meta_cells], colWidths=[43.5 * mm] * 4)
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 16))

    # ── Empty-period notice (only when there's genuinely nothing) ───────
    if not closed_trades:
        notice = Table([[Paragraph(_t(t, 'no_trades_notice'), S['notice'])]], colWidths=[174 * mm])
        notice.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), LIGHT_GRAY),
            ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
        story.append(notice)
        story.append(Spacer(1, 16))

    # ── Summary ───────────────────────────────────────────────────────────
    story.append(Paragraph(_t(t, 'summary_heading'), S['section_h']))
    pnl_color = GREEN if net_pnl >= 0 else RED
    stat_cells = [
        [Paragraph(_t(t, 'stat_total_trades'), S['stat_label']),
         Paragraph(_t(t, 'stat_win_rate'), S['stat_label']),
         Paragraph(_t(t, 'stat_net_pnl'), S['stat_label'])],
        [Paragraph(str(summary['num_trades']), S['stat_value']),
         Paragraph((_fmt_num(summary['win_rate'], 1, lang) + '%') if summary['win_rate'] is not None else '—', S['stat_value']),
         Paragraph(fmt_money(net_pnl, lang), ParagraphStyle('pnl', parent=S['stat_value'], textColor=pnl_color))],
    ]
    stat_table = Table(stat_cells, colWidths=[58 * mm] * 3)
    stat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_GRAY),
        ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.6, BORDER),
        ('TOPPADDING', (0, 0), (-1, 0), 8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 2),
        ('TOPPADDING', (0, 1), (-1, 1), 2),
        ('BOTTOMPADDING', (0, 1), (-1, 1), 10),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(stat_table)
    story.append(Spacer(1, 18))

    # ── Equity curve ─────────────────────────────────────────────────────
    story.append(Paragraph(_t(t, 'chart_heading'), S['section_h']))
    story.append(Paragraph(_t(t, 'chart_subtitle'), S['subtitle']))
    if curve_raw:
        points = [(_parse_ts(p['timestamp_utc']), p['cumulative_pnl_usd']) for p in curve_raw]
        points = [(dt, v) for dt, v in points if dt is not None]
        if points:
            story.append(EquityCurveFlowable(points, since_dt, now, lang, _t_plain(t, 'chart_ylabel')))
        else:
            story.append(Paragraph(_t(t, 'chart_no_data'), S['body']))
    else:
        story.append(Paragraph(_t(t, 'chart_no_data'), S['body']))
    story.append(Spacer(1, 18))

    # ── Trade history table ─────────────────────────────────────────────
    story.append(Paragraph(_t(t, 'table_heading'), S['section_h']))
    if closed_trades:
        side_labels = {
            'both': _t(t, 'side_round_trip'),
            'bid':  _t(t, 'side_forced_bid'),
            'ask':  _t(t, 'side_forced_ask'),
        }
        header = [
            Paragraph(_t(t, 'th_timestamp'), S['th']),
            Paragraph(_t(t, 'th_bot'), S['th']),
            Paragraph(_t(t, 'th_side'), S['th']),
            Paragraph(_t(t, 'th_gross'), S['th_r']),
            Paragraph(_t(t, 'th_fee'), S['th_r']),
            Paragraph(_t(t, 'th_net'), S['th_r']),
            Paragraph(_t(t, 'th_slippage'), S['th_r_muted']),
        ]
        rows = [header]
        for tr in closed_trades:
            dt = _parse_ts(tr.get('timestamp_utc'))
            # No trailing ' UTC' here (unlike fmt_datetime) — the column
            # header already reads 'Timestamp (UTC)'; repeating it on every
            # row was pushing English rows (longer month names) onto two
            # lines and inflating page count for no informational gain.
            ts_str = f"{fmt_date(dt, lang)}, {dt.strftime('%H:%M')}" if dt else (tr.get('timestamp_utc') or '—')
            net = tr.get('net_pct')
            net_style = ParagraphStyle('net_cell', parent=S['td_r'],
                                        textColor=(GREEN if (net or 0) >= 0 else RED),
                                        fontName='Helvetica-Bold')
            gross = tr.get('gross_pct')
            gross_style = ParagraphStyle('gross_cell', parent=S['td_r'],
                                          textColor=(GREEN if (gross or 0) >= 0 else RED))
            slippage = tr.get('slippage_pct')
            rows.append([
                Paragraph(ts_str, S['td']),
                Paragraph(f"{tr.get('broker', '')} · {tr.get('symbol', '')}", S['td']),
                Paragraph(side_labels.get(tr.get('side'), tr.get('side') or '—'), S['td']),
                Paragraph(fmt_pct(gross, lang), gross_style),
                Paragraph(fmt_cost_pct(tr.get('fee_pct'), lang), S['td_r']),
                Paragraph(fmt_pct(net, lang), net_style),
                # Real sign, not fmt_cost_pct's forced '-' -- slippage can
                # now be genuinely favorable (positive) since it's measured
                # against a contemporaneous mid, not a stale one. Forcing a
                # '-' here would misrepresent a favorable fill as a cost.
                # `slippage or None` folds the literal 0.0 that COMPLETE_RT
                # rows always carry into fmt_pct's own None->'—' case,
                # matching live_portfolio.html's JS truthy check (0 is
                # falsy there too) -- a round trip has no slippage concept
                # to show, not a genuinely-zero one.
                Paragraph(fmt_pct(slippage or None, lang), S['td_r_muted']),
            ])
        col_widths = [34 * mm, 32 * mm, 30 * mm, 20 * mm, 19 * mm, 19 * mm, 20 * mm]
        trade_table = Table(rows, colWidths=col_widths, repeatRows=1)
        style = [
            ('BACKGROUND', (0, 0), (-1, 0), DARK),
            ('LINEBELOW', (0, 0), (-1, 0), 0.8, DARK),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 5),
            ('RIGHTPADDING', (0, 0), (-1, -1), 5),
            ('LINEBELOW', (0, 1), (-1, -1), 0.4, BORDER),
            # Vertical rule before the Slippage column, detaching it from
            # the Gross/Fee/Net waterfall -- same intent as the web page's
            # border-l treatment, see slippage_note below for the caption
            # equivalent of the web page's hover tooltip.
            ('LINEBEFORE', (6, 0), (6, -1), 0.5, BORDER),
        ]
        for i in range(1, len(rows)):
            if i % 2 == 0:
                style.append(('BACKGROUND', (0, i), (-1, i), LIGHT_GRAY))
        trade_table.setStyle(TableStyle(style))
        story.append(trade_table)
        story.append(Spacer(1, 4))
        story.append(Paragraph(_t(t, 'slippage_note'), S['subtitle']))
    else:
        story.append(Paragraph(_t(t, 'table_no_data'), S['body']))
    story.append(Spacer(1, 18))

    # ── Fee context (informational) ──────────────────────────────────────
    fee_block = [Paragraph(_t(t, 'fee_heading'), S['section_h']),
                 Paragraph(_t(t, 'fee_disclaimer'), S['subtitle'])]
    fee_rows = [
        [Paragraph(_t(t, 'fee_rate_label'), S['td']), Paragraph(_fmt_num(share_pct * 100, 0, lang) + '%', S['td_r'])],
        [Paragraph(_t(t, 'fee_period_net'), S['td']), Paragraph(fmt_money(net_pnl, lang), S['td_r'])],
    ]
    if net_pnl > 0:
        fee_rows.append([Paragraph(_t(t, 'fee_estimated'), ParagraphStyle('fee_est', parent=S['td'], fontName='Helvetica-Bold')),
                          Paragraph(fmt_money(estimated_fee, lang), ParagraphStyle('fee_est_v', parent=S['td_r'], fontName='Helvetica-Bold'))])
    else:
        fee_rows.append([Paragraph(_t(t, 'fee_no_profit'), S['td']), Paragraph('', S['td_r'])])
    fee_table = Table(fee_rows, colWidths=[120 * mm, 54 * mm])
    fee_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.6, BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, BORDER),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    fee_block.append(fee_table)
    story.append(KeepTogether(fee_block))

    # ── Build ────────────────────────────────────────────────────────────
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=PAGE_SIZE,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=22 * mm,
        title=_t(t, 'doc_title'), author='FlinkTrade',
    )
    risk_url = f"{_app_url()}{i18n.page_urls(lang)['risk']}"
    canvas_cls = _make_footer_canvas(
        footer_prefix=_t_plain(t, 'footer_disclaimer'),
        link_text=_t_plain(t, 'footer_risk_link'),
        risk_url=risk_url,
        page_label_fmt=_t_plain(t, 'footer_page'),
    )
    doc.build(story, canvasmaker=canvas_cls)
    return buf.getvalue(), filename


def _app_url() -> str:
    import config
    return getattr(config, 'APP_URL', 'https://flinktrade.com').rstrip('/')
