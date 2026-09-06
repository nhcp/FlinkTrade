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
#  SCOPE — deliberately limited to the 7 pages that got bilingual support:
#  landing ("/"), pricing, faq, methodology, signup, the per-bot
#  performance detail page, and broker-keys (the credential connect/
#  disconnect wizard). Everything else in the app (dashboard,
#  account/settings, /performance leaderboard itself, /how-it-works,
#  /login, /legal/*, /contact, strategy-lab, ...) stays English-only for
#  now — those pages weren't asked for and translating them is a separate
#  future pass. Nav links from a translated page to one of those still-
#  English-only pages intentionally point at the plain English URL even
#  when lang='de' — only the link LABEL is translated, not a destination
#  that doesn't exist yet.
#
#  broker-keys is a special case: it `{% extends "base.html" %}` — the
#  shared authenticated-app shell (sidebar nav, header) used by every
#  other logged-in page (dashboard, account, settings, strategy-lab, ...).
#  Translating that shell is out of scope (it would half-translate every
#  other English-only authenticated page too), so base.html's sidebar/
#  header stay English even when lang='de' on broker-keys; only
#  broker_keys.html's own {% block content %}/{% block scripts %} content
#  is bilingual, with its own compact language toggle inside that block
#  (base.html has no toggle of its own). base.html's `<html lang="...">`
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


def page_urls(lang: str) -> dict:
    """Lang-aware hrefs for the addressable in-scope pages (performance-
    detail needs a pair slug so callers build its URL themselves). English
    is unprefixed (default); German is /de/-prefixed."""
    prefix = '/de' if lang == 'de' else ''
    return {
        'home':        prefix or '/',
        'pricing':     f'{prefix}/pricing',
        'faq':         f'{prefix}/faq',
        'methodology': f'{prefix}/methodology',
        'signup':      f'{prefix}/signup',
        'broker_keys': f'{prefix}/broker-keys',
    }


def resolve_lang(path: str) -> str:
    return 'de' if (path == '/de' or path.startswith('/de/')) else 'en'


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
        'label_password':   'Password',
        'ph_full_name':     'John Smith',
        'ph_address':       'Street, City, Country',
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
        'label_password':   'Passwort',
        'ph_full_name':     'Max Mustermann',
        'ph_address':       'Straße, Stadt, Land',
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

_PAGES = {
    'landing':             LANDING,
    'pricing':             PRICING,
    'faq':                 FAQ,
    'methodology':         METHODOLOGY,
    'signup':              SIGNUP,
    'performance_detail':  PERFORMANCE_DETAIL,
    'broker_keys':         BROKER_KEYS,
}


def t(page: str, lang: str) -> dict:
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return _PAGES[page][lang]


def nav(lang: str) -> dict:
    lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG
    return NAV[lang]
