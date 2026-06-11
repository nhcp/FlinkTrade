console.log('[FlinkTrade] dashboard.js v8 loaded');
// ── Chart setup ───────────────────────────────
let chart, candleSeries, volumeSeries;

function initChart() {
  const container = document.getElementById('chart');
  console.log('[Chart] container:', container, 'size:', container?.offsetWidth, 'x', container?.offsetHeight);
  console.log('[Chart] LightweightCharts:', typeof LightweightCharts);
  console.log('[Chart] _INIT_CANDLES:', window._INIT_CANDLES ? window._INIT_CANDLES.length + ' candles' : 'NO DATA / empty');
  if (!container) return;

  requestAnimationFrame(() => {
    try {
      if (typeof LightweightCharts === 'undefined') {
        container.innerHTML = '<p class="text-gray-500 text-sm text-center py-20">Chart library unavailable — reload the page</p>';
        return;
      }
      const w = container.offsetWidth || container.parentElement?.offsetWidth || 900;
      console.log('[Chart] creating chart w=' + w);

      chart = LightweightCharts.createChart(container, {
        layout:     { background: { color: '#111827' }, textColor: '#9ca3af' },
        grid:       { vertLines: { color: '#1f2937' }, horzLines: { color: '#1f2937' } },
        crosshair:  { mode: LightweightCharts.CrosshairMode.Normal },
        rightPriceScale: { borderColor: '#1f2937' },
        timeScale:  { borderColor: '#1f2937', timeVisible: true, secondsVisible: false },
        width:  w,
        height: 400,
      });

      window.addEventListener('resize', () => {
        const newW = container.offsetWidth || 900;
        if (chart) chart.applyOptions({ width: newW });
      });

      candleSeries = chart.addCandlestickSeries({
        upColor:         '#22c55e',
        downColor:       '#ef4444',
        borderUpColor:   '#22c55e',
        borderDownColor: '#ef4444',
        wickUpColor:     '#22c55e',
        wickDownColor:   '#ef4444',
      });

      volumeSeries = chart.addHistogramSeries({
        priceFormat:  { type: 'volume' },
        priceScaleId: 'vol',
        scaleMargins: { top: 0.85, bottom: 0 },
      });

      chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.85, bottom: 0 } });

      console.log('[Chart] series added, calling loadChart');
      loadChart();
    } catch (e) {
      console.error('[Chart] init failed:', e);
      container.innerHTML = '<p class="text-gray-500 text-sm text-center py-20">Chart unavailable</p>';
    }
  });
}

async function loadChart() {
  console.log('[Chart] loadChart called, candleSeries:', !!candleSeries, 'tf:', currentTimeframe);
  if (!candleSeries) return;
  try {
    let data;
    // Use server-embedded candles on first 5m load to avoid an extra authenticated request
    if (window._INIT_CANDLES && window._INIT_CANDLES.length && currentTimeframe === '5m') {
      console.log('[Chart] using _INIT_CANDLES:', window._INIT_CANDLES.length);
      data = window._INIT_CANDLES;
      window._INIT_CANDLES = null;
    } else {
      console.log('[Chart] fetching /api/candles symbol=' + currentCoin + ' interval=' + currentTimeframe);
      const res = await fetch(`/api/candles?symbol=${currentCoin}&interval=${currentTimeframe}`);
      console.log('[Chart] fetch status:', res.status);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      data = await res.json();
      console.log('[Chart] fetched candles:', Array.isArray(data) ? data.length : data);
    }
    if (!data || data.error || !data.length) {
      console.warn('[Chart] no data or error:', data);
      return;
    }
    console.log('[Chart] calling setData with', data.length, 'candles, first:', data[0], 'last:', data[data.length-1]);

    candleSeries.setData(data.map(c => ({
      time: c.time, open: c.open, high: c.high, low: c.low, close: c.close,
    })));

    volumeSeries.setData(data.map(c => ({
      time:  c.time,
      value: c.volume,
      color: c.close >= c.open ? 'rgba(34,197,94,0.4)' : 'rgba(239,68,68,0.4)',
    })));

    chart.timeScale().fitContent();
    console.log('[Chart] done — chart rendered');
  } catch (e) {
    console.error('[Chart] load failed:', e);
  }
}

// ── Portfolio ─────────────────────────────────
async function loadPortfolio() {
  try {
    const res = await fetch('/api/portfolio');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const p = await res.json();
    if (p.error) throw new Error(p.error);

    document.getElementById('stat-balance').textContent = fmtPrice(p.balance);

    const pnlEl = document.getElementById('stat-pnl');
    pnlEl.textContent = (p.total_pnl >= 0 ? '+' : '') + fmtPrice(p.total_pnl);
    pnlEl.className   = 'stat-value ' + (p.total_pnl >= 0 ? 'text-green-400' : 'text-red-400');

    document.getElementById('stat-pnl-pct').textContent      = fmtPct(p.total_pnl_pct);
    document.getElementById('stat-trades').textContent       = (p.total_trades || 0) + ' trades';
    document.getElementById('stat-winrate').textContent      = (p.win_rate || 0) + '%';
    document.getElementById('stat-wins-losses').textContent  = (p.wins || 0) + ' W / ' + (p.losses || 0) + ' L';

    // Open position panel
    if (p.open_position) {
      const pos = p.open_position;
      document.getElementById('position-none').classList.add('hidden');
      document.getElementById('position-open').classList.remove('hidden');
      document.getElementById('pos-symbol').textContent = pos.symbol.replace('PI_', '').replace('USD', '/USD');

      // LONG / SHORT labels instead of BUY / SELL
      const sideEl = document.getElementById('pos-side');
      const dir    = pos.side === 'BUY' ? 'LONG' : 'SHORT';
      sideEl.textContent = dir;
      sideEl.className   = 'font-black text-base tracking-wide ' +
        (pos.side === 'BUY' ? 'text-green-400' : 'text-red-400');

      // Version A / B label
      const verEl = document.getElementById('pos-version');
      if (verEl) verEl.textContent = pos.version ? 'Version ' + pos.version : 'Legacy';

      document.getElementById('pos-entry').textContent = fmtPrice(pos.entry_price);
      document.getElementById('pos-sl').textContent    = fmtPrice(pos.stop_loss);
      document.getElementById('pos-tp').textContent    = fmtPrice(pos.take_profit);

      const upnlEl = document.getElementById('pos-upnl');
      upnlEl.textContent = (p.unrealised_pnl >= 0 ? '+' : '') + fmtPrice(p.unrealised_pnl);
      upnlEl.className   = 'font-bold ' + (p.unrealised_pnl >= 0 ? 'text-green-400' : 'text-red-400');

      // Trailing stop badge
      const trailBadge = document.getElementById('pos-trail-badge');
      if (trailBadge) {
        if (pos.trail_active) trailBadge.classList.remove('hidden');
        else trailBadge.classList.add('hidden');
      }

      // Start countdown timer
      startCountdown(pos.entry_time);
    } else {
      document.getElementById('position-none').classList.remove('hidden');
      document.getElementById('position-open').classList.add('hidden');
      const trailBadge = document.getElementById('pos-trail-badge');
      if (trailBadge) trailBadge.classList.add('hidden');
      stopCountdown();
    }

    // Risk status (inline in portfolio response)
    if (p.risk) renderRiskStatus(p.risk);

  } catch (e) {
    console.error('[Portfolio] load failed:', e);
    const balEl = document.getElementById('stat-balance');
    if (balEl) balEl.textContent = 'ERR:' + (e.message || 'fail').slice(0, 20);
  }
}

// ── Trade countdown timer ─────────────────────
let _countdownInterval = null;

function startCountdown(entryTimeStr) {
  stopCountdown();
  const maxHours  = 6;
  const entryMs   = new Date(entryTimeStr).getTime();
  const expiresMs = entryMs + maxHours * 3600 * 1000;

  function tick() {
    const remaining = expiresMs - Date.now();
    const el = document.getElementById('pos-countdown');
    if (!el) return;
    if (remaining <= 0) {
      el.textContent  = 'Closing soon';
      el.className    = 'font-semibold text-red-400 font-mono text-xs';
      return;
    }
    const totalSec = Math.floor(remaining / 1000);
    const h = Math.floor(totalSec / 3600);
    const m = Math.floor((totalSec % 3600) / 60);
    const s = totalSec % 60;
    el.textContent = `${h}h ${String(m).padStart(2,'0')}m ${String(s).padStart(2,'0')}s`;
    // Colour: yellow when < 2h, red when < 30 min
    if (remaining < 30 * 60 * 1000) {
      el.className = 'font-semibold text-red-400 font-mono text-xs';
    } else if (remaining < 2 * 3600 * 1000) {
      el.className = 'font-semibold text-orange-400 font-mono text-xs';
    } else {
      el.className = 'font-semibold text-yellow-400 font-mono text-xs';
    }
  }

  tick();
  _countdownInterval = setInterval(tick, 1000);
}

function stopCountdown() {
  if (_countdownInterval) { clearInterval(_countdownInterval); _countdownInterval = null; }
  const el = document.getElementById('pos-countdown');
  if (el) { el.textContent = '—'; el.className = 'font-semibold text-yellow-400 font-mono text-xs'; }
}

// ── Risk status renderer ──────────────────────
function renderRiskStatus(risk) {
  const allowed = risk.allowed;
  const badge   = document.getElementById('risk-allowed-badge');
  if (badge) {
    badge.textContent = allowed ? 'OK' : 'BLOCKED';
    badge.className   = 'text-xs px-2 py-0.5 rounded-full font-semibold ' +
      (allowed
        ? 'bg-green-500/20 border border-green-500/40 text-green-400'
        : 'bg-red-500/20  border border-red-500/40  text-red-400');
  }

  // Daily bar
  const dp = risk.daily_pnl || 0;
  const dl = Math.abs(risk.daily_limit || 1);
  const dailyUsed = Math.min(Math.abs(dp) / dl * 100, 100);
  const dpEl = document.getElementById('risk-daily-pnl');
  if (dpEl) {
    dpEl.textContent = (dp >= 0 ? '+$' : '-$') + Math.abs(dp).toFixed(2);
    dpEl.className   = 'font-semibold ' + (dp >= 0 ? 'text-green-400' : 'text-red-400');
  }
  const dBar = document.getElementById('risk-daily-bar');
  if (dBar) {
    dBar.style.width = dailyUsed + '%';
    dBar.className   = 'h-full rounded-full transition-all duration-500 ' +
      (dailyUsed > 80 ? 'bg-red-500' : dailyUsed > 50 ? 'bg-yellow-500' : 'bg-green-500');
  }
  const dlEl = document.getElementById('risk-daily-limit');
  if (dlEl) dlEl.textContent = 'Limit: $' + Math.abs(risk.daily_limit || 0).toFixed(0);

  // Weekly bar
  const wp = risk.weekly_pnl || 0;
  const wl = Math.abs(risk.weekly_limit || 1);
  const weeklyUsed = Math.min(Math.abs(wp) / wl * 100, 100);
  const wpEl = document.getElementById('risk-weekly-pnl');
  if (wpEl) {
    wpEl.textContent = (wp >= 0 ? '+$' : '-$') + Math.abs(wp).toFixed(2);
    wpEl.className   = 'font-semibold ' + (wp >= 0 ? 'text-green-400' : 'text-red-400');
  }
  const wBar = document.getElementById('risk-weekly-bar');
  if (wBar) {
    wBar.style.width = weeklyUsed + '%';
    wBar.className   = 'h-full rounded-full transition-all duration-500 ' +
      (weeklyUsed > 80 ? 'bg-red-500' : weeklyUsed > 50 ? 'bg-yellow-500' : 'bg-blue-500');
  }
  const wlEl = document.getElementById('risk-weekly-limit');
  if (wlEl) wlEl.textContent = 'Limit: $' + Math.abs(risk.weekly_limit || 0).toFixed(0);

  // Positions & drawdown
  const posEl = document.getElementById('risk-positions');
  if (posEl) posEl.textContent = (risk.open_positions || 0) + ' / ' + (risk.max_positions || 3);
  const ddEl = document.getElementById('risk-drawdown');
  if (ddEl) {
    ddEl.textContent = (risk.drawdown_pct || 0).toFixed(1) + '%';
    ddEl.className   = 'font-semibold ' + ((risk.drawdown_pct || 0) > 10 ? 'text-red-400' : 'text-white');
  }

  // Block message
  const blockEl = document.getElementById('risk-block-msg');
  if (blockEl) {
    if (!allowed && risk.block_reason) {
      blockEl.textContent = risk.block_reason;
      blockEl.classList.remove('hidden');
    } else {
      blockEl.classList.add('hidden');
    }
  }
}

// ── Combined Signal (Version A/B) ─────────────
async function loadSignal() {
  try {
    const s = await fetch(`/api/combined-signal?symbol=${currentCoin}`).then(r => r.json());

    // Main badge
    const badge = document.getElementById('signal-badge');
    badge.textContent = s.signal;
    badge.className   = 'text-xl font-black px-5 py-2.5 rounded-xl ' +
      (s.signal === 'BUY' ? 'buy-badge' : s.signal === 'SELL' ? 'sell-badge' : 'hold-badge');

    // Version badge (A / B / none)
    const verBadge = document.getElementById('signal-version-badge');
    if (s.version) {
      verBadge.textContent = 'Version ' + s.version;
      verBadge.classList.remove('hidden');
      verBadge.className = 'text-xs px-2 py-0.5 rounded-full font-semibold ' +
        (s.version === 'A'
          ? 'bg-purple-500/20 border border-purple-500/40 text-purple-300'
          : 'bg-cyan-500/20 border border-cyan-500/40 text-cyan-300');
    } else {
      verBadge.classList.add('hidden');
    }

    // Signal reason
    const reasonEl = document.getElementById('signal-reason');
    if (reasonEl) reasonEl.textContent = s.reason || '—';

    // Rules reasons list (from rules engine)
    const rules = s.rules || {};
    const reasonsList = document.getElementById('signal-reasons');
    const reasons = rules.reasons || s.reasons || [];
    reasonsList.innerHTML = reasons.map(r =>
      `<li class="flex items-start gap-2 text-xs"><span class="text-green-400 flex-shrink-0 mt-0.5">→</span>${r}</li>`
    ).join('');

    // Version A row
    const verA    = s.version_a || {};
    const aBadge  = document.getElementById('ver-a-badge');
    const aReason = document.getElementById('ver-a-reason');
    if (aBadge) {
      const aSignal = verA.signal || 'HOLD';
      aBadge.textContent = aSignal;
      aBadge.className   = 'text-xs px-1.5 py-0.5 rounded font-semibold ' +
        (aSignal === 'BUY' ? 'bg-green-600/40 text-green-300' :
         aSignal === 'SELL' ? 'bg-red-600/40 text-red-300' : 'bg-gray-700 text-gray-400');
    }
    if (aReason) aReason.textContent = verA.reason || '—';

    // Version B row
    const verB    = s.version_b || {};
    const bBadge  = document.getElementById('ver-b-badge');
    const bReason = document.getElementById('ver-b-reason');
    if (bBadge) {
      const bSignal = verB.signal || 'HOLD';
      bBadge.textContent = bSignal;
      bBadge.className   = 'text-xs px-1.5 py-0.5 rounded font-semibold ' +
        (bSignal === 'BUY' ? 'bg-green-600/40 text-green-300' :
         bSignal === 'SELL' ? 'bg-red-600/40 text-red-300' : 'bg-gray-700 text-gray-400');
    }
    if (bReason) bReason.textContent = verB.reason || '—';

    // ML quick status
    const ml = s.ml || {};
    const mlLabel = document.getElementById('ml-signal-label');
    const mlConf  = document.getElementById('ml-conf-label');
    if (mlLabel) {
      mlLabel.textContent = ml.signal || '—';
      mlLabel.className   = 'font-semibold ' +
        (ml.signal === 'BUY' ? 'text-green-400' : ml.signal === 'SELL' ? 'text-red-400' : 'text-gray-400');
    }
    if (mlConf && ml.confidence != null) {
      mlConf.textContent = '(' + (ml.confidence * 100).toFixed(0) + '%)';
    }

    // Rules quick status
    const rulesLabel = document.getElementById('rules-signal-label');
    if (rulesLabel) {
      rulesLabel.textContent = rules.signal || '—';
      rulesLabel.className   = 'font-semibold ' +
        (rules.signal === 'BUY' ? 'text-green-400' : rules.signal === 'SELL' ? 'text-red-400' : 'text-gray-400');
    }

    // RSI from rules
    const rsiEl = document.getElementById('signal-rsi');
    if (rsiEl && rules.rsi != null) rsiEl.textContent = parseFloat(rules.rsi).toFixed(1);

  } catch (e) { console.error('[Signal] load failed:', e); }
}

// ── 24h stats ─────────────────────────────────
async function loadStats() {
  try {
    const res = await fetch(`/api/stats/${currentCoin}`);
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const s = await res.json();
    if (!s || s.error) throw new Error(s?.error || 'No data');

    document.getElementById('live-price').textContent = fmtPrice(s.price);

    const changeEl = document.getElementById('live-change');
    changeEl.textContent = fmtPct(s.change_pct);
    changeEl.className   = 'ml-2 text-sm font-medium px-2 py-0.5 rounded ' +
      (s.change_pct >= 0 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400');

    document.getElementById('price-high').textContent = fmtPrice(s.high_24h);
    document.getElementById('price-low').textContent  = fmtPrice(s.low_24h);
    document.getElementById('price-vol').textContent  = parseFloat(s.volume_24h).toLocaleString(undefined, { maximumFractionDigits: 0 });

    // Auto-fill trade price if user hasn't typed in it
    const priceInput = document.getElementById('trade-price');
    if (priceInput && !priceInput.dataset.userEdited && s.price) {
      priceInput.value = parseFloat(s.price).toFixed(2);
    }
  } catch (e) {
    console.error('[Stats] load failed:', e);
    const priceEl = document.getElementById('live-price');
    if (priceEl) priceEl.textContent = 'ERR:' + (e.message || 'fail').slice(0, 20);
  }
}

// ── Fear & Greed ──────────────────────────────
async function loadFearGreed() {
  try {
    const res = await fetch('/api/fear-greed');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const fg = await res.json();
    if (!fg || fg.error) throw new Error(fg?.error || 'No data');
    document.getElementById('stat-fg-value').textContent = fg.value;
    document.getElementById('stat-fg-label').textContent = fg.label;
  } catch (e) {
    console.error('[FearGreed] load failed:', e);
    document.getElementById('stat-fg-value').textContent = 'N/A';
    document.getElementById('stat-fg-label').textContent = 'Unavailable';
  }
}

// ── News feed ─────────────────────────────────
async function loadNews() {
  const el = document.getElementById('news-feed');
  if (!el) return;
  try {
    const news = await fetch('/api/news').then(r => r.json());
    if (!news.length) {
      el.innerHTML = '<p class="text-gray-600 text-sm text-center py-3">No news available</p>';
      return;
    }
    el.innerHTML = news.map(item => {
      const date = item.date ? new Date(item.date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' }) : '';
      return `<div class="news-item">
        <a href="${item.link}" target="_blank" rel="noopener noreferrer">
          <p class="news-title">${item.title}</p>
          ${item.summary ? `<p class="text-xs text-gray-500 mt-1">${item.summary}</p>` : ''}
          <p class="news-meta">${date}</p>
        </a>
      </div>`;
    }).join('');
  } catch (e) {
    el.innerHTML = '<p class="text-gray-600 text-sm text-center py-3">Failed to load news</p>';
  }
}

// ── Recent trades ─────────────────────────────
async function loadRecentTrades() {
  try {
    const trades = await fetch('/api/trades?limit=5').then(r => r.json());
    const el = document.getElementById('recent-trades');
    if (!trades.length) {
      el.innerHTML = '<p class="text-gray-600 text-xs text-center py-3">No trades yet</p>';
      return;
    }
    el.innerHTML = trades.map(t => {
      const c  = t.pnl >= 0 ? 'text-green-400' : 'text-red-400';
      const sc = t.side === 'BUY' ? 'text-green-400' : 'text-red-400';
      return `<div class="flex items-center justify-between py-1.5 border-b border-gray-800 last:border-0">
        <div class="flex items-center gap-2">
          <span class="font-bold text-xs ${sc}">${t.side}</span>
          <span class="text-gray-300 text-xs">${t.symbol.replace('USDT','')}</span>
        </div>
        <span class="font-semibold text-xs ${c}">${t.pnl >= 0 ? '+' : ''}$${t.pnl.toFixed(2)}</span>
      </div>`;
    }).join('');
  } catch (e) {
    console.error('[Trades] load failed:', e);
  }
}

// ── Manual trade ──────────────────────────────
async function placeManualTrade(side) {
  const price    = parseFloat(document.getElementById('trade-price').value);
  const feedback = document.getElementById('trade-feedback');
  if (!price) { feedback.textContent = 'Enter a price first'; return; }

  try {
    const result = await fetch('/api/trade/open', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symbol: currentCoin, side, price }),
    }).then(r => r.json());

    feedback.textContent = result.status === 'ok'
      ? `${side} opened at ${fmtPrice(price)}`
      : (result.message || 'Error');
    feedback.className = `text-xs text-center mt-1 ${result.status === 'ok' ? 'text-green-400' : 'text-red-400'}`;
    loadPortfolio();
  } catch (e) {
    feedback.textContent = 'Request failed';
    feedback.className   = 'text-xs text-center mt-1 text-red-400';
  }
}

async function closePosition() {
  try {
    const stats = await fetch(`/api/stats/${currentCoin}`).then(r => r.json());
    const closePrice = stats ? stats.price : parseFloat(document.getElementById('trade-price').value) || 0;

    await fetch('/api/trade/close', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ symbol: currentCoin, price: closePrice }),
    });
    loadPortfolio();
    loadRecentTrades();
  } catch (e) {}
}

async function resetAccount() {
  if (!confirm('Reset paper account? All trades will be deleted.')) return;
  await fetch('/api/trade/reset', { method: 'POST' });
  loadPortfolio();
  loadRecentTrades();
}

// ── ML Model Info ─────────────────────────────
async function loadMLInfo() {
  try {
    const res = await fetch('/api/ml-info');
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const info = await res.json();

    const nameEl    = document.getElementById('ml-model-name');
    const accEl     = document.getElementById('ml-model-acc');
    const samplesEl = document.getElementById('ml-model-samples');
    const statusEl  = document.getElementById('ml-model-status');

    if (nameEl)    nameEl.textContent    = info.model_name || 'Not trained';
    if (accEl)     accEl.textContent     = info.accuracy   ? (info.accuracy * 100).toFixed(1) + '%' : '—';
    if (samplesEl) samplesEl.textContent = info.n_samples   ? info.n_samples.toLocaleString() + ' candles' : '—';
    if (statusEl) {
      statusEl.textContent = info.loaded ? 'Loaded' : 'Not loaded';
      statusEl.className   = 'font-semibold ' + (info.loaded ? 'text-green-400' : 'text-red-400');
    }
  } catch (e) {
    console.error('[MLInfo] load failed:', e);
    const statusEl = document.getElementById('ml-model-status');
    if (statusEl) { statusEl.textContent = 'Unavailable'; statusEl.className = 'font-semibold text-gray-500'; }
  }
}

// ── Coin / TF change hooks ────────────────────
function onCoinChange() { refreshAll(); }
function onTfChange()   { loadChart(); loadSignal(); }

// ── Full refresh ──────────────────────────────
async function refreshAll() {
  await Promise.all([
    loadChart(),
    loadStats(),
    loadSignal(),
    loadPortfolio(),
    loadRecentTrades(),
  ]);
  updateTimestamp();
}

// ── Init ──────────────────────────────────────
initChart();
loadStats();
loadSignal();
loadPortfolio();
loadRecentTrades();
loadFearGreed();
loadNews();
loadMLInfo();  // load once at init — model doesn't change unless bot is restarted

// Auto-refresh every 30 seconds
setInterval(() => {
  loadStats();
  loadSignal();
  loadPortfolio();
  loadRecentTrades();
  updateTimestamp();
}, 30000);

setInterval(loadFearGreed, 120000);
setInterval(loadNews, 300000); // News every 5 min

// Mark price input as user-edited if they type in it
document.getElementById('trade-price')?.addEventListener('input', function() {
  this.dataset.userEdited = '1';
});
