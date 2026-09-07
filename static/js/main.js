// ── Shared state ──────────────────────────────
let currentTimeframe = '5m';

// ── Timeframe selector ─────────────────────────
function setTimeframe(tf) {
  currentTimeframe = tf;
  document.querySelectorAll('.tf-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.tf === tf)
  );
  if (typeof onTfChange === 'function') onTfChange(tf);
}

// ── Logout ────────────────────────────────────
function logout() {
  window.location.href = '/logout';
}

// ── Mobile sidebar ────────────────────────────
function openSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  if (sidebar) sidebar.classList.add('open');
  if (overlay) overlay.classList.remove('hidden');
  document.body.style.overflow = 'hidden';
}

function closeSidebar() {
  const sidebar = document.getElementById('sidebar');
  const overlay = document.getElementById('sidebar-overlay');
  if (sidebar) sidebar.classList.remove('open');
  if (overlay) overlay.classList.add('hidden');
  document.body.style.overflow = '';
}

// Close sidebar when any nav link is tapped (mobile)
document.addEventListener('DOMContentLoaded', function () {
  document.querySelectorAll('.nav-link').forEach(function (link) {
    link.addEventListener('click', function () {
      if (window.innerWidth < 1024) closeSidebar();
    });
  });
});

// ── Trading mode badge ─────────────────────────
// Per-user: reflects whether the LOGGED-IN user has their own active real
// broker connection, not the server-wide TRADING_MODE env var (every user
// used to see the same badge regardless of their own account).
fetch('/api/account/trading-mode').then(r => r.json()).then(d => {
  const badge = document.getElementById('mode-badge');
  if (!badge || !d || d.ok === false) return;
  badge.textContent = d.text;
  badge.title = d.title;
  badge.className = d.live
    ? 'text-xs px-2 py-0.5 rounded border border-red-500/60 text-red-400 font-bold cursor-help'
    : 'text-xs px-2 py-0.5 rounded border border-yellow-600/50 text-yellow-500 font-semibold cursor-help';
}).catch(() => {});

// ── Timestamp ─────────────────────────────────
function updateTimestamp() {
  const el = document.getElementById('last-updated');
  if (el) el.textContent = 'Updated ' + new Date().toLocaleTimeString();
}

// ── Format helpers ─────────────────────────────
function fmtPrice(n) {
  if (!n && n !== 0) return '—';
  return '$' + parseFloat(n).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function fmtPct(n) {
  if (!n && n !== 0) return '—';
  const s = parseFloat(n).toFixed(2);
  return (n >= 0 ? '+' : '') + s + '%';
}
