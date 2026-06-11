// ── Shared state ──────────────────────────────
let currentCoin      = 'PI_XBTUSD';
let currentTimeframe = '5m';

// ── Coin & timeframe selectors ────────────────
function setCoin(coin) {
  currentCoin = coin;
  document.querySelectorAll('.coin-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.coin === coin)
  );
  if (typeof onCoinChange === 'function') onCoinChange(coin);
}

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

// ── Bot control ───────────────────────────────
async function startBot() {
  const btn = document.getElementById('btn-start-bot');
  if (btn) { btn.disabled = true; btn.textContent = 'Starting...'; }
  try {
    const r = await fetch('/api/bot/start', { method: 'POST' }).then(r => r.json());
    if (r.status !== 'ok') alert(r.message || 'Failed to start bot');
  } catch (e) {
    alert('Error starting bot');
  }
  setTimeout(updateBotStatus, 800);
}

async function stopBot() {
  const btn = document.getElementById('btn-stop-bot');
  if (btn) { btn.disabled = true; btn.textContent = 'Stopping...'; }
  try {
    await fetch('/api/bot/stop', { method: 'POST' });
  } catch (e) {}
  setTimeout(updateBotStatus, 800);
}

// ── Bot status polling ────────────────────────
async function updateBotStatus() {
  try {
    const data    = await fetch('/api/bot/status').then(r => r.json());
    const running = data.running;

    // Dot indicators
    ['bot-status-dot', 'bot-dot'].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.className = `w-2 h-2 rounded-full ${running ? 'bg-green-400 animate-pulse' : 'bg-red-500'}`;
    });

    // Text labels
    ['bot-status-text', 'bot-label'].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        el.textContent = running ? 'Running' : 'Stopped';
        el.className   = `text-xs font-medium ${running ? 'text-green-400' : 'text-red-400'}`;
      }
    });

    // Start / Stop buttons
    const startBtn = document.getElementById('btn-start-bot');
    const stopBtn  = document.getElementById('btn-stop-bot');
    if (startBtn) {
      startBtn.disabled     = running;
      startBtn.textContent  = 'Start Bot';
      startBtn.className    = `py-1.5 rounded-lg text-white text-xs font-semibold transition ${
        running ? 'bg-green-800 opacity-40 cursor-not-allowed' : 'bg-green-600 hover:bg-green-500 cursor-pointer'
      }`;
    }
    if (stopBtn) {
      stopBtn.disabled    = !running;
      stopBtn.textContent = 'Stop Bot';
      stopBtn.className   = `py-1.5 rounded-lg text-white text-xs font-semibold transition ${
        !running ? 'bg-red-900 opacity-40 cursor-not-allowed' : 'bg-red-600 hover:bg-red-500 cursor-pointer'
      }`;
    }
  } catch {}
}

// Sync coin button active state with currentCoin on load
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.coin-btn').forEach(b =>
    b.classList.toggle('active', b.dataset.coin === currentCoin)
  );
});

// Expose on window so page-specific scripts can override it
window.updateBotStatus = updateBotStatus;

// Poll bot status every 5 seconds (closure ensures override is respected)
setInterval(() => window.updateBotStatus(), 5000);
updateBotStatus();

// ── Trading mode badge ────────────────────────
fetch('/api/health').then(r => r.json()).then(d => {
  const badge = document.getElementById('mode-badge');
  if (!badge) return;
  const mode = d.trading_mode || 'paper';
  badge.textContent = mode.toUpperCase();
  badge.className = mode === 'live'
    ? 'text-xs px-2 py-0.5 rounded border border-red-500/60 text-red-400 font-bold'
    : 'text-xs px-2 py-0.5 rounded border border-yellow-600/50 text-yellow-500 font-semibold';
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
