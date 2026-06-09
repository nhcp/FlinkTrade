// ── Chart setup ───────────────────────────────
let chart, candleSeries, volumeSeries;

function initChart() {
  const container = document.getElementById('chart');

  // Use requestAnimationFrame so layout is fully painted before we measure width
  requestAnimationFrame(() => {
    const w = container.offsetWidth || container.parentElement?.offsetWidth || 900;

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

    // Load chart data after chart is created
    loadChart();
  });
}

async function loadChart() {
  if (!candleSeries) return;
  try {
    const data = await fetch(`/api/candles?symbol=${currentCoin}&interval=${currentTimeframe}`).then(r => r.json());
    if (!data || data.error || !data.length) return;

    candleSeries.setData(data.map(c => ({
      time: c.time, open: c.open, high: c.high, low: c.low, close: c.close,
    })));

    volumeSeries.setData(data.map(c => ({
      time:  c.time,
      value: c.volume,
      color: c.close >= c.open ? 'rgba(34,197,94,0.4)' : 'rgba(239,68,68,0.4)',
    })));

    chart.timeScale().fitContent();
  } catch (e) {
    console.error('Chart load error:', e);
  }
}

// ── Portfolio ─────────────────────────────────
async function loadPortfolio() {
  try {
    const p = await fetch('/api/portfolio').then(r => r.json());

    document.getElementById('stat-balance').textContent = fmtPrice(p.balance);

    const pnlEl = document.getElementById('stat-pnl');
    pnlEl.textContent = (p.total_pnl >= 0 ? '+' : '') + fmtPrice(p.total_pnl);
    pnlEl.className   = 'stat-value ' + (p.total_pnl >= 0 ? 'text-green-400' : 'text-red-400');

    document.getElementById('stat-pnl-pct').textContent      = fmtPct(p.total_pnl_pct);
    document.getElementById('stat-trades').textContent       = p.total_trades + ' trades';
    document.getElementById('stat-winrate').textContent      = p.win_rate + '%';
    document.getElementById('stat-wins-losses').textContent  = p.wins + ' W / ' + p.losses + ' L';

    // Open position panel
    if (p.open_position) {
      const pos = p.open_position;
      document.getElementById('position-none').classList.add('hidden');
      document.getElementById('position-open').classList.remove('hidden');
      document.getElementById('pos-symbol').textContent = pos.symbol;
      const sideEl = document.getElementById('pos-side');
      sideEl.textContent  = pos.side;
      sideEl.className    = 'font-bold ' + (pos.side === 'BUY' ? 'text-green-400' : 'text-red-400');
      document.getElementById('pos-entry').textContent = fmtPrice(pos.entry_price);
      document.getElementById('pos-sl').textContent    = fmtPrice(pos.stop_loss);
      document.getElementById('pos-tp').textContent    = fmtPrice(pos.take_profit);
      const upnlEl = document.getElementById('pos-upnl');
      upnlEl.textContent = fmtPrice(p.unrealised_pnl);
      upnlEl.className   = 'font-bold ' + (p.unrealised_pnl >= 0 ? 'text-green-400' : 'text-red-400');
    } else {
      document.getElementById('position-none').classList.remove('hidden');
      document.getElementById('position-open').classList.add('hidden');
    }
  } catch (e) {}
}

// ── Signal ────────────────────────────────────
async function loadSignal() {
  try {
    const s = await fetch(`/api/signal?symbol=${currentCoin}&interval=${currentTimeframe}`).then(r => r.json());

    const badge = document.getElementById('signal-badge');
    badge.textContent  = s.signal;
    badge.className    = 'text-xl font-black px-5 py-2.5 rounded-xl ' +
      (s.signal === 'BUY' ? 'buy-badge' : s.signal === 'SELL' ? 'sell-badge' : 'hold-badge');

    document.getElementById('signal-strength').textContent  = s.strength;
    document.getElementById('signal-rsi').textContent       = s.rsi;
    document.getElementById('signal-pattern').textContent   = (s.pattern || 'none').replace(/_/g, ' ');

    const reasonsList = document.getElementById('signal-reasons');
    reasonsList.innerHTML = (s.reasons || []).map(r =>
      `<li class="flex items-center gap-2"><span class="text-green-400">→</span>${r}</li>`
    ).join('');

    document.getElementById('signal-support').textContent    = s.support    ? fmtPrice(s.support)    : '—';
    document.getElementById('signal-resistance').textContent = s.resistance ? fmtPrice(s.resistance) : '—';

    const structEl = document.getElementById('signal-structure');
    structEl.textContent = s.structure || 'sideways';
    structEl.className   = 'font-semibold ' +
      (s.structure === 'uptrend' ? 'text-green-400' : s.structure === 'downtrend' ? 'text-red-400' : 'text-yellow-400');

    // Auto-fill price in manual trade input
    const priceInput = document.getElementById('trade-price');
    if (priceInput && !priceInput.dataset.userEdited && s.price) {
      priceInput.value = parseFloat(s.price).toFixed(2);
    }
  } catch (e) {}
}

// ── 24h stats ─────────────────────────────────
async function loadStats() {
  try {
    const s = await fetch(`/api/stats/${currentCoin}`).then(r => r.json());
    if (!s) return;

    document.getElementById('live-price').textContent = fmtPrice(s.price);

    const changeEl = document.getElementById('live-change');
    changeEl.textContent = fmtPct(s.change_pct);
    changeEl.className   = 'ml-2 text-sm font-medium px-2 py-0.5 rounded ' +
      (s.change_pct >= 0 ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400');

    document.getElementById('price-high').textContent = fmtPrice(s.high_24h);
    document.getElementById('price-low').textContent  = fmtPrice(s.low_24h);
    document.getElementById('price-vol').textContent  = parseFloat(s.volume_24h).toLocaleString(undefined, { maximumFractionDigits: 0 });
  } catch (e) {}
}

// ── Fear & Greed ──────────────────────────────
async function loadFearGreed() {
  try {
    const fg = await fetch('/api/fear-greed').then(r => r.json());
    document.getElementById('stat-fg-value').textContent = fg.value;
    document.getElementById('stat-fg-label').textContent = fg.label;
  } catch (e) {}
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
  } catch (e) {}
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
// Load all data immediately — chart loads inside requestAnimationFrame separately
loadStats();
loadSignal();
loadPortfolio();
loadRecentTrades();
loadFearGreed();
loadNews();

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
