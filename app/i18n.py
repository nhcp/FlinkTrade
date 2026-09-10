# ─────────────────────────────────────────────────────────────────────────────
#  i18n.py — Minimal bilingual (EN/DE) support for the public marketing pages.
#
#  No i18n framework (flask-babel etc.) existed anywhere in this app before
#  this file, and there's no reason to pull one in for six pages — this is a
#  plain dict-based lookup: page name -> lang -> {key: string}. Every string
#  is written out in full for both languages (no interpolation-heavy message
#  catalog), which keeps a translator's job (or a future proofreader's job)
#  simple: read en/de side by side for one page at a time.
#
#  SCOPE — this started out limited to 8 pages and has grown since; see
#  _PAGES below for the current, authoritative list (don't trust this
#  comment's page count, it goes stale — check _PAGES). /legal/terms,
#  /legal/privacy, and /legal/risk joined the bilingual set on 2026-09-07
#  (the previous English-only versions incorrectly described a Kraken-
#  Futures/leverage product FlinkTrade doesn't run — see git history for
#  that fix) and are NOT an exception to the note below anymore.
#  Everything else in the app (dashboard, account/settings, /performance
#  leaderboard itself, /login, /contact, strategy-lab, ...) stays
#  English-only for now — those pages weren't asked for and translating
#  them is a separate future pass. Nav links from a translated page to one
#  of those still-English-only pages intentionally point at the plain
#  English URL even when lang='de' — only the link LABEL is translated,
#  not a destination that doesn't exist yet.
#
#  broker-keys and live-portfolio are a special case: both
#  `{% extends "base.html" %}` — the shared authenticated-app shell
#  (sidebar nav, header) used by every other logged-in page (dashboard,
#  account, settings, strategy-lab, ...). Translating that shell is out of
#  scope (it would half-translate every other English-only authenticated
#  page too), so base.html's sidebar/header stay English even when
#  lang='de' on either page; only each page's own
#  {% block content %}/{% block scripts %} content is bilingual, with its
#  own compact language toggle inside that block (base.html has no toggle
#  of its own). base.html's `<html lang="...">`
#  now accepts an optional `lang` context var (defaults to 'en' via
#  Jinja's `default` filter) so broker-keys can correctly declare
#  lang="de" without affecting any other page that doesn't pass it.
#
#  DYNAMIC / BACKEND-AUTHORED STRINGS ARE OUT OF SCOPE.
#  performance_detail.html interpolates several strings that come from the
#  live trading data pipeline, not from this template: p.risk_note,
#  p.status_label, p.paper_since_note, and each trade's t.reason / t.direction
#  (app/live_research.py, app/live_research_weex.py, app/performance_data.py).
#  These are backend-authored, open-ended, and edited by a different
#  workstream — translating them would mean either (a) hardcoding a lookup
#  that silently goes stale the next time that pipeline adds a new note/
#  status/reason string, or (b) taking on translating a live data pipeline,
#  which is well beyond "add German language support to the pages". They
#  are left in English in both locales; only the static template chrome
#  around them (labels, headings, table headers) is translated.
#
#  LEGAL-PENDING PLACEHOLDERS — do not translate.
#  Two spots on these pages are explicit interim placeholders waiting on
#  real legal/compliance copy (see the matching HTML comments in
#  faq.html and every page's footer): the FAQ "Is this regulated" answer,
#  and the footer risk disclosure line. Both constants below are plain
#  strings (NOT lang-keyed dicts) used as-is regardless of `lang` — the
#  German page shows the exact same English placeholder sentence as the
#  English page, on purpose. The two language versions must not develop
#  two different pieces of placeholder legal text that then have to be
#  separately replaced and separately kept in sync; when real legal copy
#  is ready, translate it once and update both these call sites together.
# ─────────────────────────────────────────────────────────────────────────────

SUPPORTED_LANGS = ('en', 'de')
DEFAULT_LANG = 'en'

# ── Pending-legal placeholders (see module docstring — NOT translated) ─────
LEGAL_PLACEHOLDER_DISCLOSURE = (
    "Trading involves risk. Past performance does not guarantee future "
    "results. FlinkTrade does not provide investment advice."
)
LEGAL_PLACEHOLDER_FAQ_ANSWER = "This section is being finalized — check back soon."
# /performance's "Important Disclaimer" body paragraph — same treatment as
# the two placeholders above (see their comments): the template's own
# TODO(legal) comment already marks it provisional pending real
# CFTC-language legal review, so it stays this one English string in both
# locales rather than becoming two separately-drifting placeholder texts.
LEGAL_PLACEHOLDER_PERFORMANCE_DISCLAIMER = (
    "All results shown are from paper-trading systems using real market "
    "prices but no real money and no live orders placed on any exchange. "
    "Past performance is not indicative of future results. Trading "
    "cryptocurrency involves significant risk of loss, and thin, low-cap "
    "pairs like the ones on this page can have material differences "
    "between simulated and real execution."
)

# Affiliate/referral sign-up links for the two supported brokers. These are
# EXTERNAL destinations (weex.com / mexc.com), not internal site routes —
# deliberately NOT part of page_urls()/toggle_urls(), which only ever
# produce internal /de/ vs bare-English paths. The identical URL is used
# regardless of site language; only the surrounding prompt text (in
# BROKER_KEYS / PERFORMANCE_DETAIL's 'signup_prompt' / 'signup_here' keys)
# is translated.
REFERRAL_LINKS = {
    'MEXC': 'https://www.mexc.com/acquisition/custom-sign-up?shareCode=mexc-4A1Ns',
    'WEEX': 'https://www.weex.com/en/register?vipCode=j232',
}


def page_urls(lang: str) -> dict:
    """Lang-aware hrefs for the addressable in-scope pages (performance-
    detail and email verification need extra path segments so callers
    build those URLs themselves). English is unprefixed (default); German
    is /de/-prefixed."""
    prefix = '/de' if lang == 'de' else ''
    return {
        'home':                  prefix or '/',
        'pricing':               f'{prefix}/pricing',
        'faq':                   f'{prefix}/faq',
        'methodology':           f'{prefix}/methodology',
        'signup':                f'{prefix}/signup',
        'onboarding':            f'{prefix}/onboarding',
        'broker_keys':           f'{prefix}/broker-keys',
        'live_portfolio':        f'{prefix}/live-portfolio',
        'login':                 f'{prefix}/login',
        'contact':               f'{prefix}/contact',
        'how_it_works':          f'{prefix}/how-it-works',
        'performance':           f'{prefix}/performance',
        'performance_changelog': f'{prefix}/performance/changelog',
        'twofa_verify':          f'{prefix}/2fa-verify',
        'terms':                 f'{prefix}/legal/terms',
        'privacy':               f'{prefix}/legal/privacy',
        'risk':                  f'{prefix}/legal/risk',
    }


def resolve_lang(path: str) -> str:
    return 'de' if (path == '/de' or path.startswith('/de/')) else 'en'


def path_lang_prefix(path: str) -> str | None:
    """'de' / 'en' if the path is explicitly prefixed, else None (a bare,
    unprefixed path — its language is ambiguous from the URL alone; see
    the before_request hook in app/__init__.py, which is the only other
    caller)."""
    if path == '/de' or path.startswith('/de/'):
        return 'de'
    if path == '/en' or path.startswith('/en/'):
        return 'en'
    return None


def de_equivalent_path(app, path: str) -> str | None:
    """If `path` (a bare, unprefixed path) has a registered German
    equivalent, return it ('/de' + path, '/de' alone for the homepage);
    else None. Looks the candidate up against the app's real url_map
    rather than a hand-maintained list, so it can never drift out of sync
    with whichever pages actually have /de/ routes registered."""
    candidate = '/de' if path == '/' else '/de' + path
    try:
        app.url_map.bind('').match(candidate, method='GET')
        return candidate
    except Exception:
        return None


def toggle_urls(en_bare_path: str, de_path: str) -> dict:
    """Build the language TOGGLE's hrefs. Unlike ordinary same-language
    navigation links (page_urls()'s bare English / /de/-prefixed German),
    toggle targets must be explicit on BOTH sides — including English —
    even though page_urls('en') normally returns a bare path. If the
    toggle's English link were left bare, clicking "EN" while a 'de'
    language preference is stored in the session would immediately get
    redirected straight back to German by the preference-sync
    before_request hook (app/__init__.py) — the bare path alone can't
    signal "the user just explicitly chose English," only an explicit
    /en/ prefix can. de_path is already always prefixed by page_urls(),
    so only the English side needs forcing here."""
    en_prefixed = '/en' if en_bare_path == '/' else '/en' + en_bare_path
    return {'en': en_prefixed, 'de': de_path}


NAV = {
    'en': {
        'performance':  'Performance',
        'how_it_works': 'How It Works',
        'methodology':  'Methodology',
        'pricing':      'Pricing',
        'faq':          'FAQ',
        'sign_in':      'Sign In',
        'get_started':  'Get Started',
        'home':         'Home',
        'contact':      'Contact',
        'terms':        'Terms',
        'privacy':      'Privacy',
        'risk':         'Risk',
        'all_pairs':    'All Pairs',
    },
    'de': {
        'performance':  'Performance',
        'how_it_works': "So funktioniert's",
        'methodology':  'Methodik',
        'pricing':      'Preise',
        'faq':          'FAQ',
        'sign_in':      'Anmelden',
        'get_started':  'Jetzt starten',
        'home':         'Startseite',
        'contact':      'Kontakt',
        'terms':        'Nutzungsbedingungen',
        'privacy':      'Datenschutz',
        'risk':         'Risiko',
        'all_pairs':    'Alle Paare',
    },
}


LANDING = {
    'en': {
        'badge_with_count': '{n} bots live on MEXC &amp; WEEX',
        'badge_fallback':   'Live market-making bots, running now',
        'h1':               'FlinkTrade — Automated spread-capture trading, <span class="text-green-400">built on transparency.</span>',
        'subhead':          '10 market-making bots, running live across MEXC and WEEX. Every trade recorded, every result public, every methodology explained — see exactly how each bot has performed before you connect a single dollar.',
        'cta_performance':  'See live performance',
        'cta_get_started':  'Get started',
        'stat_bots':        'Bots live · MEXC &amp; WEEX',
        'stat_trades':      'Recorded trades',
        'stat_days':        'Days of public track record',
        'stat_disclosed':   'Trades disclosed, wins and losses',
        'stat_caption':     'Figures above are live from <a href="/performance" class="underline hover:text-gray-500">/performance</a> — same numbers shown there, updated on the same cadence.',
        'pillar1_title':    'Real, verified track records.',
        'pillar1_body':     'Every bot\'s history is public at <a href="/performance" class="text-green-400 hover:text-green-300 underline">flinktrade.com/performance</a> — real win rates, real fees, real slippage, updated continuously. No cherry-picked results, no hidden losers.',
        'pillar2_title':    'You keep custody of your funds.',
        'pillar2_body':     'Connect your own MEXC or WEEX account via API key — trade-only permissions, no withdrawal access, ever. Your money never leaves your exchange account.',
        'pillar3_title':    'Honest about risk.',
        'pillar3_body':     'Every bot\'s real drawdown, worst trade, and known weaknesses are disclosed openly — including the ones that haven\'t performed as well. We\'d rather you know the full picture than a polished one.',
        'choose_title':     'Choose your bot',
        'choose_body':      '10 bots across 2 exchanges (MEXC, WEEX), each independently quoting a resting bid/ask spread and capturing the difference. Pick the ones that match your risk tolerance — view each bot\'s full history, fees, and drawdown before connecting.',
        'choose_cta':       'View all 10 bots →',
        'how_title':        'How it works',
        'step1':            'Sign up and review our live performance page',
        'step2':            'Choose a bot (or several) that fits your goals',
        'step3':            'Connect your exchange account via a trade-only API key — we walk you through exact permissions',
        'step4':            'Track your real results on your personal dashboard, with reports whenever you want them',
    },
    'de': {
        'badge_with_count': '{n} Bots live auf MEXC &amp; WEEX',
        'badge_fallback':   'Live Market-Making-Bots, jetzt aktiv',
        'h1':               'FlinkTrade — Automatisiertes Spread-Capture-Trading, <span class="text-green-400">gebaut auf Transparenz.</span>',
        'subhead':          '10 Market-Making-Bots, live im Einsatz auf MEXC und WEEX. Jeder Trade wird erfasst, jedes Ergebnis ist öffentlich einsehbar, jede Methodik ist erklärt — sehen Sie genau, wie sich jeder Bot geschlagen hat, bevor Sie auch nur einen Dollar verbinden.',
        'cta_performance':  'Live-Performance ansehen',
        'cta_get_started':  'Jetzt starten',
        'stat_bots':        'Bots live · MEXC &amp; WEEX',
        'stat_trades':      'Erfasste Trades',
        'stat_days':        'Tage öffentlicher Track Record',
        'stat_disclosed':   'Trades offengelegt, Gewinne wie Verluste',
        'stat_caption':     'Die Zahlen oben stammen live von <a href="/performance" class="underline hover:text-gray-500">/performance</a> — dieselben Zahlen wie dort, im selben Takt aktualisiert.',
        'pillar1_title':    'Echte, verifizierte Track Records.',
        'pillar1_body':     'Die Historie jedes Bots ist öffentlich auf <a href="/performance" class="text-green-400 hover:text-green-300 underline">flinktrade.com/performance</a> einsehbar — echte Gewinnraten, echte Gebühren, echter Slippage, laufend aktualisiert. Keine Rosinenpickerei bei den Ergebnissen, keine versteckten Verlierer.',
        'pillar2_title':    'Sie behalten die Kontrolle über Ihr Guthaben.',
        'pillar2_body':     'Verbinden Sie Ihr eigenes MEXC- oder WEEX-Konto per API-Schlüssel — ausschließlich Handelsrechte, niemals Auszahlungszugriff. Ihr Geld verlässt Ihr Exchange-Konto zu keinem Zeitpunkt.',
        'pillar3_title':    'Ehrlich beim Risiko.',
        'pillar3_body':     'Der reale Drawdown, der schlechteste Trade und bekannte Schwächen jedes Bots werden offen dargelegt — auch bei den Bots, die schlechter abgeschnitten haben. Wir zeigen Ihnen lieber das vollständige Bild als ein geschöntes.',
        'choose_title':     'Wählen Sie Ihren Bot',
        'choose_body':      '10 Bots auf 2 Exchanges (MEXC, WEEX) — jeder stellt unabhängig einen Geld-/Brief-Spread und erfasst die Differenz. Wählen Sie die Bots, die zu Ihrer Risikobereitschaft passen — sehen Sie sich vollständige Historie, Gebühren und Drawdown jedes Bots an, bevor Sie sich verbinden.',
        'choose_cta':       'Alle 10 Bots ansehen →',
        'how_title':        "So funktioniert's",
        'step1':            'Registrieren und unsere Live-Performance-Seite prüfen',
        'step2':            'Einen Bot (oder mehrere) wählen, der zu Ihren Zielen passt',
        'step3':            'Ihr Exchange-Konto über einen reinen Handels-API-Schlüssel verbinden — wir erklären Ihnen genau, welche Berechtigungen nötig sind',
        'step4':            'Ihre echten Ergebnisse im persönlichen Dashboard verfolgen, mit Reports, wann immer Sie sie wollen',
    },
}

PRICING = {
    'en': {
        'title':          'Pricing — FlinkTrade',
        'h1':             'Simple, aligned pricing',
        'subhead':        'No subscription. No fee unless you profit.',
        'badge':          'HOW WE CHARGE',
        'pct_label':      'of net profit, calculated monthly',
        'body':           'We charge 50% of net profit, calculated monthly, after fees and costs. If a bot doesn\'t make you money in a given month, you owe nothing that month. Our incentive is the same as yours: real, sustained performance — not signups.',
        'cta':            'Get Started',
        'how_title':      'How it works',
        'step1_title':    'Connect a bot for free',
        'step1_body':     'No subscription, no upfront cost. Your bot trades using your own exchange API key.',
        'step2_title':    'We calculate monthly, after fees and costs',
        'step2_body':     'On a set day each month, we calculate that bot\'s net profit — after exchange fees and other real costs.',
        'step3_title':    'We only invoice if you profited',
        'step3_body':     'No net profit that month means no invoice that month. We only get paid when you do.',
        'footnote':       'Live trading requires your own MEXC or WEEX API keys. All trades run on your own exchange account — we never hold your funds.',
        'footnote_link':  'Risk disclaimer',
    },
    'de': {
        'title':          'Preise — FlinkTrade',
        'h1':             'Einfache, faire Preise',
        'subhead':        'Kein Abo. Keine Gebühr, außer Sie erzielen Gewinn.',
        'badge':          'SO BERECHNEN WIR',
        'pct_label':      'des Nettogewinns, monatlich berechnet',
        'body':           'Wir berechnen 50 % des Nettogewinns, monatlich ermittelt, nach Gebühren und Kosten. Erwirtschaftet ein Bot in einem Monat kein Geld für Sie, zahlen Sie in diesem Monat nichts. Unser Anreiz ist derselbe wie Ihrer: echte, nachhaltige Performance — nicht Anmeldungen.',
        'cta':            'Jetzt starten',
        'how_title':      "So funktioniert's",
        'step1_title':    'Einen Bot kostenlos verbinden',
        'step1_body':     'Kein Abo, keine Vorabkosten. Ihr Bot handelt über Ihren eigenen Exchange-API-Schlüssel.',
        'step2_title':    'Wir rechnen monatlich ab, nach Gebühren und Kosten',
        'step2_body':     'An einem festen Tag im Monat ermitteln wir den Nettogewinn dieses Bots — nach Exchange-Gebühren und anderen tatsächlichen Kosten.',
        'step3_title':    'Wir stellen nur in Rechnung, wenn Sie profitiert haben',
        'step3_body':     'Kein Nettogewinn in diesem Monat bedeutet keine Rechnung in diesem Monat. Wir werden nur bezahlt, wenn Sie es auch werden.',
        'footnote':       'Live-Trading erfordert Ihre eigenen MEXC- oder WEEX-API-Schlüssel. Alle Trades laufen über Ihr eigenes Exchange-Konto — wir verwahren Ihr Guthaben zu keinem Zeitpunkt.',
        'footnote_link':  'Risikohinweise',
    },
}

FAQ = {
    'en': {
        'title':       'FAQ — FlinkTrade',
        'h1':          'Frequently asked questions',
        'subhead':     'Straight answers about custody, risk, and how connecting a bot actually works.',
        'q1':          'Do you ever have access to my funds?',
        'a1':          'No. You connect your own exchange account via an API key with trade-only permissions — withdrawal access is never required and we actively warn you if your key has it enabled. Your funds stay in your own account at all times.',
        'q2':          'What if a bot loses money?',
        'a2':          'Every bot\'s real drawdown and worst-case trades are shown on our performance page. Markets carry real risk, and results vary — you should review a bot\'s full history before connecting, and only risk what you\'re prepared to lose.',
        'q3':          'Which exchanges are supported?',
        'a3':          'MEXC and WEEX currently, with more planned.',
        'q4':          'Can I disconnect at any time?',
        'a4':          'Yes, immediately, from your dashboard. Disconnecting fully removes your stored credentials from our systems.',
        'q5':          'Is this regulated / who are you?',
        # a5 is LEGAL_PLACEHOLDER_FAQ_ANSWER, not part of this dict — see module docstring
        'more_title':  'Still have questions?',
        'more_body':   'Review the full track record or reach out directly.',
        'more_cta1':   'See live performance',
        'more_cta2':   'Contact us',
    },
    'de': {
        'title':       'FAQ — FlinkTrade',
        'h1':          'Häufig gestellte Fragen',
        'subhead':     'Klare Antworten zu Verwahrung, Risiko und wie das Verbinden eines Bots tatsächlich funktioniert.',
        'q1':          'Habt ihr jemals Zugriff auf mein Guthaben?',
        'a1':          'Nein. Sie verbinden Ihr eigenes Exchange-Konto über einen API-Schlüssel mit ausschließlich Handelsrechten — Auszahlungszugriff wird nie benötigt, und wir warnen Sie aktiv, falls Ihr Schlüssel diesen dennoch aktiviert hat. Ihr Guthaben bleibt jederzeit in Ihrem eigenen Konto.',
        'q2':          'Was, wenn ein Bot Geld verliert?',
        'a2':          'Der reale Drawdown und die schlechtesten Trades jedes Bots werden auf unserer Performance-Seite gezeigt. Märkte bergen echtes Risiko, und Ergebnisse schwanken — prüfen Sie die vollständige Historie eines Bots, bevor Sie sich verbinden, und riskieren Sie nur, was Sie zu verlieren bereit sind.',
        'q3':          'Welche Exchanges werden unterstützt?',
        'a3':          'Aktuell MEXC und WEEX, weitere sind geplant.',
        'q4':          'Kann ich jederzeit die Verbindung trennen?',
        'a4':          'Ja, sofort, direkt aus Ihrem Dashboard. Beim Trennen werden Ihre gespeicherten Zugangsdaten vollständig aus unseren Systemen gelöscht.',
        'q5':          'Seid ihr reguliert / wer seid ihr?',
        'more_title':  'Noch Fragen?',
        'more_body':   'Schauen Sie sich den vollständigen Track Record an oder kontaktieren Sie uns direkt.',
        'more_cta1':   'Live-Performance ansehen',
        'more_cta2':   'Kontaktieren Sie uns',
    },
}

METHODOLOGY = {
    'en': {
        'title':      'Methodology — FlinkTrade',
        'h1':         'How we actually validate a bot before you ever see it',
        'subhead':    'Every bot on this platform goes through the same process before being listed:',
        'step1_title':'Paper validation',
        'step1_body': 'Weeks of live paper trading against real market prices, with every trade recorded.',
        'step2_title':'Stress testing',
        'step2_body': 'Simulated toxic order flow and adverse conditions, to see how the strategy holds up when things go wrong, not just when they go right.',
        'step3_title':'Negative controls',
        'step3_body': 'Every bot is checked against a random/shuffled-price baseline, repeatedly, to make sure its results reflect a real edge and not statistical luck.',
        'step4_title':'Staged live testing',
        'step4_body': 'Small real capital, tight limits, before anything is offered at full size.',
        'changelog_link': "See exactly what's been run so far →",
        'callout':    'We show every bot that\'s gone through this process — including the ones with weaker results. A platform that only shows winners isn\'t being honest with you.',
        'footnote':   'Full detail on what\'s actually been run against this cohort — pre-registered gates, negative-control results, and toxic-flow stress test results — is on the <a href="/performance#how-we-validate" class="underline hover:text-gray-400">performance page</a>.',
    },
    'de': {
        'title':      'Methodik — FlinkTrade',
        'h1':         'So validieren wir einen Bot wirklich, bevor Sie ihn je zu Gesicht bekommen',
        'subhead':    'Jeder Bot auf dieser Plattform durchläuft denselben Prozess, bevor er gelistet wird:',
        'step1_title':'Paper-Trading-Validierung',
        'step1_body': 'Wochenlanges Live-Paper-Trading gegen echte Marktpreise, wobei jeder Trade erfasst wird.',
        'step2_title':'Stresstests',
        'step2_body': 'Simulierter toxischer Orderflow und widrige Bedingungen, um zu sehen, wie sich die Strategie schlägt, wenn es schlecht läuft — nicht nur, wenn es gut läuft.',
        'step3_title':'Negativkontrollen',
        'step3_body': 'Jeder Bot wird wiederholt gegen eine Baseline aus zufälligen/durchmischten Preisen geprüft, um sicherzustellen, dass seine Ergebnisse einen echten Vorteil widerspiegeln und nicht statistisches Glück.',
        'step4_title':'Gestuftes Live-Testing',
        'step4_body': 'Kleines echtes Kapital, enge Limits, bevor irgendetwas in voller Größe angeboten wird.',
        'changelog_link': 'Sehen Sie genau, was bisher durchgeführt wurde →',
        'callout':    'Wir zeigen jeden Bot, der diesen Prozess durchlaufen hat — auch die mit schwächeren Ergebnissen. Eine Plattform, die nur Gewinner zeigt, ist nicht ehrlich zu Ihnen.',
        'footnote':   'Alle Details zu dem, was tatsächlich mit dieser Kohorte durchgeführt wurde — vorregistrierte Gates, Ergebnisse der Negativkontrollen und Resultate der Toxic-Flow-Stresstests — finden Sie auf der <a href="/performance#how-we-validate" class="underline hover:text-gray-400">Performance-Seite</a>.',
    },
}

SIGNUP = {
    'en': {
        'title':            'Sign Up — FlinkTrade',
        'h1':               'Create your account',
        'subhead':          'See exactly what you\'re signing up for — every bot\'s full history is public before you create an account.',
        'view_performance': 'View live performance',
        'label_full_name':  'Full Name',
        'label_username':   'Username',
        'label_email':      'Email',
        'label_phone':      'Phone Number',
        'label_address':    'Address',
        'label_country':    'Country',
        'label_preferred_language': 'Email Language',
        'lang_option_en':   'English',
        'lang_option_de':   'German',
        'label_password':   'Password',
        'ph_full_name':     'John Smith',
        'ph_address':       'Street, City, Country',
        'ph_country':       'Country',
        'ph_password':      'At least 6 characters',
        'tos_agree_pre':    'I agree to the',
        'tos_terms':        'Terms of Service',
        'tos_and1':         ',',
        'tos_privacy':      'Privacy Policy',
        'tos_and2':         ', and',
        'tos_risk':         'Risk Disclosure',
        'tos_end':          '.',
        'btn_create':       'Create Account',
        'btn_creating':     'Creating account...',
        'green_box':        'By signing up, you agree to our <a href="/legal/terms" target="_blank" class="underline hover:no-underline">Terms</a> and <a href="/legal/risk" target="_blank" class="underline hover:no-underline">Risk Disclosure</a>. No payment required until you choose to connect a bot.',
        'have_account':     'Already have an account?',
        'sign_in':          'Sign in',
        'verify_h1':        'Check your email',
        'verify_sent_to':   'We sent a verification link to',
        'verify_body':      'Click the link in the email to activate your account. Check your spam folder if you don\'t see it.',
        'btn_resend':       'Resend email',
        'back_to_login':    'Back to login',
        'bottom_note':      'No payment required until you choose to connect a bot.',
        'err_full_name':    'Please enter your full name',
        'err_username':     'Please enter a username',
        'err_email':        'Please enter your email',
        'err_password':     'Please enter a password',
        'err_tos':          'Please accept the Terms of Service to continue',
        'err_pw_length':    'Password must be at least 6 characters',
        'err_signup_failed':'Signup failed',
        'err_connection':   'Connection error — is the server running?',
        'resend_sending':   'Sending...',
        'resend_sent':      'Sent',
        'resend_msg':       'Sent! Check your inbox and spam folder.',
    },
    'de': {
        'title':            'Registrieren — FlinkTrade',
        'h1':               'Konto erstellen',
        'subhead':          'Sehen Sie genau, wofür Sie sich anmelden — die vollständige Historie jedes Bots ist öffentlich einsehbar, bevor Sie ein Konto erstellen.',
        'view_performance': 'Live-Performance ansehen',
        'label_full_name':  'Vollständiger Name',
        'label_username':   'Benutzername',
        'label_email':      'E-Mail',
        'label_phone':      'Telefonnummer',
        'label_address':    'Adresse',
        'label_country':    'Land',
        'label_preferred_language': 'E-Mail-Sprache',
        'lang_option_en':   'Englisch',
        'lang_option_de':   'Deutsch',
        'label_password':   'Passwort',
        'ph_full_name':     'Max Mustermann',
        'ph_address':       'Straße, Stadt, Land',
        'ph_country':       'Land',
        'ph_password':      'Mindestens 6 Zeichen',
        'tos_agree_pre':    'Ich stimme den',
        'tos_terms':        'Nutzungsbedingungen',
        'tos_and1':         ', der',
        'tos_privacy':      'Datenschutzerklärung',
        'tos_and2':         'und den',
        'tos_risk':         'Risikohinweisen',
        'tos_end':          'zu.',
        'btn_create':       'Konto erstellen',
        'btn_creating':     'Konto wird erstellt …',
        'green_box':        'Mit der Anmeldung stimmen Sie unseren <a href="/legal/terms" target="_blank" class="underline hover:no-underline">Nutzungsbedingungen</a> und <a href="/legal/risk" target="_blank" class="underline hover:no-underline">Risikohinweisen</a> zu. Keine Zahlung erforderlich, bis Sie sich für einen Bot entscheiden.',
        'have_account':     'Bereits ein Konto?',
        'sign_in':          'Anmelden',
        'verify_h1':        'Überprüfen Sie Ihre E-Mails',
        'verify_sent_to':   'Wir haben einen Bestätigungslink gesendet an',
        'verify_body':      'Klicken Sie auf den Link in der E-Mail, um Ihr Konto zu aktivieren. Schauen Sie im Spam-Ordner nach, falls Sie sie nicht finden.',
        'btn_resend':       'E-Mail erneut senden',
        'back_to_login':    'Zurück zum Login',
        'bottom_note':      'Keine Zahlung erforderlich, bis Sie sich für einen Bot entscheiden.',
        'err_full_name':    'Bitte geben Sie Ihren vollständigen Namen ein',
        'err_username':     'Bitte geben Sie einen Benutzernamen ein',
        'err_email':        'Bitte geben Sie Ihre E-Mail-Adresse ein',
        'err_password':     'Bitte geben Sie ein Passwort ein',
        'err_tos':          'Bitte akzeptieren Sie die Nutzungsbedingungen, um fortzufahren',
        'err_pw_length':    'Das Passwort muss mindestens 6 Zeichen lang sein',
        'err_signup_failed':'Registrierung fehlgeschlagen',
        'err_connection':   'Verbindungsfehler — läuft der Server?',
        'resend_sending':   'Wird gesendet …',
        'resend_sent':      'Gesendet',
        'resend_msg':       'Gesendet! Prüfen Sie Ihren Posteingang und Spam-Ordner.',
    },
}

# Post-signup onboarding wizard (4 steps). bullet3 on step 1 reuses
# LEGAL_PLACEHOLDER_DISCLOSURE directly (see module docstring) rather than
# a lang-keyed key here — same placeholder string in both locales.
ONBOARDING = {
    'en': {
        'title':              'Getting Started — FlinkTrade',
        'step1_h1':            'Welcome to FlinkTrade',
        'step1_sub':           'Before you start, please read and accept the following.',
        'bullet1':             'Every bot is paper-validated first — weeks of live paper trading against real market prices, no real money involved. When you\'re ready for live trading, connect your own MEXC or WEEX account via API key — trade-only permissions, no withdrawal access, ever. Your money never leaves your exchange account.',
        'bullet2':             'We charge 50% of net profit, calculated monthly, above your high watermark. Nothing charged on a losing month.',
        'check_risk':          'I understand that trading involves risk of loss, and past performance is not indicative of future results.',
        'tos_pre':             'I agree to the',
        'tos_terms':           'Terms of Service',
        'tos_mid':             'and',
        'tos_privacy':         'Privacy Policy',
        'tos_end':             '.',
        'err_checkboxes':      'Please accept both checkboxes to continue.',
        'btn_continue1':       'I Understand — Continue →',

        'step2_h2':            'Connect a Broker',
        'step2_sub':           'Optional — needed only for live trading. Paper trading works without this.',
        'step2_info':          'Connect your own MEXC or WEEX account via API key — trade-only permissions, no withdrawal access, ever. Keys are encrypted at rest and verified live against your broker before anything is saved — we never see them in plain text.',
        'btn_connect_broker':  'Connect a Broker →',
        'btn_skip_broker':     "Skip — I'll connect later",

        'step3_h2':            'Quick Preferences',
        'step3_sub':           'These can be changed any time in Settings.',
        'mode_label':          'How do you want to start?',
        'mode_paper_title':    '📄 Paper Trading',
        'mode_paper_body':     'Real market prices, no real money, no risk.',
        'mode_live_title':     '🔴 Live Trading',
        'mode_live_body':      'Real money. Requires a connected MEXC or WEEX account.',
        'telegram_label':      'Telegram Alerts',
        'telegram_sub':        'Get trade notifications on your phone. You can configure this in Settings.',
        'telegram_enable':     'Enable Telegram alerts',
        'btn_save_continue':   'Save &amp; Continue →',

        'step4_h2':            "You're all set!",
        'step4_sub':           'Your paper trading account is ready. The bot will start scanning for signals immediately.',
        'stat1_value':         'PAPER',
        'stat1_label':         'Trading mode',
        'stat2_value':         'MEXC &amp; WEEX',
        'stat2_label':         'Supported exchanges',
        'stat3_value':         '50%',
        'stat3_label':         'Profit share',
        'btn_dashboard':       'Go to Dashboard →',
        'btn_loading':         'Loading…',
        'footnote':            'You can change all settings from the sidebar at any time.',
    },
    'de': {
        'title':              'Erste Schritte — FlinkTrade',
        'step1_h1':            'Willkommen bei FlinkTrade',
        'step1_sub':           'Bevor Sie starten, lesen und akzeptieren Sie bitte Folgendes.',
        'bullet1':             'Jeder Bot wird zunächst im Paper-Trading validiert — wochenlanges Live-Paper-Trading gegen echte Marktpreise, ohne echtes Geld. Sobald Sie bereit für Live-Trading sind, verbinden Sie Ihr eigenes MEXC- oder WEEX-Konto per API-Schlüssel — ausschließlich Handelsrechte, niemals Auszahlungszugriff. Ihr Geld verlässt Ihr Exchange-Konto zu keinem Zeitpunkt.',
        'bullet2':             'Wir berechnen 50 % des Nettogewinns, monatlich ermittelt, oberhalb Ihres bisherigen Höchststands. In einem Verlustmonat fällt keine Gebühr an.',
        'check_risk':          'Mir ist bewusst, dass beim Handel ein Verlustrisiko besteht und vergangene Wertentwicklungen kein Indikator für zukünftige Ergebnisse sind.',
        'tos_pre':             'Ich stimme den',
        'tos_terms':           'Nutzungsbedingungen',
        'tos_mid':             'und der',
        'tos_privacy':         'Datenschutzerklärung',
        'tos_end':             'zu.',
        'err_checkboxes':      'Bitte akzeptieren Sie beide Kontrollkästchen, um fortzufahren.',
        'btn_continue1':       'Verstanden — Weiter →',

        'step2_h2':            'Broker verbinden',
        'step2_sub':           'Optional — nur für Live-Trading nötig. Paper-Trading funktioniert auch ohne dies.',
        'step2_info':          'Verbinden Sie Ihr eigenes MEXC- oder WEEX-Konto per API-Schlüssel — ausschließlich Handelsrechte, niemals Auszahlungszugriff. Schlüssel werden verschlüsselt gespeichert und live bei Ihrem Broker verifiziert, bevor etwas gespeichert wird — wir sehen sie nie im Klartext.',
        'btn_connect_broker':  'Broker verbinden →',
        'btn_skip_broker':     'Überspringen — ich verbinde später',

        'step3_h2':            'Kurze Einstellungen',
        'step3_sub':           'Diese können jederzeit in den Einstellungen geändert werden.',
        'mode_label':          'Wie möchten Sie starten?',
        'mode_paper_title':    '📄 Paper-Trading',
        'mode_paper_body':     'Echte Marktpreise, kein echtes Geld, kein Risiko.',
        'mode_live_title':     '🔴 Live-Trading',
        'mode_live_body':      'Echtes Geld. Erfordert ein verbundenes MEXC- oder WEEX-Konto.',
        'telegram_label':      'Telegram-Benachrichtigungen',
        'telegram_sub':        'Erhalten Sie Trade-Benachrichtigungen auf Ihr Telefon. Sie können dies in den Einstellungen konfigurieren.',
        'telegram_enable':     'Telegram-Benachrichtigungen aktivieren',
        'btn_save_continue':   'Speichern &amp; Weiter →',

        'step4_h2':            'Alles bereit!',
        'step4_sub':           'Ihr Paper-Trading-Konto ist bereit. Der Bot beginnt sofort mit der Signalsuche.',
        'stat1_value':         'PAPER',
        'stat1_label':         'Trading-Modus',
        'stat2_value':         'MEXC &amp; WEEX',
        'stat2_label':         'Unterstützte Exchanges',
        'stat3_value':         '50%',
        'stat3_label':         'Gewinnbeteiligung',
        'btn_dashboard':       'Zum Dashboard →',
        'btn_loading':         'Wird geladen…',
        'footnote':            'Sie können alle Einstellungen jederzeit über die Seitenleiste ändern.',
    },
}

# Per-bot detail page. Note: p.risk_note / p.status_label / p.paper_since_note
# / trade reason & direction values are backend-authored and NOT translated
# here — see module docstring.
PERFORMANCE_DETAIL = {
    'en': {
        'title_suffix':      '— Live Performance — flinktrade.com',
        'all_pairs':         'All Pairs',
        'status_suspended':  'Suspended',
        'status_live':       'Live',
        'desc_quoting':      'Market-making bot quoting a resting bid/ask spread on {pair}.',
        'desc_live_since':   'Live since {date}',
        'desc_days_trades':  '— {days} days running, {trades} trades.',
        'desc_see_validate': 'See <a href="/performance#how-we-validate" class="text-gray-300 underline hover:text-white">How We Validate</a> for methodology.',
        'know_title':        'What you should know',
        'know_weakest':      'This bot has underperformed relative to others in the lineup — win rate and returns are meaningfully lower than the group average. Included for full transparency, not as a recommendation.',
        'know_default':      '{exchange}-listed market maker on {pair}, {status}, {days} days of recorded history across {trades} trades. Review the full trade history and drawdown above before connecting.',
        'stat_total_trades': 'Total Trades',
        'stat_win_rate':     'Win Rate',
        'stat_realized_pnl': 'Realized P&amp;L',
        'stat_best_worst':   'Best / Worst Trade',
        'chart_cum_pnl':     'Cumulative P&amp;L (%)',
        'chart_cum_wr':      'Cumulative Win Rate (%)',
        'no_closed_trades':  'No closed trades yet.',
        'last_24h':          'Last 24 Hours',
        'closed_24h':        'Closed (24h)',
        'open_now':          'Open Now',
        'gross_24h':         'Gross % (24h)',
        'net_pnl_24h':       'Net P&amp;L % (24h)',
        'none_closed_24h':   'No trades closed in the last 24h.',
        'pending_settlement':'{n} closed, pending settlement.',
        'gross':             'Gross:',
        'fee':               'Fee:',
        'slippage':          'Slippage:',
        'net':               'Net:',
        'n_of_m_pending':    '({n} of {m} pending settlement)',
        'open_position':     'Open Position',
        'th_position':       'Position',
        'th_entry':          'Entry',
        'th_last_bar':       'Last-Bar Price',
        'th_unrealized':     'Unrealized P&amp;L',
        'th_time_open':      'Time Open',
        'no_open_position':  'No open position',
        'closed_trades_24h': 'Closed Trades (24h)',
        'none_closed_24h_full': 'No trades closed in the last 24 hours',
        'closed_trades':     'Closed Trades',
        'no_closed_yet':     'No closed trades yet',
        'th_num':            '#',
        'th_gross_pct':      'Gross %',
        'th_fee_pct':        'Fee %',
        'th_slippage':       'Slippage',
        'th_net_pnl_pct':    'Net P&amp;L %',
        'th_duration':       'Duration',
        'th_reason':         'Reason',
        'th_closed':         'Closed',
        'pending':           'pending',
        'pending_tooltip':   'Not yet computed for this trade',
        'connect_prompt':    'Ready to connect your own exchange account to this bot?',
        'connect_cta':       'Connect this bot →',
        'signup_prompt':     "Don't have a {broker} account yet?",
        'signup_here':       'Sign up here',
    },
    'de': {
        'title_suffix':      '— Live-Performance — flinktrade.com',
        'all_pairs':         'Alle Paare',
        'status_suspended':  'Pausiert',
        'status_live':       'Live',
        'desc_quoting':      'Market-Making-Bot, der einen Geld-/Brief-Spread auf {pair} stellt.',
        'desc_live_since':   'Live seit {date}',
        'desc_days_trades':  '— seit {days} Tagen aktiv, {trades} Trades.',
        'desc_see_validate': 'Siehe <a href="/performance#how-we-validate" class="text-gray-300 underline hover:text-white">Wie wir validieren</a> für die Methodik.',
        'know_title':        'Was Sie wissen sollten',
        'know_weakest':      'Dieser Bot hat im Vergleich zu den anderen im Lineup unterdurchschnittlich abgeschnitten — Gewinnrate und Rendite liegen spürbar unter dem Gruppendurchschnitt. Aus Gründen voller Transparenz aufgeführt, nicht als Empfehlung.',
        'know_default':      'Market Maker auf {exchange} für {pair}, {status}, {days} Tage erfasste Historie über {trades} Trades. Prüfen Sie die vollständige Trade-Historie und den Drawdown oben, bevor Sie sich verbinden.',
        'stat_total_trades': 'Trades gesamt',
        'stat_win_rate':     'Gewinnrate',
        'stat_realized_pnl': 'Realisierter P&amp;L',
        'stat_best_worst':   'Bester / Schlechtester Trade',
        'chart_cum_pnl':     'Kumulierter P&amp;L (%)',
        'chart_cum_wr':      'Kumulierte Gewinnrate (%)',
        'no_closed_trades':  'Noch keine geschlossenen Trades.',
        'last_24h':          'Letzte 24 Stunden',
        'closed_24h':        'Geschlossen (24h)',
        'open_now':          'Aktuell offen',
        'gross_24h':         'Brutto % (24h)',
        'net_pnl_24h':       'Netto-P&amp;L % (24h)',
        'none_closed_24h':   'Keine Trades in den letzten 24h geschlossen.',
        'pending_settlement':'{n} geschlossen, Abrechnung ausstehend.',
        'gross':             'Brutto:',
        'fee':               'Gebühr:',
        'slippage':          'Slippage:',
        'net':               'Netto:',
        'n_of_m_pending':    '({n} von {m} Abrechnung ausstehend)',
        'open_position':     'Offene Position',
        'th_position':       'Position',
        'th_entry':          'Einstieg',
        'th_last_bar':       'Preis (letzte Bar)',
        'th_unrealized':     'Unrealisierter P&amp;L',
        'th_time_open':      'Offen seit',
        'no_open_position':  'Keine offene Position',
        'closed_trades_24h': 'Geschlossene Trades (24h)',
        'none_closed_24h_full': 'Keine Trades in den letzten 24 Stunden geschlossen',
        'closed_trades':     'Geschlossene Trades',
        'no_closed_yet':     'Noch keine geschlossenen Trades',
        'th_num':            '#',
        'th_gross_pct':      'Brutto %',
        'th_fee_pct':        'Gebühr %',
        'th_slippage':       'Slippage',
        'th_net_pnl_pct':    'Netto-P&amp;L %',
        'th_duration':       'Dauer',
        'th_reason':         'Grund',
        'th_closed':         'Geschlossen',
        'pending':           'ausstehend',
        'pending_tooltip':   'Für diesen Trade noch nicht berechnet',
        'connect_prompt':    'Bereit, Ihr eigenes Exchange-Konto mit diesem Bot zu verbinden?',
        'connect_cta':       'Diesen Bot verbinden →',
        'signup_prompt':     'Haben Sie noch kein {broker}-Konto?',
        'signup_here':       'Hier registrieren',
    },
}

# broker-keys — the credential connect/disconnect wizard. Unlike the other
# pages, most of this content is generated client-side (loadConnections(),
# openWizard(), etc. in broker_keys.html's <script>), so this dict is
# consumed BOTH server-side (Jinja, for the static wizard markup) and
# client-side (dumped into `const T = {{ t | tojson }};` and read by the
# page's JS — see app/i18n.py module docstring on why base.html itself
# stays untranslated). `{placeholder}` tokens are filled with Python
# .format() server-side and with a small JS fmt() helper client-side.
#
# err_verification_failed / err_disconnect_failed are ONLY the generic
# fallback shown when the backend gives no specific message — a real
# broker/API error (e.g. "Invalid API-key, IP, or permissions") comes
# from app/broker_credentials.py + app/brokers/*_client.py, which surface
# the broker's own English-language error text; that is backend-authored
# and open-ended (broker error strings), same category as
# performance_detail's p.risk_note etc. — not translated here.
BROKER_KEYS = {
    'en': {
        'h1':                      'Broker API Keys',
        'subhead':                 'Connect your exchange accounts for live trading. Keys are encrypted at rest and are never shown again after saving — this page only ever displays connection status.',
        'connections_heading':     'Your Connections',
        'btn_connect_new':         '+ Connect New Broker',
        'loading':                 'Loading…',
        'no_connections':          'No broker connections yet. Click "Connect New Broker" to add your first API key.',
        'failed_to_load':          'Failed to load connections.',
        'wizard_title_connect':    'Connect a Broker',
        'wizard_title_reconnect':  'Reconnect {broker} · {pair}',
        'step1_title':             'Step 1 — Choose broker &amp; pair',
        'step1_sub':               'Select which exchange and trading pair this API key is for.',
        'label_broker':            'Broker',
        'ph_select_broker':        'Select broker…',
        'label_pair':              'Trading Pair',
        'ph_select_broker_first':  'Select broker first…',
        'ph_select_pair':          'Select pair…',
        'signup_prompt':           "Don't have a {broker} account yet?",
        'signup_here':             'Sign up here',
        'btn_next':                'Next',
        'step2_title':             'Step 2 — Allowlist our server IP',
        'step2_sub':               "Add this IP address to your API key's IP allowlist on your broker — most exchanges reject API requests from unlisted IPs.",
        'btn_copy':                'Copy',
        'btn_copied':              'Copied!',
        'step2_note':              'On your broker\'s API management page, find "IP Whitelist" / "IP Allowlist" and add the address above <em>before</em> creating or saving your key — some exchanges lock the allowlist once a key is created.',
        'btn_back':                'Back',
        'step3_title':             'Step 3 — Grant the right permissions',
        'step3_sub':               'When creating the key on your broker, grant exactly these permissions:',
        'perm_read':               'Read',
        'perm_read_note':          'Required — view balances',
        'perm_trade':              'Trade Spot',
        'perm_trade_note':         'Required — place/cancel orders',
        'perm_withdrawal':         'Withdrawal',
        'perm_withdrawal_note':    'Do NOT enable',
        'step3_warning':           "If we detect withdrawal permission enabled on a key you submit, we will refuse to save it — you'll need to go back to your broker, delete that key, and generate a new one without Withdrawal enabled.",
        'step4_title':             'Step 4 — Enter your API credentials',
        'step4_sub':               'Submitted values are encrypted immediately and verified live against your broker before anything is saved permanently. We never display them again after this step.',
        'label_api_key':           'API Key',
        'label_secret_key':        'Secret Key',
        'label_passphrase':        'Passphrase',
        'btn_verify_connect':      'Verify & Connect',
        'verifying':               'Verifying…',
        'success_connected':       'Connected',
        'success_reconnected':     'Reconnected',
        'confirmed_permissions':   'Confirmed permissions',
        'read_trade_spot_only':    'Read + Trade Spot only',
        'live_balance_snapshot':   'Live balance snapshot',
        'no_balances_yet':         'No balances yet — account is empty or funds not yet deposited.',
        'btn_done':                'Done',
        'disconnect_title':        'Confirm Disconnect',
        'disconnect_body_pre':     'Disconnecting',
        'disconnect_body_post':    "permanently deletes the stored key — this can't be undone. Re-enter your password to confirm.",
        'label_password':          'Password',
        'label_2fa_code':          '2FA Code',
        'btn_cancel':              'Cancel',
        'btn_disconnect':          'Disconnect',
        'disconnecting':           'Disconnecting…',
        'status_active':           'Active',
        'status_needs_reconnection': 'Needs Reconnection',
        'status_revoked':          'Revoked',
        'connected_on':            'Connected on {date}',
        'last_verified':           'Last verified {rel}',
        'btn_reconnect':           'Reconnect',
        'btn_reverify':            'Re-verify',
        'rel_never':               'never',
        'rel_just_now':            'just now',
        'rel_minutes':             '{n}m ago',
        'rel_hours':               '{n}h ago',
        'rel_days':                '{n}d ago',
        'err_fill_required':       'Please fill in all required fields.',
        'err_verification_failed': 'Verification failed.',
        'err_network':             'Network error — please try again.',
        'err_disconnect_failed':   'Disconnect failed.',
        'locale':                  'en-US',
    },
    'de': {
        'h1':                      'Broker-API-Schlüssel',
        'subhead':                 'Verbinden Sie Ihre Exchange-Konten für Live-Trading. Schlüssel werden verschlüsselt gespeichert und nach dem Speichern nie wieder angezeigt — diese Seite zeigt ausschließlich den Verbindungsstatus.',
        'connections_heading':     'Ihre Verbindungen',
        'btn_connect_new':         '+ Neuen Broker verbinden',
        'loading':                 'Wird geladen…',
        'no_connections':          'Noch keine Broker-Verbindungen. Klicken Sie auf „Neuen Broker verbinden", um Ihren ersten API-Schlüssel hinzuzufügen.',
        'failed_to_load':          'Verbindungen konnten nicht geladen werden.',
        'wizard_title_connect':    'Broker verbinden',
        'wizard_title_reconnect':  '{broker} · {pair} erneut verbinden',
        'step1_title':             'Schritt 1 — Broker &amp; Paar wählen',
        'step1_sub':               'Wählen Sie, für welche Exchange und welches Handelspaar dieser API-Schlüssel gilt.',
        'label_broker':            'Broker',
        'ph_select_broker':        'Broker wählen…',
        'label_pair':              'Handelspaar',
        'ph_select_broker_first':  'Zuerst Broker wählen…',
        'ph_select_pair':          'Paar wählen…',
        'signup_prompt':           'Haben Sie noch kein {broker}-Konto?',
        'signup_here':             'Hier registrieren',
        'btn_next':                'Weiter',
        'step2_title':             'Schritt 2 — Unsere Server-IP freischalten',
        'step2_sub':               'Fügen Sie diese IP-Adresse der IP-Allowlist Ihres API-Schlüssels bei Ihrem Broker hinzu — die meisten Exchanges lehnen API-Anfragen von nicht gelisteten IPs ab.',
        'btn_copy':                'Kopieren',
        'btn_copied':              'Kopiert!',
        'step2_note':              'Suchen Sie auf der API-Verwaltungsseite Ihres Brokers nach „IP Whitelist" / „IP Allowlist" und fügen Sie die obige Adresse hinzu — <em>bevor</em> Sie Ihren Schlüssel erstellen oder speichern. Manche Exchanges sperren die Allowlist, sobald ein Schlüssel erstellt wurde.',
        'btn_back':                'Zurück',
        'step3_title':             'Schritt 3 — Die richtigen Berechtigungen vergeben',
        'step3_sub':               'Vergeben Sie beim Erstellen des Schlüssels bei Ihrem Broker genau diese Berechtigungen:',
        'perm_read':               'Lesen',
        'perm_read_note':          'Erforderlich — Guthaben einsehen',
        'perm_trade':              'Spot-Handel',
        'perm_trade_note':         'Erforderlich — Orders platzieren/stornieren',
        'perm_withdrawal':         'Auszahlung',
        'perm_withdrawal_note':    'NICHT aktivieren',
        'step3_warning':           'Erkennen wir bei einem eingereichten Schlüssel eine aktivierte Auszahlungsberechtigung, speichern wir ihn nicht — Sie müssen dann bei Ihrem Broker diesen Schlüssel löschen und einen neuen ohne Auszahlungsberechtigung erstellen.',
        'step4_title':             'Schritt 4 — API-Zugangsdaten eingeben',
        'step4_sub':               'Eingegebene Werte werden sofort verschlüsselt und live bei Ihrem Broker verifiziert, bevor irgendetwas dauerhaft gespeichert wird. Wir zeigen sie nach diesem Schritt nie wieder an.',
        'label_api_key':           'API-Schlüssel',
        'label_secret_key':        'Secret Key',
        'label_passphrase':        'Passphrase',
        'btn_verify_connect':      'Verifizieren & Verbinden',
        'verifying':               'Wird verifiziert…',
        'success_connected':       'Verbunden',
        'success_reconnected':     'Erneut verbunden',
        'confirmed_permissions':   'Bestätigte Berechtigungen',
        'read_trade_spot_only':    'Nur Lesen + Spot-Handel',
        'live_balance_snapshot':   'Live-Guthabenübersicht',
        'no_balances_yet':         'Noch kein Guthaben — Konto ist leer oder noch nicht aufgeladen.',
        'btn_done':                'Fertig',
        'disconnect_title':        'Trennung bestätigen',
        'disconnect_body_pre':     'Das Trennen von',
        'disconnect_body_post':    'löscht den gespeicherten Schlüssel dauerhaft — dies kann nicht rückgängig gemacht werden. Geben Sie zur Bestätigung Ihr Passwort erneut ein.',
        'label_password':          'Passwort',
        'label_2fa_code':          '2FA-Code',
        'btn_cancel':              'Abbrechen',
        'btn_disconnect':          'Trennen',
        'disconnecting':           'Wird getrennt…',
        'status_active':           'Aktiv',
        'status_needs_reconnection': 'Erneute Verbindung nötig',
        'status_revoked':          'Widerrufen',
        'connected_on':            'Verbunden am {date}',
        'last_verified':           'Zuletzt verifiziert: {rel}',
        'btn_reconnect':           'Erneut verbinden',
        'btn_reverify':            'Erneut prüfen',
        'rel_never':               'nie',
        'rel_just_now':            'gerade eben',
        'rel_minutes':             'vor {n}m',
        'rel_hours':               'vor {n}h',
        'rel_days':                'vor {n}d',
        'err_fill_required':       'Bitte füllen Sie alle erforderlichen Felder aus.',
        'err_verification_failed': 'Verifizierung fehlgeschlagen.',
        'err_network':             'Verbindungsfehler — bitte versuchen Sie es erneut.',
        'err_disconnect_failed':   'Trennen fehlgeschlagen.',
        'locale':                  'de-DE',
    },
}

LIVE_PORTFOLIO = {
    'en': {
        'h1':                       'Live Portfolio',
        'subhead':                  'Your own connected bots, live balances, open positions, and closed-trade history — real broker data, visible only to you.',
        'loading':                  'Loading…',
        'failed_to_load':           'Failed to load your portfolio.',
        'no_connections':           'No broker connections yet.',
        'no_connections_cta':       'Connect a broker',
        'connections_heading':      'Connected Bots',
        'connected_on':             'Connected {date}',
        'status_active':            'Active',
        'status_needs_reconnection': 'Needs Reconnection',
        'status_insufficient_balance': 'Insufficient Balance',
        'status_paused_error':      'Paused (Error)',
        'status_revoked':           'Revoked',
        'balance_heading':          'Live Balance',
        'updated_live':             'Updated just now',
        'updated_cached':           'Last updated {rel} · showing cached balance',
        'btn_refresh':              'Refresh',
        'refreshing':               'Refreshing…',
        'badge_live':               'Live',
        'badge_cached':             'Cached',
        'no_balances':              'No balances yet — account is empty or funds not yet deposited.',
        'skip_needs_reconnection':  'This key needs to be reconnected before we can check its live balance.',
        'skip_revoked':             'This connection was revoked.',
        'link_reconnect':           'Reconnect on Broker Keys →',
        'err_live_fetch':           'Could not fetch live data right now — showing no data rather than a stale balance.',
        'position_heading':         'Open Position',
        'no_position':              'No open position',
        'side_long':                'LONG',
        'side_short':               'SHORT',
        'entry_price':              'Entry Price',
        'current_price':            'Current Price',
        'quantity':                 'Quantity',
        'unrealized_pnl':           'Unrealized P&amp;L',
        'opened':                   'Opened {rel}',
        'price_unavailable':        'Current price unavailable',
        'pending_order_heading':    'Pending Order',
        'no_pending_order':         'No pending order',
        'side_buy':                 'BUY',
        'side_sell':                'SELL',
        'order_price':              'Price',
        'placed':                   'Placed {rel}',
        'summary_heading':          'Performance Summary',
        'stat_total_pnl':           'Total P&amp;L',
        'stat_win_rate':            'Win Rate',
        'stat_trades':              'Closed Trades',
        'stat_since':               'Trading since {date}',
        'no_summary_yet':           'No closed trades yet — your summary will appear here once your first round trip settles.',
        'history_heading':          'Closed Trade History',
        'no_history':               'No closed trades yet.',
        'th_closed':                'Closed',
        'th_bot':                   'Bot',
        'th_gross':                 'Gross',
        'th_fee':                   'Fee',
        'th_net':                   'Net P&amp;L',
        'th_slippage':              'Slippage (diag.)',
        'th_slippage_hint':         'Execution-quality diagnostic for forced-close exit orders only — NOT included in Net P&amp;L (Net = Gross − Fee; Gross already reflects the actual fill price, slippage included). Shows how far the exit filled from the market mid at the moment the order was sent.',
        'th_duration':              'Duration',
        'rel_just_now':             'just now',
        'rel_seconds':              '{n}s ago',
        'rel_minutes':              '{n}m ago',
        'rel_hours':                '{n}h ago',
        'rel_days':                 '{n}d ago',
        'locale':                   'en-US',
        'report_heading':           'Download Report',
        'range_daily':              'Daily',
        'range_weekly':             'Weekly',
        'range_monthly':            'Monthly',
        'btn_download_pdf':         'Download PDF',
        'downloading_pdf':          'Generating…',
        'err_pdf_failed':           'Could not generate the report — please try again.',
    },
    'de': {
        'h1':                       'Live-Portfolio',
        'subhead':                  'Ihre verbundenen Bots, Live-Guthaben, offene Positionen und Ihr Handelsverlauf — echte Broker-Daten, nur für Sie sichtbar.',
        'loading':                  'Wird geladen…',
        'failed_to_load':           'Ihr Portfolio konnte nicht geladen werden.',
        'no_connections':           'Noch keine Broker-Verbindungen.',
        'no_connections_cta':       'Broker verbinden',
        'connections_heading':      'Verbundene Bots',
        'connected_on':             'Verbunden am {date}',
        'status_active':            'Aktiv',
        'status_needs_reconnection': 'Erneute Verbindung nötig',
        'status_insufficient_balance': 'Guthaben unzureichend',
        'status_paused_error':      'Pausiert (Fehler)',
        'status_revoked':           'Widerrufen',
        'balance_heading':          'Live-Guthaben',
        'updated_live':             'Gerade aktualisiert',
        'updated_cached':           'Zuletzt aktualisiert {rel} · zeigt zwischengespeichertes Guthaben',
        'btn_refresh':              'Aktualisieren',
        'refreshing':               'Wird aktualisiert…',
        'badge_live':               'Live',
        'badge_cached':             'Zwischengespeichert',
        'no_balances':              'Noch kein Guthaben — Konto ist leer oder noch nicht aufgeladen.',
        'skip_needs_reconnection':  'Dieser Schlüssel muss erneut verbunden werden, bevor wir das Live-Guthaben prüfen können.',
        'skip_revoked':             'Diese Verbindung wurde widerrufen.',
        'link_reconnect':           'Bei Broker-API-Schlüsseln erneut verbinden →',
        'err_live_fetch':           'Live-Daten konnten gerade nicht abgerufen werden — es wird kein veraltetes Guthaben angezeigt.',
        'position_heading':         'Offene Position',
        'no_position':              'Keine offene Position',
        'side_long':                'LONG',
        'side_short':               'SHORT',
        'entry_price':              'Einstiegspreis',
        'current_price':            'Aktueller Preis',
        'quantity':                 'Menge',
        'unrealized_pnl':           'Unrealisierter G&amp;V',
        'opened':                   'Eröffnet {rel}',
        'price_unavailable':        'Aktueller Preis nicht verfügbar',
        'pending_order_heading':    'Ausstehende Order',
        'no_pending_order':         'Keine ausstehende Order',
        'side_buy':                 'BUY',
        'side_sell':                'SELL',
        'order_price':              'Preis',
        'placed':                   'Platziert {rel}',
        'summary_heading':          'Leistungsübersicht',
        'stat_total_pnl':           'Gesamt-G&amp;V',
        'stat_win_rate':            'Gewinnrate',
        'stat_trades':              'Abgeschlossene Trades',
        'stat_since':               'Handelt seit {date}',
        'no_summary_yet':           'Noch keine abgeschlossenen Trades — Ihre Übersicht erscheint hier, sobald Ihr erster Round-Trip abgerechnet ist.',
        'history_heading':          'Handelsverlauf',
        'no_history':               'Noch keine abgeschlossenen Trades.',
        'th_closed':                'Geschlossen',
        'th_bot':                   'Bot',
        'th_gross':                 'Brutto',
        'th_fee':                   'Gebühr',
        'th_net':                   'Netto-G&amp;V',
        'th_slippage':              'Slippage (Diag.)',
        'th_slippage_hint':         'Ausführungsqualitäts-Diagnose nur für Forced-Close-Exit-Orders — NICHT im Netto-G&amp;V enthalten (Netto = Brutto − Gebühr; Brutto spiegelt bereits den tatsächlichen Ausführungspreis inkl. Slippage wider). Zeigt, wie weit der Exit vom Markt-Mid im Moment der Orderaufgabe entfernt gefüllt wurde.',
        'th_duration':              'Dauer',
        'rel_just_now':             'gerade eben',
        'rel_seconds':              'vor {n}s',
        'rel_minutes':              'vor {n}m',
        'rel_hours':                'vor {n}h',
        'rel_days':                 'vor {n}d',
        'locale':                   'de-DE',
        'report_heading':           'Bericht herunterladen',
        'range_daily':              'Täglich',
        'range_weekly':             'Wöchentlich',
        'range_monthly':            'Monatlich',
        'btn_download_pdf':         'PDF herunterladen',
        'downloading_pdf':          'Wird erstellt…',
        'err_pdf_failed':           'Der Bericht konnte nicht erstellt werden — bitte versuchen Sie es erneut.',
    },
}

# PDF export of /live-portfolio (Phase 4 — app.report_pdf). Backend-rendered
# document content, not a template: same {key} placeholder convention as
# every other page dict (fmt()-style substitution, applied in report_pdf.py
# rather than Jinja since there's no template for a PDF). Language for the
# PDF is the user's stored preferred_language, NOT the page's lang toggle —
# same precedent as transactional email (see routes.py's
# send_verification_email(..., lang=ulang) call, which reads
# u.get('preferred_language')), not the session/URL language the request
# happened to arrive on.
LIVE_PORTFOLIO_REPORT = {
    'en': {
        'doc_title':          'FlinkTrade Portfolio Report',
        'brand_flink':        'Flink',
        'brand_trade':        'Trade',
        'label_account':      'Account',
        'label_period':       'Period',
        'label_broker_pairs': 'Connected Broker(s) &amp; Pair(s)',
        'label_generated':    'Report generated',
        'no_connections':     'No broker connections',
        'period_daily':       'Daily (last 24 hours)',
        'period_weekly':      'Weekly (last 7 days)',
        'period_monthly':     'Monthly (last 30 days)',
        'summary_heading':    'Summary',
        'stat_total_trades':  'Total Trades',
        'stat_win_rate':      'Win Rate',
        'stat_net_pnl':       'Net P&amp;L',
        'no_trades_notice':   'No trades were recorded in this period. This report is complete and accurate — there is simply no trading activity to show for the selected date range.',
        'chart_heading':      'Equity Curve',
        'chart_subtitle':     'Cumulative net P&amp;L ($) over the selected period, in trade-close order.',
        'chart_ylabel':       'Cumulative P&amp;L ($)',
        'chart_no_data':      'No closed trades in this period — no equity curve to show.',
        'table_heading':      'Trade History',
        'table_no_data':      'No closed trades in this period.',
        'th_timestamp':       'Timestamp (UTC)',
        'th_bot':             'Bot',
        'th_side':            'Side',
        'th_gross':           'Gross %',
        'th_fee':             'Fee %',
        'th_net':             'Net %',
        'th_slippage':        'Slippage (diag.)',
        'slippage_note':      'Net P&amp;L = Gross − Fee. Slippage is a separate execution-quality diagnostic for forced-close exit orders only and is not included in Net.',
        'side_round_trip':    'Round Trip',
        'side_forced_bid':    'Forced Close (LONG)',
        'side_forced_ask':    'Forced Close (SHORT)',
        'fee_heading':        'Fee Context (Informational)',
        'fee_disclaimer':     'This section is an estimate for your own records, not an invoice. Actual profit-share billing is calculated separately and may cover a different period or account for prior losses (high-watermark).',
        'fee_rate_label':     'Current profit-share rate',
        'fee_period_net':     'Net profit this period',
        'fee_estimated':      'Estimated share on this period\'s profit',
        'fee_no_profit':      'No profit this period — nothing would be owed.',
        'footer_disclaimer':  'Trading involves risk. Past performance does not guarantee future results. See our full',
        'footer_risk_link':   'Risk Disclosure',
        'footer_page':        'Page {page} of {total}',
        'filename_daily':     'FlinkTrade-Report-Daily-{date}.pdf',
        'filename_weekly':    'FlinkTrade-Report-Weekly-{date}.pdf',
        'filename_monthly':   'FlinkTrade-Report-Monthly-{date}.pdf',
    },
    'de': {
        'doc_title':          'FlinkTrade Portfoliobericht',
        'brand_flink':        'Flink',
        'brand_trade':        'Trade',
        'label_account':      'Konto',
        'label_period':       'Zeitraum',
        'label_broker_pairs': 'Verbundene(r) Broker &amp; Paar(e)',
        'label_generated':    'Bericht erstellt am',
        'no_connections':     'Keine Broker-Verbindungen',
        'period_daily':       'Täglich (letzte 24 Stunden)',
        'period_weekly':      'Wöchentlich (letzte 7 Tage)',
        'period_monthly':     'Monatlich (letzte 30 Tage)',
        'summary_heading':    'Zusammenfassung',
        'stat_total_trades':  'Trades gesamt',
        'stat_win_rate':      'Gewinnrate',
        'stat_net_pnl':       'Netto-G&amp;V',
        'no_trades_notice':   'In diesem Zeitraum wurden keine Trades erfasst. Dieser Bericht ist vollständig und korrekt — es liegt lediglich keine Handelsaktivität für den gewählten Zeitraum vor.',
        'chart_heading':      'Kapitalkurve',
        'chart_subtitle':     'Kumulierter Netto-G&amp;V ($) über den gewählten Zeitraum, in der Reihenfolge der Trade-Schließungen.',
        'chart_ylabel':       'Kumulierter G&amp;V ($)',
        'chart_no_data':      'Keine geschlossenen Trades in diesem Zeitraum — keine Kapitalkurve darstellbar.',
        'table_heading':      'Handelsverlauf',
        'table_no_data':      'Keine geschlossenen Trades in diesem Zeitraum.',
        'th_timestamp':       'Zeitstempel (UTC)',
        'th_bot':             'Bot',
        'th_side':            'Seite',
        'th_gross':           'Brutto %',
        'th_fee':             'Gebühr %',
        'th_net':             'Netto %',
        'th_slippage':        'Slippage (Diag.)',
        'slippage_note':      'Netto-G&amp;V = Brutto − Gebühr. Slippage ist eine separate Ausführungsqualitäts-Diagnose nur für Forced-Close-Exit-Orders und ist nicht im Netto enthalten.',
        'side_round_trip':    'Round Trip',
        'side_forced_bid':    'Zwangsschließung (LONG)',
        'side_forced_ask':    'Zwangsschließung (SHORT)',
        'fee_heading':        'Gebührenkontext (informativ)',
        'fee_disclaimer':     'Dieser Abschnitt ist eine Schätzung für Ihre eigenen Unterlagen, keine Rechnung. Die tatsächliche Gewinnbeteiligungsabrechnung wird separat berechnet und kann einen anderen Zeitraum umfassen oder frühere Verluste berücksichtigen (Höchststand-Prinzip).',
        'fee_rate_label':     'Aktuelle Gewinnbeteiligungsrate',
        'fee_period_net':     'Nettogewinn in diesem Zeitraum',
        'fee_estimated':      'Geschätzter Anteil am Gewinn dieses Zeitraums',
        'fee_no_profit':      'Kein Gewinn in diesem Zeitraum — es würde nichts anfallen.',
        'footer_disclaimer':  'Der Handel birgt Risiken. Vergangene Wertentwicklungen sind kein Indikator für zukünftige Ergebnisse. Siehe unseren vollständigen',
        'footer_risk_link':   'Risikohinweis',
        'footer_page':        'Seite {page} von {total}',
        'filename_daily':     'FlinkTrade-Bericht-Taeglich-{date}.pdf',
        'filename_weekly':    'FlinkTrade-Bericht-Woechentlich-{date}.pdf',
        'filename_monthly':   'FlinkTrade-Bericht-Monatlich-{date}.pdf',
    },
}

LOGIN = {
    'en': {
        'title':          'Login — FlinkTrade',
        'h1':             'Welcome back',
        'subhead':        'Sign in to your trading account',
        'label_email':    'Email',
        'label_password': 'Password',
        'unverified':     'Email not verified.',
        'btn_resend':     'Resend link',
        'resent_ok':      'Sent!',
        'btn_sign_in':    'Sign In',
        'btn_signing_in': 'Signing in...',
        'no_account':     "Don't have an account?",
        'sign_up':        'Sign up',
        # NOTE: this line predates broker-keys (live trading via a connected
        # MEXC/WEEX account now exists) — translated faithfully as-is, not
        # rewritten; flagged to the user as a possible copy inconsistency,
        # not something an i18n pass should silently "fix".
        'paper_note':     'Paper trading only — no real money involved',
        'err_fill_fields':  'Please fill in all fields',
        'err_login_failed': 'Login failed',
        'err_connection':   'Connection error — is the server running?',
    },
    'de': {
        'title':          'Anmelden — FlinkTrade',
        'h1':             'Willkommen zurück',
        'subhead':        'Melden Sie sich bei Ihrem Trading-Konto an',
        'label_email':    'E-Mail',
        'label_password': 'Passwort',
        'unverified':     'E-Mail nicht bestätigt.',
        'btn_resend':     'Link erneut senden',
        'resent_ok':      'Gesendet!',
        'btn_sign_in':    'Anmelden',
        'btn_signing_in': 'Anmeldung läuft...',
        'no_account':     'Noch kein Konto?',
        'sign_up':        'Registrieren',
        'paper_note':     'Nur Paper-Trading — kein echtes Geld im Einsatz',
        'err_fill_fields':  'Bitte füllen Sie alle Felder aus',
        'err_login_failed': 'Anmeldung fehlgeschlagen',
        'err_connection':   'Verbindungsfehler — läuft der Server?',
    },
}

CONTACT = {
    'en': {
        'title':         'Contact — FlinkTrade',
        'sign_in':       'Sign In',
        'h1':            'Get in Touch',
        'subhead':       "Have a question or need support? We'll get back to you as soon as possible.",
        'success_title': 'Message sent!',
        'success_body':  "Thanks for reaching out. We'll reply to your email shortly.",
        'back_home':     'Back to Home',
        'label_name':    'Name',
        'ph_name':       'Your name',
        'label_email':   'Email',
        'label_subject': 'Subject',
        'ph_subject':    "What's this about?",
        'label_message': 'Message',
        'ph_message':    'Write your message here...',
        'btn_send':      'Send Message',
        'btn_sending':   'Sending…',
        'or_email':      'Or email us directly at',
        'err_name':      'Please enter your name.',
        'err_email':     'Please enter your email.',
        'err_message':   'Please enter a message.',
        'err_generic':   'Something went wrong. Please try again.',
        'err_connection':'Connection error. Please try again.',
    },
    'de': {
        'title':         'Kontakt — FlinkTrade',
        'sign_in':       'Anmelden',
        'h1':            'Kontaktieren Sie uns',
        'subhead':       'Haben Sie eine Frage oder brauchen Sie Unterstützung? Wir melden uns so schnell wie möglich bei Ihnen.',
        'success_title': 'Nachricht gesendet!',
        'success_body':  'Danke für Ihre Nachricht. Wir antworten in Kürze per E-Mail.',
        'back_home':     'Zurück zur Startseite',
        'label_name':    'Name',
        'ph_name':       'Ihr Name',
        'label_email':   'E-Mail',
        'label_subject': 'Betreff',
        'ph_subject':    'Worum geht es?',
        'label_message': 'Nachricht',
        'ph_message':    'Schreiben Sie hier Ihre Nachricht ...',
        'btn_send':      'Nachricht senden',
        'btn_sending':   'Wird gesendet …',
        'or_email':      'Oder schreiben Sie uns direkt an',
        'err_name':      'Bitte geben Sie Ihren Namen ein.',
        'err_email':     'Bitte geben Sie Ihre E-Mail-Adresse ein.',
        'err_message':   'Bitte geben Sie eine Nachricht ein.',
        'err_generic':   'Etwas ist schiefgelaufen. Bitte versuchen Sie es erneut.',
        'err_connection':'Verbindungsfehler. Bitte versuchen Sie es erneut.',
    },
}

VERIFY_EMAIL = {
    'en': {
        'title':              'Email Verification — FlinkTrade',
        'success_title':      'Email verified!',
        'success_body_named': 'Welcome, {name}! Your account is now active. You can sign in.',
        'success_body_anon':  'Your account is now active. You can sign in.',
        'btn_sign_in':        'Sign In',
        'expired_title':      'Link expired',
        'expired_body':       'Verification links are valid for 24 hours. Request a new one below.',
        'btn_resend':         'Resend Verification Email',
        'sending':            'Sending...',
        'resent_msg':         'Sent! Check your inbox (and spam folder).',
        'sent':               'Sent',
        'invalid_title':      'Invalid link',
        'invalid_body':       'This verification link is not valid or has already been used.',
        'btn_back_login':     'Back to Login',
    },
    'de': {
        'title':              'E-Mail-Bestätigung — FlinkTrade',
        'success_title':      'E-Mail bestätigt!',
        'success_body_named': 'Willkommen, {name}! Ihr Konto ist jetzt aktiv. Sie können sich anmelden.',
        'success_body_anon':  'Ihr Konto ist jetzt aktiv. Sie können sich anmelden.',
        'btn_sign_in':        'Anmelden',
        'expired_title':      'Link abgelaufen',
        'expired_body':       'Bestätigungslinks sind 24 Stunden gültig. Fordern Sie unten einen neuen an.',
        'btn_resend':         'Bestätigungs-E-Mail erneut senden',
        'sending':            'Wird gesendet...',
        'resent_msg':         'Gesendet! Prüfen Sie Ihren Posteingang (und den Spam-Ordner).',
        'sent':               'Gesendet',
        'invalid_title':      'Ungültiger Link',
        'invalid_body':       'Dieser Bestätigungslink ist ungültig oder wurde bereits verwendet.',
        'btn_back_login':     'Zurück zum Login',
    },
}

# Transactional emails sent from app/email.py. Copy reused verbatim from the
# homepage/pricing/how-it-works rewrite (LANDING, PRICING, HOW_IT_WORKS above)
# rather than invented separately, so the emails stay in sync with what the
# site actually says about the bot/broker model and the 50%-of-net-profit fee.
EMAIL = {
    'en': {
        'verify_subject':    'Verify your FlinkTrade account',
        'verify_h2':         'Verify your email',
        'verify_hi':         'Hi {username},',
        'verify_intro':      'Welcome to FlinkTrade. Please verify your email address to activate your account.',
        'verify_cta':        'Verify Email Address',
        'verify_expiry':     'This link expires in <strong style="color:#374151;">24 hours</strong>. If you did not create an account, you can safely ignore this email.',
        'welcome_subject':   'Welcome to FlinkTrade — connect your first bot',
        'welcome_h2':        "You're verified!",
        'welcome_hi':        'Hi {username},',
        'welcome_intro':     'Your account is active. FlinkTrade runs 10 market-making bots live on MEXC and WEEX — connect your own exchange account with a trade-only API key and start tracking your own results.',
        'welcome_li1':       "Every bot's real history — win rate, fees, drawdown, worst trade — is public on our performance page.",
        'welcome_li2':       'Connect your own MEXC or WEEX account via API key — trade-only permissions, no withdrawal access, ever.',
        'welcome_li3':       'Track your real results on your personal dashboard, with reports whenever you want them.',
        'welcome_pricing':   "We charge 50% of net profit, calculated monthly, after fees and costs. If a bot doesn't make you money in a given month, you owe nothing that month.",
        'welcome_cta':       'Connect a Bot',
    },
    'de': {
        'verify_subject':    'Bestätigen Sie Ihr FlinkTrade-Konto',
        'verify_h2':         'E-Mail-Adresse bestätigen',
        'verify_hi':         'Hallo {username},',
        'verify_intro':      'Willkommen bei FlinkTrade. Bitte bestätigen Sie Ihre E-Mail-Adresse, um Ihr Konto zu aktivieren.',
        'verify_cta':        'E-Mail-Adresse bestätigen',
        'verify_expiry':     'Dieser Link ist <strong style="color:#374151;">24 Stunden</strong> gültig. Falls Sie kein Konto erstellt haben, können Sie diese E-Mail ignorieren.',
        'welcome_subject':   'Willkommen bei FlinkTrade — verbinden Sie Ihren ersten Bot',
        'welcome_h2':        'Bestätigt!',
        'welcome_hi':        'Hallo {username},',
        'welcome_intro':     'Ihr Konto ist aktiv. FlinkTrade betreibt 10 Market-Making-Bots live auf MEXC und WEEX — verbinden Sie Ihr eigenes Exchange-Konto mit einem reinen Handels-API-Schlüssel und verfolgen Sie Ihre eigenen Ergebnisse.',
        'welcome_li1':       'Die echte Historie jedes Bots — Gewinnrate, Gebühren, Drawdown, schlechtester Trade — ist öffentlich auf unserer Performance-Seite einsehbar.',
        'welcome_li2':       'Verbinden Sie Ihr eigenes MEXC- oder WEEX-Konto per API-Schlüssel — ausschließlich Handelsrechte, niemals Auszahlungszugriff.',
        'welcome_li3':       'Verfolgen Sie Ihre echten Ergebnisse im persönlichen Dashboard, mit Reports, wann immer Sie sie wollen.',
        'welcome_pricing':   'Wir berechnen 50 % des Nettogewinns, monatlich ermittelt, nach Gebühren und Kosten. Erwirtschaftet ein Bot in einem Monat kein Geld für Sie, zahlen Sie in diesem Monat nichts.',
        'welcome_cta':       'Bot verbinden',
    },
}

TWOFA_VERIFY = {
    'en': {
        'title':          'Two-Factor Authentication — FlinkTrade',
        'h1':             'Two-Factor Authentication',
        'subhead':        'Enter the 6-digit code from your authenticator app',
        'btn_verify':     'Verify &amp; Sign In',
        'back_to_login':  '← Back to login',
        'err_incomplete': 'Please enter all 6 digits.',
        'err_invalid':    'Invalid code',
    },
    'de': {
        'title':          'Zwei-Faktor-Authentifizierung — FlinkTrade',
        'h1':             'Zwei-Faktor-Authentifizierung',
        'subhead':        'Geben Sie den 6-stelligen Code aus Ihrer Authenticator-App ein',
        'btn_verify':     'Verifizieren &amp; Anmelden',
        'back_to_login':  '← Zurück zum Login',
        'err_incomplete': 'Bitte geben Sie alle 6 Ziffern ein.',
        'err_invalid':    'Ungültiger Code',
    },
}

HOW_IT_WORKS = {
    'en': {
        'title':          'How It Works — FlinkTrade',
        'h1':             'How FlinkTrade Works',
        'subhead':        'From what each bot does to how you connect your account — everything explained.',
        's1_title':       '1. What each bot actually does',
        's1_body':        'Each of our 10 bots is a market maker — it independently quotes a resting bid and a resting ask on one pair (8 on MEXC, 2 on WEEX), aiming to capture the small difference between them as both sides fill. Every fill is recorded, including exchange fees and any slippage on a forced close, and the real, settled result for every bot is public on <a href="/performance" class="text-green-400 underline hover:text-green-300">/performance</a> — nothing is held back after the fact.',
        's2_title':       '2. Getting started',
        's2_step1_title': 'Sign up and review our live performance page',
        's2_step1_body':  "Every bot's real history — win rate, fees, drawdown, worst trade — is public before you create an account.",
        's2_step2_title': 'Choose a bot (or several) that fits your goals',
        's2_step2_body':  'Each pair has its own independent track record — pick the ones matching your own risk tolerance.',
        's2_step3_title': 'Connect your exchange account via a trade-only API key',
        's2_step3_body':  'We walk you through the exact permissions needed on MEXC or WEEX — withdrawal access is never required, and we warn you if your key has it enabled.',
        's2_step4_title': 'Track your real results on your personal dashboard',
        's2_step4_body':  'See your own account\'s live results, with reports whenever you want them.',
        's3_title':       '3. Your funds stay yours',
        's3_body':        'You connect your own MEXC or WEEX account with a trade-only API key. We can place and manage orders on your behalf — we cannot withdraw funds, and never ask for withdrawal permission. You can disconnect at any time from your dashboard, which immediately removes your stored credentials from our systems.',
        's4_title':       '4. How we get paid',
        's4_body':        'We charge 50% of net profit, calculated monthly, after fees and costs. If a bot doesn\'t make you money in a given month, you owe nothing that month. See full details on <a href="/pricing" class="text-green-400 underline hover:text-green-300">Pricing</a>.',
        's5_title':       '5. How each bot is validated before you see it',
        's5_body':        'Every bot goes through paper validation, stress testing, negative controls, and staged live testing before it\'s offered at full size — and we show every bot that\'s gone through this process, including the ones with weaker results. Read the full <a href="/methodology" class="text-green-400 underline hover:text-green-300">Methodology</a>.',
        'cta_title':      'Ready to get started?',
        'cta_body':       "Review live performance, then create a free account when you're ready.",
        'cta_btn':        'Create Free Account',
        'cta_risk_link':  'Read risk disclaimer',
        'cta_risk_post':  'before connecting a bot to live funds.',
    },
    'de': {
        'title':          "So funktioniert's — FlinkTrade",
        'h1':             'So funktioniert FlinkTrade',
        'subhead':        'Von dem, was jeder Bot tut, bis zur Kontoverbindung — alles erklärt.',
        's1_title':       '1. Was jeder Bot tatsächlich tut',
        's1_body':        'Jeder unserer 10 Bots ist ein Market Maker — er stellt unabhängig ein Geld- und ein Briefgebot für ein Paar (8 auf MEXC, 2 auf WEEX) und versucht, die kleine Differenz zwischen beiden zu erfassen, sobald beide Seiten gefüllt werden. Jede Ausführung wird erfasst, einschließlich Exchange-Gebühren und etwaigem Slippage bei einer erzwungenen Schließung, und das echte, abgerechnete Ergebnis jedes Bots ist öffentlich auf <a href="/performance" class="text-green-400 underline hover:text-green-300">/performance</a> einsehbar — nachträglich wird nichts zurückgehalten.',
        's2_title':       '2. Erste Schritte',
        's2_step1_title': 'Registrieren und unsere Live-Performance-Seite prüfen',
        's2_step1_body':  'Die echte Historie jedes Bots — Gewinnrate, Gebühren, Drawdown, schlechtester Trade — ist öffentlich einsehbar, bevor Sie ein Konto erstellen.',
        's2_step2_title': 'Einen Bot (oder mehrere) wählen, der zu Ihren Zielen passt',
        's2_step2_body':  'Jedes Paar hat seinen eigenen, unabhängigen Track Record — wählen Sie die, die zu Ihrer Risikobereitschaft passen.',
        's2_step3_title': 'Ihr Exchange-Konto über einen reinen Handels-API-Schlüssel verbinden',
        's2_step3_body':  'Wir erklären Ihnen genau, welche Berechtigungen auf MEXC oder WEEX nötig sind — Auszahlungszugriff wird nie benötigt, und wir warnen Sie, falls Ihr Schlüssel diesen aktiviert hat.',
        's2_step4_title': 'Ihre echten Ergebnisse im persönlichen Dashboard verfolgen',
        's2_step4_body':  'Sehen Sie die Live-Ergebnisse Ihres eigenen Kontos, mit Reports, wann immer Sie sie wollen.',
        's3_title':       '3. Ihr Guthaben bleibt Ihres',
        's3_body':        'Sie verbinden Ihr eigenes MEXC- oder WEEX-Konto mit einem reinen Handels-API-Schlüssel. Wir können in Ihrem Namen Orders platzieren und verwalten — wir können kein Guthaben abheben und fragen niemals nach Auszahlungsberechtigung. Sie können die Verbindung jederzeit über Ihr Dashboard trennen, wodurch Ihre gespeicherten Zugangsdaten sofort aus unseren Systemen entfernt werden.',
        's4_title':       '4. Wie wir bezahlt werden',
        's4_body':        'Wir berechnen 50 % des Nettogewinns, monatlich ermittelt, nach Gebühren und Kosten. Erwirtschaftet ein Bot in einem Monat kein Geld für Sie, zahlen Sie in diesem Monat nichts. Alle Details finden Sie unter <a href="/pricing" class="text-green-400 underline hover:text-green-300">Preise</a>.',
        's5_title':       '5. Wie jeder Bot validiert wird, bevor Sie ihn sehen',
        's5_body':        'Jeder Bot durchläuft Paper-Trading-Validierung, Stresstests, Negativkontrollen und gestuftes Live-Testing, bevor er in voller Größe angeboten wird — und wir zeigen jeden Bot, der diesen Prozess durchlaufen hat, auch die mit schwächeren Ergebnissen. Lesen Sie die vollständige <a href="/methodology" class="text-green-400 underline hover:text-green-300">Methodik</a>.',
        'cta_title':      'Bereit loszulegen?',
        'cta_body':       'Sehen Sie sich die Live-Performance an und erstellen Sie dann ein kostenloses Konto, wenn Sie bereit sind.',
        'cta_btn':        'Kostenloses Konto erstellen',
        'cta_risk_link':  'Risikohinweise lesen',
        'cta_risk_post':  'bevor Sie einen Bot mit echtem Guthaben verbinden.',
    },
}

PERFORMANCE_CHANGELOG = {
    'en': {
        'title':     'Changelog — Live Performance — flinktrade.com',
        'back_link': 'Performance',
        'h1':        'Methodology Changelog',
        'subhead':   'Real calculation/methodology changes to <a href="/performance" class="text-gray-300 underline hover:text-white">/performance</a>, in plain language, newest first. UI-only changes aren\'t listed here — only things that changed what a number on that page means or how it\'s computed.',
        'empty':     'No changes logged yet.',
        'commit':    'commit',
    },
    'de': {
        'title':     'Changelog — Live-Performance — flinktrade.com',
        'back_link': 'Performance',
        'h1':        'Methodik-Changelog',
        'subhead':   'Echte Berechnungs-/Methodikänderungen an <a href="/performance" class="text-gray-300 underline hover:text-white">/performance</a>, in einfacher Sprache, neueste zuerst. Rein optische Änderungen werden hier nicht aufgeführt — nur Dinge, die verändert haben, was eine Zahl auf dieser Seite bedeutet oder wie sie berechnet wird.',
        'empty':     'Noch keine Änderungen protokolliert.',
        'commit':    'Commit',
    },
}

# Main /performance leaderboard. Per explicit instruction: translate static
# UI labels/headers/prose only — never touch data-fetching (fetch('/api/
# performance') is untouched) and numbers must render identically in both
# languages. Most of this page is JS-rendered (load() in the <script>
# block), so — same as broker_keys.html — this dict travels to the client
# via `const T = {{ t | tojson }};` and a fmt() helper for {token}
# substitution; only the entry point (fetch + number formatting) is
# unchanged Python/JS logic, never duplicated per language.
#
# The "How We Validate" section's two results write-ups (negative
# controls, toxic-flow stress test) are translated as ordinary prose —
# they're already-published, dated, sourced findings (like methodology.html's
# validation-stage descriptions), not the open-ended backend-authored
# strings performance_detail.html excludes (risk_note et al). Numbers,
# dates, and source file paths inside them are preserved exactly.
#
# "Important Disclaimer"'s body paragraph is treated like the FAQ/footer
# legal placeholders (see LEGAL_PLACEHOLDER_PERFORMANCE_DISCLAIMER below)
# — the template's own TODO(legal) comment already flags that paragraph as
# provisional pending real CFTC-language legal review, so translating it
# now would just create a second piece of legal text to reconcile later.
PERFORMANCE = {
    'en': {
        'nav_get_started_free': 'Get Started Free →',
        'live_banner':      'Live — Real-Time Paper Trading Data',
        'h1':                'Market-Making Cohort Performance',
        'status_paper':      'Paper validation',
        'subhead':           'Real results from 10 live paper-trading market-making bots — 8 pairs on MEXC, 2 on WEEX — each independently quoting a resting bid/ask spread and recording every fill against real market prices. Updated in real time. No survivorship bias — every trade is recorded.',
        'last_updated_label':'Last updated:',
        'see_changelog':     'see changelog',
        'stages_paragraph':  'Every pair on this page is currently in <strong class="text-blue-300">Paper validation</strong> — quoting real market prices with simulated fills. Before any pair is ever offered on real capital, it moves through <strong class="text-yellow-300">Under stress-testing</strong> (toxic-flow shocks, negative controls, and execution-cost modeling) and then <strong class="text-green-300">Staged live</strong> (small real capital, tight limits) — see <a href="#how-we-validate" class="text-gray-300 underline hover:text-white">How We Validate</a> below for what\'s actually been run so far. Nothing here has reached those later stages yet; this banner exists so a future transition isn\'t a sudden, unexplained change.',
        'loading':           'Loading performance data…',
        'stat_total_rt':     'Total Round Trips',
        'stat_win_rate':     'Win Rate',
        'stat_realized_pnl': 'Realized P&amp;L',
        'stat_max_dd':       'Max Drawdown',
        'stat_max_dd_suffix':'(pooled, pp)',
        'stat_avg_trade':    'Avg Trade',
        'stat_best_trade':   'Best Trade',
        'stat_worst_trade':  'Worst Trade',
        'stat_pairs_live':   'Pairs Live',
        'stats_footnote_pre':  'Every fill in this cohort is sized at a fixed $50 notional (both exchanges, see Per-Pair Results below) — "Realized P&amp;L" is the total $ profit across all ',
        'stats_footnote_post': ' trades, the same total plotted in the Pooled Cumulative P&amp;L chart below. Divided by the total $ actually put at risk (trades &times; $50), that dollar total is equivalent to the plain average of every individual trade\'s own % return — not a sum of the 10 pairs\' cumulative percentages, which would overstate the result by treating $50 as reused capital instead of what it is, a fresh stake each trade. Avg/Best/Worst Trade below are that same per-trade % return, the right unit for a single fill.',
        'eq_h2':             'Pooled Cumulative P&amp;L ($, all 10 pairs)',
        'eq_since':          'Since:',
        'eq_total':          'Total:',
        'eq_footnote':       'Dollar terms, not %, at $50/trade — the curve grows by each trade\'s own $ profit/loss as it closes, so it\'s directly comparable across pairs with different trade counts. "Realized P&amp;L" above is this same total.',
        'wr_h2':             'Pooled Cumulative Win Rate (%, all 10 pairs)',
        'wr_current_label':  'Current:',
        'wr_footnote':       'Running win rate across the combined trade sequence of all 10 pairs, ordered by close time — same "cumulative since start" logic as the P&amp;L chart above. "Win Rate" above is this same figure.',
        'chart_no_data':     'Not enough data for chart yet.',
        'risk_h2':           'Risk Metrics',
        'risk_footnote':     'Sharpe and Sortino below are computed per-trade (mean ÷ stdev of individual trade % returns, pooled across all 10 pairs) and are <strong class="text-gray-400">not annualized</strong> — trades fire on fills, not on a fixed schedule, so scaling to an "annual" number here would imply false precision. Read them next to the sample size shown, not as a standalone number.',
        'rm_sharpe':         'Sharpe (per-trade)',
        'rm_sortino':        'Sortino (per-trade)',
        'rm_max_dd':         'Max Drawdown',
        'rm_max_consec':     'Max Consecutive Losses',
        'rm_sample_small':   'n/a — sample too small',
        'rm_n_trades':       'n={n} trades',
        'rm_dd_ctx':         '$ drawdown as % of total $ deployed',
        'rm_consec_ctx':     'out of {n} trades',
        'risk_ctx':          '{days} days · {n} round-trips — cumulative, not annualized',
        'pp_h2':             'Per-Pair Results',
        'pp_footnote':       'MEXC pairs run 0% maker / 0.05% taker fees; WEEX pairs run 0.1% maker / 0.1% taker — both already baked into each trade\'s net % below, not shown as a separate line. Click a column header to sort.',
        'th_pair':           'Pair',
        'th_exchange':       'Exchange',
        'th_status':         'Status',
        'th_days_live':      'Days Live',
        'th_trades':         'Trades',
        'th_win_pct':        'Win %',
        'th_net_pct':        'Net %',
        'th_best':           'Best',
        'th_worst':          'Worst',
        'th_open':           'Open',
        'open_tag':          'open',
        'h24_h2':            'Last 24 Hours',
        'h24_footnote':      'Pooled across all 10 pairs — trades closed and positions open in the trailing 24h window. Same dollar-weighted $50/trade methodology as the rest of this page.',
        'h24_closed':        'Closed (24h)',
        'h24_open_now':      'Open Now',
        'h24_gross':         'Gross $ (24h)',
        'h24_net':           'Net $ (24h)',
        'h24_fee_slip':      'Fee: -${fee} · Slippage: -${slip}',
        'h24_pending_suffix':' · {n} of {m} pending settlement',
        'h24_pending_only':  '{n} closed, pending settlement.',
        'h24_none_closed':   'No trades closed in the last 24h.',
        'open_positions_h3': 'Open Positions',
        'th_position':       'Position',
        'th_entry':          'Entry',
        'th_last_bar':       'Last-Bar Price',
        'th_unrealized':     'Unrealized P&amp;L',
        'th_time_open':      'Time Open',
        'no_open_positions': 'No open positions',
        'closed_24h_h3':     'Closed Trades (24h)',
        'th_gross_pct':      'Gross %',
        'th_fee_pct':        'Fee %',
        'th_slippage':       'Slippage',
        'th_net_pnl_pct':    'Net P&amp;L %',
        'th_reason':         'Reason',
        'th_closed':         'Closed',
        'none_closed_24h_full': 'No trades closed in the last 24 hours',
        'pending':           'pending',
        'fill_h2':           'Fill Type Breakdown (pooled)',
        'fill_footnote':     'Complete round trips are both legs resting as maker limit orders (they fill exactly at the posted price, or not at all — zero slippage by construction). Forced closes are the max-hold-window exit, a real taker market order — see the slippage note in How We Validate below.',
        'reason_complete':   'Complete round trip (maker/maker)',
        'reason_forced':     'Forced close (max hold reached)',
        'trades_count_pct':  '{n} trades · {pct}%',
        'hwv_h2':            'How We Validate',
        'hwv_intro':         'Before a pair gets a slot on this page — and long before it would ever touch real capital — it goes through the same methodology every time. Everything below is a specific, already-run diagnostic against this cohort\'s own source systems (<code class="text-gray-400">crypto_mm_mexc</code> / <code class="text-gray-400">crypto_mm_weex</code>), not a description of a process we intend to run someday. See <a href="/methodology" class="text-gray-300 underline hover:text-white">Methodology</a> for the plain-language overview of these same stages.',
        'hwv_gates_title':   'Pre-registered gates',
        'hwv_gates_body':    'Pass/fail thresholds — minimum fill count, win-rate floor, forced-close severity ceiling — are written down in each source repo\'s <code class="text-gray-400">GATE.md</code> before a pair is added to live paper trading, not chosen afterward to fit whatever result came back. If a pair misses a gate, that\'s a recorded kill in that repo\'s <code class="text-gray-400">KILL_LOG.md</code>, not a reason to move the goalposts.',
        'hwv_negctl_title':  'Negative controls — weekly re-run, all 8 MEXC pairs, 2026-08-25',
        'hwv_negctl_body1':  'Every pair\'s real fill-adjusted monthly net is compared against two baselines built to have no real edge: <strong class="text-gray-400">random-entry timing</strong> and a <strong class="text-gray-400">shuffled-price series</strong>, run through the same spread/fee/hold-window rules, on a fresh kline pull (30 trials per control, seed 42). A pair has to beat both, not just be net positive, or the result is treated as noise. This re-runs weekly, not once and forgotten.',
        'hwv_negctl_body2':  'Result: <strong class="text-green-400">8/8 pairs beat both controls</strong> — the strongest margin was +110.7%/mo vs. −1.2%/mo and −115.6%/mo; the weakest margin was +10.2%/mo vs. −16.8%/mo and −37.5%/mo — still a clear pass on both controls for every pair. Source: <code class="text-gray-400">crypto_mm_mexc/docs/NEGATIVE_CONTROL_WEEKLY.md</code>.',
        'hwv_toxic_title':   'Toxic-flow stress testing — 7/7 original MEXC pairs, all 3 shock sizes',
        'hwv_toxic_body1':   'The original 7 live MEXC pairs (the pair that joined later isn\'t in this specific run yet) are each stress-tested by injecting a synthetic permanent price shock — 2-sigma, 3-sigma, and 5-sigma, sized from that pair\'s own realized bar-return volatility — at a random point in its history, then re-running the same fill/fee logic on the post-shock series. A pair has to stay fill-adjusted-profitable after all three shock sizes to pass.',
        'hwv_toxic_body2':   'Result: <strong class="text-green-400">all 7 pairs positive across all 3 shock sizes</strong> (21/21 pass) — e.g. one pair stayed +22.5% to +25.3%/mo fill-adjusted through a 5-sigma (2.48%) shock; another +54.5% to +59.3%/mo through the same range. Source: <code class="text-gray-400">crypto_mm_mexc/src/toxic_flow_check.py</code>, run 2026-08-25.',
        'disclaimer_h2':     'Important Disclaimer',
        # disclaimer body is LEGAL_PLACEHOLDER_PERFORMANCE_DISCLAIMER, not part of this dict
        'cta_get_started':   'Get Started →',
        'no_trades_title':   'No trades yet',
        'no_trades_body':    "The cohort hasn't recorded any trades yet. Check back soon.",
        'failed_to_load':    'Failed to load data.',
        'day_singular':      'day',
        'day_plural':        'days',
        'pnl_ctx':           '{days} {dayword} · since {date} · ${notional} per trade, {trades} trades',
        'pnl_notional_note': 'Notional ${n}/trade paper simulation — not a real account balance.',
        'locale':            'en-US',
    },
    'de': {
        'nav_get_started_free': 'Kostenlos starten →',
        'live_banner':      'Live — Echtzeit-Paper-Trading-Daten',
        'h1':                'Market-Making-Kohorten-Performance',
        'status_paper':      'Paper-Trading-Validierung',
        'subhead':           'Echte Ergebnisse von 10 live laufenden Paper-Trading-Market-Making-Bots — 8 Paare auf MEXC, 2 auf WEEX — jeder stellt unabhängig einen Geld-/Brief-Spread und erfasst jede Ausführung gegen echte Marktpreise. In Echtzeit aktualisiert. Kein Survivorship-Bias — jeder Trade wird erfasst.',
        'last_updated_label':'Zuletzt aktualisiert:',
        'see_changelog':     'Changelog ansehen',
        'stages_paragraph':  'Jedes Paar auf dieser Seite befindet sich aktuell in der <strong class="text-blue-300">Paper-Trading-Validierung</strong> — es werden echte Marktpreise mit simulierten Ausführungen gestellt. Bevor ein Paar jemals mit echtem Kapital angeboten wird, durchläuft es <strong class="text-yellow-300">Stresstests</strong> (Toxic-Flow-Schocks, Negativkontrollen und Modellierung der Ausführungskosten) und dann <strong class="text-green-300">Gestuftes Live</strong> (kleines echtes Kapital, enge Limits) — siehe <a href="#how-we-validate" class="text-gray-300 underline hover:text-white">Wie wir validieren</a> unten für das, was tatsächlich bisher durchgeführt wurde. Nichts hier hat diese späteren Stufen bereits erreicht; dieser Hinweis existiert, damit ein zukünftiger Übergang keine plötzliche, unerklärte Änderung ist.',
        'loading':           'Performance-Daten werden geladen…',
        'stat_total_rt':     'Round Trips gesamt',
        'stat_win_rate':     'Gewinnrate',
        'stat_realized_pnl': 'Realisierter P&amp;L',
        'stat_max_dd':       'Max. Drawdown',
        'stat_max_dd_suffix':'(gepoolt, pp)',
        'stat_avg_trade':    'Ø Trade',
        'stat_best_trade':   'Bester Trade',
        'stat_worst_trade':  'Schlechtester Trade',
        'stat_pairs_live':   'Paare live',
        'stats_footnote_pre':  'Jede Ausführung in dieser Kohorte ist mit einem festen Nominalwert von $50 bemessen (beide Exchanges, siehe Ergebnisse pro Paar unten) — „Realisierter P&amp;L" ist der gesamte $-Gewinn über alle ',
        'stats_footnote_post': ' Trades, dieselbe Summe, die im Diagramm „Gepoolter kumulierter P&amp;L" unten dargestellt wird. Geteilt durch den tatsächlich riskierten Gesamt-$-Betrag (Trades &times; $50) entspricht diese Dollarsumme dem einfachen Durchschnitt der eigenen %-Rendite jedes einzelnen Trades — keiner Summe der kumulierten Prozentsätze der 10 Paare, was das Ergebnis überzeichnen würde, da $50 dann als wiederverwendetes statt als das behandelt würde, was es ist: ein frischer Einsatz pro Trade. Ø/Bester/Schlechtester Trade unten sind dieselbe %-Rendite pro Trade, die richtige Einheit für eine einzelne Ausführung.',
        'eq_h2':             'Gepoolter kumulierter P&amp;L ($, alle 10 Paare)',
        'eq_since':          'Seit:',
        'eq_total':          'Gesamt:',
        'eq_footnote':       'In Dollar, nicht in %, bei $50/Trade — die Kurve wächst um den eigenen $-Gewinn/Verlust jedes Trades beim Schließen, sodass sie über Paare mit unterschiedlicher Trade-Anzahl direkt vergleichbar ist. „Realisierter P&amp;L" oben ist genau diese Summe.',
        'wr_h2':             'Gepoolte kumulierte Gewinnrate (%, alle 10 Paare)',
        'wr_current_label':  'Aktuell:',
        'wr_footnote':       'Laufende Gewinnrate über die kombinierte Trade-Sequenz aller 10 Paare, sortiert nach Schließzeit — gleiche „kumuliert seit Start"-Logik wie beim P&amp;L-Chart oben. „Gewinnrate" oben ist genau diese Zahl.',
        'chart_no_data':     'Noch nicht genug Daten für ein Diagramm.',
        'risk_h2':           'Risikokennzahlen',
        'risk_footnote':     'Sharpe und Sortino unten werden pro Trade berechnet (Mittelwert ÷ Standardabweichung der einzelnen Trade-%-Renditen, gepoolt über alle 10 Paare) und sind <strong class="text-gray-400">nicht annualisiert</strong> — Trades entstehen durch Ausführungen, nicht nach einem festen Zeitplan, daher würde eine Hochrechnung auf einen „Jahreswert" hier eine falsche Genauigkeit vortäuschen. Lesen Sie sie zusammen mit der angegebenen Stichprobengröße, nicht als eigenständige Zahl.',
        'rm_sharpe':         'Sharpe (pro Trade)',
        'rm_sortino':        'Sortino (pro Trade)',
        'rm_max_dd':         'Max. Drawdown',
        'rm_max_consec':     'Max. aufeinanderfolgende Verluste',
        'rm_sample_small':   'n/a — Stichprobe zu klein',
        'rm_n_trades':       'n={n} Trades',
        'rm_dd_ctx':         '$-Drawdown als % des gesamten eingesetzten $-Betrags',
        'rm_consec_ctx':     'von {n} Trades',
        'risk_ctx':          '{days} Tage · {n} Round Trips — kumuliert, nicht annualisiert',
        'pp_h2':             'Ergebnisse pro Paar',
        'pp_footnote':       'MEXC-Paare laufen mit 0 % Maker / 0,05 % Taker-Gebühren; WEEX-Paare mit 0,1 % Maker / 0,1 % Taker — beides ist bereits in der Netto-% jedes Trades unten enthalten, nicht als separate Zeile ausgewiesen. Klicken Sie auf eine Spaltenüberschrift zum Sortieren.',
        'th_pair':           'Paar',
        'th_exchange':       'Exchange',
        'th_status':         'Status',
        'th_days_live':      'Tage live',
        'th_trades':         'Trades',
        'th_win_pct':        'Gewinn %',
        'th_net_pct':        'Netto %',
        'th_best':           'Bester',
        'th_worst':          'Schlechtester',
        'th_open':           'Offen',
        'open_tag':          'offen',
        'h24_h2':            'Letzte 24 Stunden',
        'h24_footnote':      'Gepoolt über alle 10 Paare — geschlossene Trades und offene Positionen im rollierenden 24h-Fenster. Gleiche dollar-gewichtete $50/Trade-Methodik wie der Rest dieser Seite.',
        'h24_closed':        'Geschlossen (24h)',
        'h24_open_now':      'Aktuell offen',
        'h24_gross':         'Brutto $ (24h)',
        'h24_net':           'Netto $ (24h)',
        'h24_fee_slip':      'Gebühr: -${fee} · Slippage: -${slip}',
        'h24_pending_suffix':' · {n} von {m} Abrechnung ausstehend',
        'h24_pending_only':  '{n} geschlossen, Abrechnung ausstehend.',
        'h24_none_closed':   'Keine Trades in den letzten 24h geschlossen.',
        'open_positions_h3': 'Offene Positionen',
        'th_position':       'Position',
        'th_entry':          'Einstieg',
        'th_last_bar':       'Preis (letzte Bar)',
        'th_unrealized':     'Unrealisierter P&amp;L',
        'th_time_open':      'Offen seit',
        'no_open_positions': 'Keine offenen Positionen',
        'closed_24h_h3':     'Geschlossene Trades (24h)',
        'th_gross_pct':      'Brutto %',
        'th_fee_pct':        'Gebühr %',
        'th_slippage':       'Slippage',
        'th_net_pnl_pct':    'Netto-P&amp;L %',
        'th_reason':         'Grund',
        'th_closed':         'Geschlossen',
        'none_closed_24h_full': 'Keine Trades in den letzten 24 Stunden geschlossen',
        'pending':           'ausstehend',
        'fill_h2':           'Ausführungstyp-Verteilung (gepoolt)',
        'fill_footnote':     'Bei vollständigen Round Trips liegen beide Seiten als Maker-Limit-Orders (sie werden exakt zum gestellten Preis ausgeführt oder gar nicht — konstruktionsbedingt null Slippage). Erzwungene Schließungen sind der Ausstieg beim maximalen Haltefenster, eine echte Taker-Market-Order — siehe den Slippage-Hinweis unter Wie wir validieren unten.',
        'reason_complete':   'Vollständiger Round Trip (Maker/Maker)',
        'reason_forced':     'Erzwungene Schließung (max. Haltezeit erreicht)',
        'trades_count_pct':  '{n} Trades · {pct}%',
        'hwv_h2':            'Wie wir validieren',
        'hwv_intro':         'Bevor ein Paar einen Platz auf dieser Seite bekommt — und lange bevor es je echtes Kapital berührt — durchläuft es jedes Mal dieselbe Methodik. Alles unten ist eine konkrete, bereits durchgeführte Diagnose an den eigenen Quellsystemen dieser Kohorte (<code class="text-gray-400">crypto_mm_mexc</code> / <code class="text-gray-400">crypto_mm_weex</code>), keine Beschreibung eines Prozesses, den wir irgendwann durchführen wollen. Siehe <a href="/methodology" class="text-gray-300 underline hover:text-white">Methodik</a> für die allgemeinverständliche Übersicht dieser gleichen Stufen.',
        'hwv_gates_title':   'Vorregistrierte Gates',
        'hwv_gates_body':    'Bestehen/Nichtbestehen-Schwellenwerte — Mindestanzahl an Ausführungen, Gewinnraten-Untergrenze, Obergrenze für die Schwere erzwungener Schließungen — werden in der <code class="text-gray-400">GATE.md</code> des jeweiligen Quell-Repos festgehalten, bevor ein Paar zum Live-Paper-Trading hinzugefügt wird, nicht nachträglich gewählt, um zu einem beliebigen Ergebnis zu passen. Verfehlt ein Paar ein Gate, ist das ein protokollierter Kill in der <code class="text-gray-400">KILL_LOG.md</code> dieses Repos, kein Grund, die Torpfosten zu verschieben.',
        'hwv_negctl_title':  'Negativkontrollen — wöchentlicher erneuter Lauf, alle 8 MEXC-Paare, 25.08.2026',
        'hwv_negctl_body1':  'Der echte, ausführungsbereinigte monatliche Nettowert jedes Paares wird mit zwei Baselines verglichen, die absichtlich keinen echten Vorteil haben: <strong class="text-gray-400">zufälliges Entry-Timing</strong> und eine <strong class="text-gray-400">durchmischte Preisreihe</strong>, durch dieselben Spread-/Gebühren-/Haltefenster-Regeln laufen gelassen, auf einem frischen Kline-Abruf (30 Durchläufe pro Kontrolle, Seed 42). Ein Paar muss beide schlagen, nicht nur netto positiv sein, sonst gilt das Ergebnis als Rauschen. Dieser Lauf wiederholt sich wöchentlich, nicht nur einmalig.',
        'hwv_negctl_body2':  'Ergebnis: <strong class="text-green-400">8/8 Paare schlagen beide Kontrollen</strong> — die stärkste Marge war +110,7 %/Monat gegenüber −1,2 %/Monat und −115,6 %/Monat; die schwächste Marge war +10,2 %/Monat gegenüber −16,8 %/Monat und −37,5 %/Monat — bei jedem Paar weiterhin ein klarer Erfolg bei beiden Kontrollen. Quelle: <code class="text-gray-400">crypto_mm_mexc/docs/NEGATIVE_CONTROL_WEEKLY.md</code>.',
        'hwv_toxic_title':   'Toxic-Flow-Stresstests — 7/7 ursprüngliche MEXC-Paare, alle 3 Schockgrößen',
        'hwv_toxic_body1':   'Die ursprünglichen 7 Live-MEXC-Paare (das später hinzugekommene Paar ist in diesem spezifischen Lauf noch nicht enthalten) werden jeweils stressgetestet, indem ein synthetischer, dauerhafter Preisschock injiziert wird — 2-Sigma, 3-Sigma und 5-Sigma, bemessen an der eigenen realisierten Bar-Rendite-Volatilität des Paares — an einem zufälligen Punkt seiner Historie, gefolgt von einem erneuten Lauf derselben Ausführungs-/Gebührenlogik auf der Post-Schock-Serie. Ein Paar muss nach allen drei Schockgrößen ausführungsbereinigt profitabel bleiben, um zu bestehen.',
        'hwv_toxic_body2':   'Ergebnis: <strong class="text-green-400">alle 7 Paare positiv über alle 3 Schockgrößen</strong> (21/21 bestanden) — z. B. blieb ein Paar ausführungsbereinigt bei +22,5 % bis +25,3 %/Monat durch einen 5-Sigma-Schock (2,48 %); ein anderes bei +54,5 % bis +59,3 %/Monat über denselben Bereich. Quelle: <code class="text-gray-400">crypto_mm_mexc/src/toxic_flow_check.py</code>, Lauf vom 25.08.2026.',
        'disclaimer_h2':     'Wichtiger Hinweis',
        'cta_get_started':   'Jetzt starten →',
        'no_trades_title':   'Noch keine Trades',
        'no_trades_body':    'Für diese Kohorte wurden noch keine Trades erfasst. Schauen Sie bald wieder vorbei.',
        'failed_to_load':    'Daten konnten nicht geladen werden.',
        'day_singular':      'Tag',
        'day_plural':        'Tage',
        'pnl_ctx':           '{days} {dayword} · seit {date} · ${notional} pro Trade, {trades} Trades',
        'pnl_notional_note': 'Nominal ${n}/Trade Paper-Simulation — kein echtes Kontoguthaben.',
        'locale':            'de-DE',
    },
}

# ── Legal documents ─────────────────────────────────────────────────────────
# Rewritten 2026-09-07: the previous versions of all three documents described
# a different, non-existent product — "executes trades on Kraken Futures on
# your behalf," "your Kraken API keys," leverage risk language. The actual
# product: the user connects their OWN MEXC or WEEX account via a trade-only
# API key (no withdrawal access ever requested); FlinkTrade never takes
# custody of funds; there is no margin/leverage in the current bots. That
# mismatch was a live legal-compliance defect (see the audit that found it),
# not a translation gap, and it affected every signup in both languages
# (German had no version of these pages at all).
#
# Two sections in TERMS (Limitation of Liability, Governing Law/Dispute
# Resolution) are generic legal boilerplate carried over from the prior
# draft essentially unchanged. That boilerplate was NOT rewritten here and
# has NOT been reviewed by qualified legal counsel — see the HTML comments
# at those exact spots in templates/legal/terms.html. Getting a company's
# actual liability/jurisdiction/dispute-resolution position wrong (or
# leaving in someone else's) has real consequences, and this is not something
# to guess at from inside a codebase. The same applies to PRIVACY's "Your
# Rights" section (GDPR is directly relevant given active German-language
# marketing to EU customers) — flagged in templates/legal/privacy.html.
#
# RISK's "Execution & Data Accuracy Risk" section is a genuine, verified
# disclosure, not defensive boilerplate: at least one live exchange
# integration currently derives fee figures from that exchange's published
# rate schedule rather than a per-trade fee the exchange itself confirmed
# (its REST fill data has no fee field yet), and slippage isn't measured on
# every leg of every trade. Phrased generically here (no broker/file names)
# so it doesn't go stale the moment an integration improves, but it should
# stay honest, not be softened into pure legal boilerplate, as integrations
# change — see docs/ + this module's git history for the specifics that
# justified this wording on the date above.
TERMS = {
    'en': {
        'title':   'Terms of Service — flinktrade.com',
        'crumb':   '/ Terms of Service',
        'h1':      'Terms of Service',
        'updated': 'Last updated: September 2026',

        's1_h2': '1. Acceptance of Terms',
        's1_p':  'By creating an account or using flinktrade.com (the "Service"), you agree to be bound by these Terms of Service. If you do not agree, do not use the Service.',

        's2_h2': '2. Description of Service',
        's2_p':  'FlinkTrade lists automated market-making trading bots that connect to a cryptocurrency exchange account you own and control — currently MEXC and WEEX, with more planned. You generate an API key on your own exchange account, restricted to trade-only permissions with no withdrawal access, and provide it to FlinkTrade so a bot can place and manage orders on your behalf on that exchange. FlinkTrade never takes custody of your funds — your assets remain in your own exchange account at all times. The Service includes a paper trading mode (simulated orders against real market prices, no real funds involved) and a live trading mode (real orders placed on your connected exchange account using your own funds). FlinkTrade does not provide financial, investment, or trading advice.',

        's3_h2': '3. Eligibility',
        's3_p':  'You must be at least 18 years old and legally permitted to trade financial instruments in your jurisdiction. Cryptocurrency trading is not available in all countries, and you are responsible for confirming it is permitted where you live before using the Service.',

        's4_h2':  '4. Profit-Share Fee',
        's4_li1': "The Service is free to use. We charge 50% of your net monthly trading profit, calculated per connected bot above that bot's high watermark (its highest previously-billed balance).",
        's4_li2': 'If a bot has a losing month, no fee is charged for that bot and the loss is carried forward — you are never charged on recovering a previous loss, only on new net gains above your prior high watermark.',
        's4_li3': "You are invoiced via Stripe on the 1st of each month for the prior month's profit.",
        's4_li4': 'You have 14 days to pay. If payment is not received in that window, live trading is paused until the balance is cleared.',

        's5_h2': '5. Risk Disclosure',
        's5_p':  'Trading cryptocurrency — including the non-leveraged, spot market-making strategies offered here — involves a real risk of loss. Past performance of any bot, in paper trading or live trading, is not indicative of future results. You may lose some or all of the funds you allocate to a bot. Only trade with funds you can afford to lose entirely. See our full <a href="/legal/risk" class="text-green-400 hover:underline">Risk Disclosure</a> before enabling live trading.',

        's6_h2':  '6. Your Responsibilities',
        's6_li1': 'You are responsible for generating your exchange API key with trade-only permissions (no withdrawal access) and for keeping it and your account credentials secure.',
        's6_li2': "You are responsible for monitoring your connected exchange account and for any activity that occurs on it, including activity initiated by a bot you've connected.",
        's6_li3': 'You are responsible for all taxes and legal obligations arising from your trading activity in your jurisdiction.',
        's6_li4': 'You must not use the Service for any unlawful purpose.',

        's7_h2': '7. API Keys and Data',
        's7_p':  "Your exchange API keys are encrypted at rest using AES-256 (Fernet symmetric encryption). We store only encrypted ciphertext, decrypt a key only in memory at the moment it's needed to sign a request to the exchange it belongs to, and never transmit your keys to any party other than that exchange. You may disconnect and delete your keys at any time from Broker Keys in your account.",

        's8_h2': '8. Limitation of Liability',
        's8_p':  'To the maximum extent permitted by law, flinktrade.com and its operators shall not be liable for any direct, indirect, incidental, or consequential damages arising from the use of the Service, including but not limited to trading losses, exchange outages, or losses arising from a connected exchange account.',

        's9_h2': '9. Termination',
        's9_p':  'We reserve the right to suspend or terminate accounts that violate these terms. You may delete your account at any time; doing so does not affect your own exchange account, which remains under your sole control.',

        's10_h2': '10. Governing Law',
        's10_p':  'These terms are governed by the laws of England and Wales. Disputes shall be resolved through binding arbitration.',

        's11_h2': '11. Changes to Terms',
        's11_p':  'We may update these terms from time to time. Continued use of the Service after changes constitutes acceptance of the new terms.',

        'contact_h2': 'Contact',
        'contact_p':  'For questions about these terms, <a href="/contact" class="text-green-400 hover:underline">contact us here</a>.',
    },
    'de': {
        'title':   'Nutzungsbedingungen — flinktrade.com',
        'crumb':   '/ Nutzungsbedingungen',
        'h1':      'Nutzungsbedingungen',
        'updated': 'Zuletzt aktualisiert: September 2026',

        's1_h2': '1. Annahme der Bedingungen',
        's1_p':  'Mit der Erstellung eines Kontos oder der Nutzung von flinktrade.com (der „Service") erklären Sie sich mit diesen Nutzungsbedingungen einverstanden. Falls Sie nicht einverstanden sind, nutzen Sie den Service bitte nicht.',

        's2_h2': '2. Beschreibung des Service',
        's2_p':  'FlinkTrade listet automatisierte Market-Making-Trading-Bots, die sich mit einem Kryptowährungs-Exchange-Konto verbinden, das Ihnen gehört und das Sie selbst kontrollieren — aktuell MEXC und WEEX, weitere sind geplant. Sie erstellen auf Ihrem eigenen Exchange-Konto einen API-Schlüssel mit ausschließlich Handelsrechten, ohne Auszahlungszugriff, und stellen ihn FlinkTrade zur Verfügung, damit ein Bot in Ihrem Namen Orders auf dieser Exchange platzieren und verwalten kann. FlinkTrade übernimmt zu keinem Zeitpunkt die Verwahrung Ihrer Gelder — Ihr Vermögen verbleibt jederzeit in Ihrem eigenen Exchange-Konto. Der Service umfasst einen Paper-Trading-Modus (simulierte Orders gegen echte Marktpreise, ohne echtes Geld) und einen Live-Trading-Modus (echte Orders auf Ihrem verbundenen Exchange-Konto mit Ihrem eigenen Geld). FlinkTrade erteilt keine Finanz-, Anlage- oder Handelsberatung.',

        's3_h2': '3. Teilnahmeberechtigung',
        's3_p':  'Sie müssen mindestens 18 Jahre alt und rechtlich berechtigt sein, in Ihrer Rechtsordnung mit Finanzinstrumenten zu handeln. Kryptowährungshandel ist nicht in allen Ländern verfügbar; Sie sind selbst dafür verantwortlich zu prüfen, ob er an Ihrem Wohnort zulässig ist, bevor Sie den Service nutzen.',

        's4_h2':  '4. Gewinnbeteiligungsgebühr',
        's4_li1': 'Die Nutzung des Service ist kostenlos. Wir berechnen 50 % Ihres monatlichen Nettohandelsgewinns, ermittelt je verbundenem Bot oberhalb des bisherigen Höchststands dieses Bots (des höchsten zuvor abgerechneten Kontostands).',
        's4_li2': 'Erzielt ein Bot in einem Monat einen Verlust, fällt für diesen Bot keine Gebühr an, und der Verlust wird vorgetragen — Ihnen wird niemals etwas für das Aufholen eines früheren Verlusts berechnet, sondern nur für neue Nettogewinne oberhalb Ihres bisherigen Höchststands.',
        's4_li3': 'Sie erhalten am 1. jedes Monats über Stripe eine Rechnung für den Gewinn des Vormonats.',
        's4_li4': 'Sie haben 14 Tage Zeit zur Zahlung. Geht die Zahlung in diesem Zeitraum nicht ein, wird das Live-Trading pausiert, bis der offene Betrag beglichen ist.',

        's5_h2': '5. Risikohinweis',
        's5_p':  'Der Handel mit Kryptowährungen — einschließlich der hier angebotenen, nicht gehebelten Spot-Market-Making-Strategien — birgt ein reales Verlustrisiko. Die bisherige Wertentwicklung eines Bots, ob im Paper- oder im Live-Trading, lässt keine Rückschlüsse auf zukünftige Ergebnisse zu. Sie können einen Teil oder die gesamten einem Bot zugewiesenen Mittel verlieren. Handeln Sie nur mit Mitteln, deren vollständigen Verlust Sie sich leisten können. Lesen Sie unseren vollständigen <a href="/legal/risk" class="text-green-400 hover:underline">Risikohinweis</a>, bevor Sie Live-Trading aktivieren.',

        's6_h2':  '6. Ihre Verantwortlichkeiten',
        's6_li1': 'Sie sind dafür verantwortlich, Ihren Exchange-API-Schlüssel mit ausschließlich Handelsrechten (ohne Auszahlungszugriff) zu erstellen und diesen sowie Ihre Kontozugangsdaten sicher zu verwahren.',
        's6_li2': 'Sie sind dafür verantwortlich, Ihr verbundenes Exchange-Konto zu überwachen, sowie für sämtliche darauf stattfindende Aktivität, einschließlich der von einem verbundenen Bot ausgelösten Aktivität.',
        's6_li3': 'Sie sind für sämtliche Steuern und rechtlichen Verpflichtungen verantwortlich, die sich aus Ihrer Handelstätigkeit in Ihrer Rechtsordnung ergeben.',
        's6_li4': 'Sie dürfen den Service nicht für rechtswidrige Zwecke nutzen.',

        's7_h2': '7. API-Schlüssel und Daten',
        's7_p':  'Ihre Exchange-API-Schlüssel werden mit AES-256 (Fernet, symmetrische Verschlüsselung) verschlüsselt gespeichert. Wir speichern ausschließlich verschlüsselten Chiffretext, entschlüsseln einen Schlüssel nur im Arbeitsspeicher und nur in dem Moment, in dem er benötigt wird, um eine Anfrage an die zugehörige Exchange zu signieren, und übermitteln Ihre Schlüssel niemals an eine andere Partei als diese Exchange. Sie können Ihre Schlüssel jederzeit unter „Broker-Keys" in Ihrem Konto trennen und löschen.',

        's8_h2': '8. Haftungsbeschränkung',
        's8_p':  'Im gesetzlich zulässigen Höchstumfang haften flinktrade.com und dessen Betreiber nicht für direkte, indirekte, beiläufig entstandene oder Folgeschäden aus der Nutzung des Service, einschließlich, aber nicht beschränkt auf Handelsverluste, Exchange-Ausfälle oder Verluste, die aus einem verbundenen Exchange-Konto entstehen.',

        's9_h2': '9. Kündigung',
        's9_p':  'Wir behalten uns das Recht vor, Konten zu sperren oder zu kündigen, die gegen diese Bedingungen verstoßen. Sie können Ihr Konto jederzeit löschen; dies hat keine Auswirkung auf Ihr eigenes Exchange-Konto, das weiterhin ausschließlich unter Ihrer Kontrolle steht.',

        's10_h2': '10. Anwendbares Recht',
        's10_p':  'Diese Bedingungen unterliegen dem Recht von England und Wales. Streitigkeiten werden durch ein bindendes Schiedsverfahren beigelegt.',

        's11_h2': '11. Änderungen der Bedingungen',
        's11_p':  'Wir können diese Bedingungen von Zeit zu Zeit aktualisieren. Die fortgesetzte Nutzung des Service nach einer Änderung gilt als Annahme der neuen Bedingungen.',

        'contact_h2': 'Kontakt',
        'contact_p':  'Bei Fragen zu diesen Bedingungen <a href="/contact" class="text-green-400 hover:underline">kontaktieren Sie uns hier</a>.',
    },
}

PRIVACY = {
    'en': {
        'title':   'Privacy Policy — flinktrade.com',
        'crumb':   '/ Privacy Policy',
        'h1':      'Privacy Policy',
        'updated': 'Last updated: September 2026',

        's1_h2':  '1. Information We Collect',
        's1_li1': '<strong class="text-white">Account data:</strong> username, email address, hashed password (bcrypt)',
        's1_li2': "<strong class=\"text-white\">Broker connection data:</strong> which exchange(s) and trading pair(s) you've connected, and encrypted API credentials for them",
        's1_li3': '<strong class="text-white">Trading data:</strong> trade history, balances, and P&amp;L reported by your connected exchange account, stored in an encrypted database on our server',
        's1_li4': '<strong class="text-white">Usage data:</strong> server access logs, IP addresses (retained for 30 days)',
        's1_li5': '<strong class="text-white">Payment data:</strong> handled entirely by Stripe — we store only invoice IDs and payment status, never card details',

        's2_h2':  '2. How We Use Your Information',
        's2_li1': "Sign and submit trade orders to the exchange you've connected, strictly to operate the bot(s) you've selected",
        's2_li2': 'Send account verification and invoice emails',
        's2_li3': 'Send Telegram trade alerts (if you enable them)',
        's2_li4': 'Calculate profit-share invoices',
        's2_li5': 'Detect and prevent fraud or abuse',

        's3_h2':    '3. Data Sharing',
        's3_intro': 'We do not sell, rent, or share your personal data with third parties for marketing purposes. We share data only with:',
        's3_li1':   "<strong class=\"text-white\">Your connected exchange</strong> (MEXC, WEEX, or another exchange we support) — your encrypted API key is decrypted in memory only to sign the specific requests needed to operate your bot; those signed requests are sent directly to that exchange's own servers. We do not send your credentials anywhere else.",
        's3_li2':   '<strong class="text-white">Stripe</strong> — for invoice and payment processing',
        's3_li3':   'Law enforcement, if required by valid legal process',

        's4_h2':  '4. Data Security',
        's4_li1': 'All data is transmitted over HTTPS (TLS 1.2+)',
        's4_li2': 'Passwords are hashed with bcrypt (never stored in plain text)',
        's4_li3': 'API keys are encrypted with AES-256 at rest',
        's4_li4': 'The server runs fail2ban and a UFW firewall',

        's5_h2': '5. Data Retention',
        's5_p':  'We retain your account and trade data for as long as your account is active. You may request deletion of your account and all associated data by contacting us. Trade history may be retained for up to 7 years for legal and tax compliance purposes.',

        's6_h2': '6. Cookies',
        's6_p':  'We use a single session cookie (Flask session) to keep you logged in and to remember your language preference. We do not use tracking cookies or third-party analytics.',

        's7_h2': '7. Your Rights',
        's7_p':  'Depending on your jurisdiction, you may have rights to access, correct, delete, restrict, or receive a copy of your personal data, and to object to certain processing. If you are in the EU/EEA, this includes the rights available to you under the General Data Protection Regulation (GDPR), including the right to lodge a complaint with your local data protection supervisory authority. To exercise any of these rights, <a href="/contact" class="text-green-400 hover:underline">contact us here</a>.',

        's8_h2': '8. Changes',
        's8_p':  'We will notify you via email of any material changes to this policy.',

        'contact_h2': 'Contact',
        'contact_p':  '<a href="/contact" class="text-green-400 hover:underline">Contact us via our contact form</a>.',
    },
    'de': {
        'title':   'Datenschutzerklärung — flinktrade.com',
        'crumb':   '/ Datenschutzerklärung',
        'h1':      'Datenschutzerklärung',
        'updated': 'Zuletzt aktualisiert: September 2026',

        's1_h2':  '1. Daten, die wir erheben',
        's1_li1': '<strong class="text-white">Kontodaten:</strong> Benutzername, E-Mail-Adresse, gehashtes Passwort (bcrypt)',
        's1_li2': '<strong class="text-white">Broker-Verbindungsdaten:</strong> welche Exchange(s) und Handelspaar(e) Sie verbunden haben, sowie die dazugehörigen verschlüsselten API-Zugangsdaten',
        's1_li3': '<strong class="text-white">Handelsdaten:</strong> Trade-Historie, Kontostände und P&amp;L, gemeldet von Ihrem verbundenen Exchange-Konto, gespeichert in einer verschlüsselten Datenbank auf unserem Server',
        's1_li4': '<strong class="text-white">Nutzungsdaten:</strong> Server-Zugriffsprotokolle, IP-Adressen (30 Tage aufbewahrt)',
        's1_li5': '<strong class="text-white">Zahlungsdaten:</strong> werden vollständig von Stripe verarbeitet — wir speichern nur Rechnungs-IDs und Zahlungsstatus, niemals Kartendaten',

        's2_h2':  '2. Wie wir Ihre Daten verwenden',
        's2_li1': 'Signieren und Übermitteln von Trade-Orders an die von Ihnen verbundene Exchange, ausschließlich um den bzw. die von Ihnen ausgewählten Bot(s) zu betreiben',
        's2_li2': 'Versand von Kontobestätigungs- und Rechnungs-E-Mails',
        's2_li3': 'Versand von Telegram-Trade-Benachrichtigungen (falls von Ihnen aktiviert)',
        's2_li4': 'Berechnung der Gewinnbeteiligungsrechnungen',
        's2_li5': 'Erkennung und Verhinderung von Betrug oder Missbrauch',

        's3_h2':    '3. Datenweitergabe',
        's3_intro': 'Wir verkaufen, vermieten oder teilen Ihre personenbezogenen Daten nicht zu Marketingzwecken mit Dritten. Wir geben Daten ausschließlich weiter an:',
        's3_li1':   '<strong class="text-white">Die von Ihnen verbundene Exchange</strong> (MEXC, WEEX oder eine andere von uns unterstützte Exchange) — Ihr verschlüsselter API-Schlüssel wird nur im Arbeitsspeicher entschlüsselt, um die spezifischen Anfragen zu signieren, die zum Betrieb Ihres Bots nötig sind; diese signierten Anfragen werden direkt an die Server dieser Exchange gesendet. Wir übermitteln Ihre Zugangsdaten an niemanden sonst.',
        's3_li2':   '<strong class="text-white">Stripe</strong> — für die Rechnungs- und Zahlungsabwicklung',
        's3_li3':   'Strafverfolgungsbehörden, sofern durch ein gültiges rechtliches Verfahren gefordert',

        's4_h2':  '4. Datensicherheit',
        's4_li1': 'Alle Daten werden über HTTPS (TLS 1.2+) übertragen',
        's4_li2': 'Passwörter werden mit bcrypt gehasht (niemals im Klartext gespeichert)',
        's4_li3': 'API-Schlüssel werden mit AES-256 verschlüsselt gespeichert',
        's4_li4': 'Der Server nutzt fail2ban und eine UFW-Firewall',

        's5_h2': '5. Datenspeicherung',
        's5_p':  'Wir speichern Ihre Konto- und Handelsdaten, solange Ihr Konto aktiv ist. Sie können die Löschung Ihres Kontos und aller zugehörigen Daten beantragen, indem Sie uns kontaktieren. Die Trade-Historie kann zu rechtlichen und steuerlichen Zwecken bis zu 7 Jahre aufbewahrt werden.',

        's6_h2': '6. Cookies',
        's6_p':  'Wir verwenden ein einzelnes Sitzungscookie (Flask-Session), um Sie angemeldet zu halten und Ihre Sprachpräferenz zu speichern. Wir verwenden keine Tracking-Cookies oder Analyse-Tools von Drittanbietern.',

        's7_h2': '7. Ihre Rechte',
        's7_p':  'Je nach Ihrer Rechtsordnung haben Sie unter Umständen das Recht auf Auskunft, Berichtigung, Löschung, Einschränkung der Verarbeitung oder Erhalt einer Kopie Ihrer personenbezogenen Daten sowie das Recht, bestimmten Verarbeitungen zu widersprechen. Befinden Sie sich in der EU/im EWR, umfasst dies die Ihnen nach der Datenschutz-Grundverordnung (DSGVO) zustehenden Rechte, einschließlich des Rechts, Beschwerde bei Ihrer zuständigen Datenschutzaufsichtsbehörde einzulegen. Um eines dieser Rechte auszuüben, <a href="/contact" class="text-green-400 hover:underline">kontaktieren Sie uns hier</a>.',

        's8_h2': '8. Änderungen',
        's8_p':  'Wir werden Sie per E-Mail über wesentliche Änderungen dieser Richtlinie informieren.',

        'contact_h2': 'Kontakt',
        'contact_p':  '<a href="/contact" class="text-green-400 hover:underline">Kontaktieren Sie uns über unser Kontaktformular</a>.',
    },
}

RISK = {
    'en': {
        'title':   'Risk Disclosure — flinktrade.com',
        'crumb':   '/ Risk Disclosure',
        'h1':      'Risk Disclosure Statement',
        'subhead': 'Please read this document carefully before using live trading features.',

        's1_h2': '1. High Risk of Loss',
        's1_p':  'Trading cryptocurrency — including the non-leveraged, spot market-making strategies offered on FlinkTrade — is speculative and involves a substantial risk of loss. You may lose some or all of the funds you allocate to a bot. Only allocate funds you can afford to lose entirely without affecting your financial wellbeing.',

        's2_h2': '2. No Leverage, But Not Risk-Free',
        's2_p':  "The bots currently offered on FlinkTrade trade spot — they do not use margin or leverage, and only ever trade with the balance actually available in your connected exchange account. This means you cannot lose more than the funds you've allocated to a bot on that exchange. It does not mean trading is risk-free: adverse price moves, exchange fees, and slippage can still produce a net loss on any given trade or over any given period.",

        's3_h2': '3. Algorithmic Trading Risk',
        's3_p':  'Each bot operates on a fixed strategy and statistical assumptions that may not perform as expected in future market conditions. Software bugs, data feed interruptions, network outages, or exchange-side issues may cause a bot to behave unexpectedly, place unintended orders, or fail to execute or close trades when it should.',

        's4_h2': '4. No Guarantee of Profit',
        's4_p':  'Past performance of any bot — whether in paper trading or live trading — is not indicative of future results. The paper trading results shown on our performance page were generated in simulated conditions using real market prices, and may not be achievable with real funds under all market conditions.',

        's5_h2': '5. Execution &amp; Data Accuracy Risk',
        's5_p':  "Fee and slippage figures we record and display for a trade are calculated using the price and fee-schedule data available to us at the time. Depending on the exchange and the specific integration in use, this may be a good-faith estimate derived from that exchange's published rate schedule rather than a fee amount the exchange has separately confirmed for that specific trade, and slippage may not be separately measured on every leg of every trade. We work to make these figures as accurate as possible and improve them as our exchange integrations mature, but you should not treat a displayed fee, slippage, or P&amp;L figure as an exchange-certified statement.",

        's6_h2':  '6. Market Risk',
        's6_li1': 'Cryptocurrency markets operate 24/7 and can experience extreme volatility at any time',
        's6_li2': 'Liquidity may be insufficient to fill orders at expected prices (slippage)',
        's6_li3': 'Exchange downtime or maintenance may prevent trade execution',
        's6_li4': 'Regulatory changes may affect the legality or operation of cryptocurrency trading in your jurisdiction',

        's7_h2':  '7. Technology Risk',
        's7_li1': 'Server downtime may prevent a bot from monitoring or closing positions',
        's7_li2': "API rate limits, outages, or changes made by the exchange(s) you've connected (MEXC, WEEX, or others we support) may affect bot functionality",
        's7_li3': 'Connectivity interruptions may result in missed trades or unclosed positions',

        's8_h2': '8. Start with Paper Trading',
        's8_p':  "We strongly recommend using paper trading mode for a minimum of several weeks before switching to live trading. This lets you observe a bot's behaviour across different market conditions without risking real funds.",

        's9_h2': '9. Not Financial Advice',
        's9_p':  'Nothing on flinktrade.com constitutes financial, investment, or trading advice. You are solely responsible for your own decision to connect a bot, allocate funds to it, and continue or stop using it.',

        's10_h2': '10. Regulatory Compliance',
        's10_p':  'It is your responsibility to ensure that using automated trading tools, and connecting a third-party API key to your exchange account, is legal in your jurisdiction. Some countries restrict or prohibit cryptocurrency trading. Consult a qualified legal advisor if in doubt.',

        'summary_label': 'Summary',
        'summary_body':  "You can lose some or all of the funds you allocate to a bot. Past results don't predict future results. Displayed fee and slippage figures may be estimates, not exchange-confirmed values. The bot may have bugs or fail. Only trade what you can afford to lose. Start with paper mode.",
    },
    'de': {
        'title':   'Risikohinweis — flinktrade.com',
        'crumb':   '/ Risikohinweis',
        'h1':      'Risikohinweis',
        'subhead': 'Bitte lesen Sie dieses Dokument sorgfältig, bevor Sie Live-Trading-Funktionen nutzen.',

        's1_h2': '1. Hohes Verlustrisiko',
        's1_p':  'Der Handel mit Kryptowährungen — einschließlich der auf FlinkTrade angebotenen, nicht gehebelten Spot-Market-Making-Strategien — ist spekulativ und mit einem erheblichen Verlustrisiko verbunden. Sie können einen Teil oder die gesamten einem Bot zugewiesenen Mittel verlieren. Weisen Sie nur Mittel zu, deren vollständigen Verlust Sie sich leisten können, ohne dass dies Ihre finanzielle Situation beeinträchtigt.',

        's2_h2': '2. Kein Hebel, aber nicht risikofrei',
        's2_p':  'Die derzeit auf FlinkTrade angebotenen Bots handeln im Spot-Markt — sie verwenden keine Margin und keinen Hebel und handeln ausschließlich mit dem Guthaben, das tatsächlich auf Ihrem verbundenen Exchange-Konto verfügbar ist. Das bedeutet, Sie können nicht mehr verlieren als die einem Bot auf dieser Exchange zugewiesenen Mittel. Es bedeutet nicht, dass der Handel risikofrei ist: ungünstige Preisbewegungen, Exchange-Gebühren und Slippage können weiterhin bei einzelnen Trades oder über einen bestimmten Zeitraum zu einem Nettoverlust führen.',

        's3_h2': '3. Risiko des algorithmischen Handels',
        's3_p':  'Jeder Bot arbeitet nach einer festen Strategie und statistischen Annahmen, die sich unter zukünftigen Marktbedingungen möglicherweise nicht wie erwartet verhalten. Softwarefehler, Unterbrechungen der Datenzufuhr, Netzwerkausfälle oder Probleme auf Seiten der Exchange können dazu führen, dass ein Bot sich unerwartet verhält, unbeabsichtigte Orders platziert oder Trades nicht wie vorgesehen ausführt oder schließt.',

        's4_h2': '4. Keine Gewinngarantie',
        's4_p':  'Die bisherige Wertentwicklung eines Bots — ob im Paper- oder im Live-Trading — lässt keine Rückschlüsse auf zukünftige Ergebnisse zu. Die auf unserer Performance-Seite gezeigten Paper-Trading-Ergebnisse wurden unter simulierten Bedingungen mit echten Marktpreisen erzielt und sind unter Umständen mit echten Mitteln nicht unter allen Marktbedingungen erreichbar.',

        's5_h2': '5. Ausführungs- und Datenrichtigkeitsrisiko',
        's5_p':  'Die von uns erfassten und angezeigten Gebühren- und Slippage-Werte für einen Trade werden anhand der uns zum jeweiligen Zeitpunkt vorliegenden Preis- und Gebührentabellendaten berechnet. Je nach Exchange und der jeweils verwendeten Anbindung kann es sich dabei um eine nach bestem Wissen erstellte Schätzung auf Basis der veröffentlichten Gebührentabelle dieser Exchange handeln, statt um einen von der Exchange für diesen konkreten Trade gesondert bestätigten Betrag; Slippage wird möglicherweise nicht bei jedem Teilschritt jedes Trades gesondert gemessen. Wir bemühen uns, diese Werte so genau wie möglich zu halten und sie mit fortschreitender Reife unserer Exchange-Anbindungen zu verbessern — Sie sollten einen angezeigten Gebühren-, Slippage- oder P&amp;L-Wert jedoch nicht als von der Exchange bestätigte Angabe betrachten.',

        's6_h2':  '6. Marktrisiko',
        's6_li1': 'Kryptowährungsmärkte sind 24/7 geöffnet und können jederzeit extreme Volatilität aufweisen',
        's6_li2': 'Die Liquidität kann unzureichend sein, um Orders zu den erwarteten Preisen auszuführen (Slippage)',
        's6_li3': 'Ausfallzeiten oder Wartungsarbeiten der Exchange können die Ausführung von Trades verhindern',
        's6_li4': 'Regulatorische Änderungen können die Zulässigkeit oder den Betrieb des Kryptowährungshandels in Ihrer Rechtsordnung beeinträchtigen',

        's7_h2':  '7. Technologierisiko',
        's7_li1': 'Server-Ausfallzeiten können einen Bot daran hindern, Positionen zu überwachen oder zu schließen',
        's7_li2': 'API-Ratenlimits, Ausfälle oder Änderungen seitens der von Ihnen verbundenen Exchange(s) (MEXC, WEEX oder andere von uns unterstützte) können die Funktionsfähigkeit des Bots beeinträchtigen',
        's7_li3': 'Verbindungsunterbrechungen können zu verpassten Trades oder nicht geschlossenen Positionen führen',

        's8_h2': '8. Beginnen Sie mit Paper-Trading',
        's8_p':  'Wir empfehlen dringend, den Paper-Trading-Modus mindestens mehrere Wochen lang zu nutzen, bevor Sie zum Live-Trading wechseln. So können Sie das Verhalten eines Bots unter verschiedenen Marktbedingungen beobachten, ohne echte Mittel zu riskieren.',

        's9_h2': '9. Keine Finanzberatung',
        's9_p':  'Nichts auf flinktrade.com stellt eine Finanz-, Anlage- oder Handelsberatung dar. Sie sind allein verantwortlich für Ihre eigene Entscheidung, einen Bot zu verbinden, ihm Mittel zuzuweisen sowie die Nutzung fortzusetzen oder zu beenden.',

        's10_h2': '10. Regulatorische Compliance',
        's10_p':  'Es liegt in Ihrer Verantwortung sicherzustellen, dass die Nutzung automatisierter Handelswerkzeuge sowie das Verbinden eines API-Schlüssels eines Drittanbieters mit Ihrem Exchange-Konto in Ihrer Rechtsordnung zulässig ist. Manche Länder schränken den Kryptowährungshandel ein oder verbieten ihn. Wenden Sie sich im Zweifel an einen qualifizierten Rechtsberater.',

        'summary_label': 'Zusammenfassung',
        'summary_body':  'Sie können einen Teil oder die gesamten einem Bot zugewiesenen Mittel verlieren. Vergangene Ergebnisse sagen zukünftige Ergebnisse nicht voraus. Angezeigte Gebühren- und Slippage-Werte können Schätzungen sein, keine von der Exchange bestätigten Werte. Der Bot kann Fehler aufweisen oder ausfallen. Handeln Sie nur mit Mitteln, deren Verlust Sie verkraften können. Beginnen Sie mit dem Paper-Modus.',
    },
}

_PAGES = {
    'landing':               LANDING,
    'pricing':                PRICING,
    'faq':                    FAQ,
    'methodology':             METHODOLOGY,
    'signup':                  SIGNUP,
    'onboarding':              ONBOARDING,
    'performance_detail':      PERFORMANCE_DETAIL,
    'broker_keys':             BROKER_KEYS,
    'live_portfolio':          LIVE_PORTFOLIO,
    'live_portfolio_report':   LIVE_PORTFOLIO_REPORT,
    'login':                   LOGIN,
    'contact':                 CONTACT,
    'verify_email':            VERIFY_EMAIL,
    'email':                   EMAIL,
    'twofa_verify':            TWOFA_VERIFY,
    'how_it_works':            HOW_IT_WORKS,
    'performance_changelog':   PERFORMANCE_CHANGELOG,
    'performance':             PERFORMANCE,
    'terms':                   TERMS,
    'privacy':                 PRIVACY,
    'risk':                    RISK,
}


def t(page: str, lang: str) -> dict:
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return _PAGES[page][lang]


def nav(lang: str) -> dict:
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return NAV[lang]
