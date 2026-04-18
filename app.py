import time
import threading
import webbrowser

import requests
from flask import Flask, jsonify, Response

app = Flask(__name__)

CURRENCIES = ['USD', 'EUR', 'GBP', 'CAD', 'NGN']
FALLBACK = {'USD': 1.0, 'EUR': 0.92, 'GBP': 0.79, 'CAD': 1.36, 'NGN': 1610.0}
CACHE_TTL = 1800  # refresh rates every 30 minutes

_cache: dict = {'rates': None, 'live': False, 'ts': 0.0}


def get_rates() -> tuple[dict, bool]:
    now = time.time()
    if _cache['rates'] and (now - _cache['ts']) < CACHE_TTL:
        return _cache['rates'], _cache['live']
    try:
        resp = requests.get('https://open.er-api.com/v6/latest/USD', timeout=6)
        resp.raise_for_status()
        data = resp.json()
        if data.get('result') == 'success' and 'rates' in data:
            r = data['rates']
            rates = {c: float(r[c]) for c in CURRENCIES if c in r}
            rates['USD'] = 1.0
            if len(rates) == len(CURRENCIES):
                _cache.update({'rates': rates, 'live': True, 'ts': now})
                return rates, True
    except Exception:
        pass
    fallback = dict(FALLBACK)
    _cache.update({'rates': fallback, 'live': False, 'ts': now})
    return fallback, False


@app.route('/')
def index():
    return Response(HTML, mimetype='text/html')


@app.route('/api/rates')
def api_rates():
    rates, live = get_rates()
    return jsonify({'rates': rates, 'live': live})


HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Currency Converter</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
  <style>
    *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

    :root {
      --primary: #6366f1;
      --primary-soft: #eef2ff;
      --success: #10b981;
      --warning: #f59e0b;
      --text-1: #0f172a;
      --text-2: #475569;
      --text-3: #94a3b8;
      --border: #e2e8f0;
      --card: #ffffff;
      --result-bg: #f8fafc;
    }

    body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
      background: #f1f5f9;
      background-image:
        radial-gradient(circle at 20% 20%, rgba(99,102,241,.07) 0%, transparent 50%),
        radial-gradient(circle at 80% 80%, rgba(6,182,212,.07) 0%, transparent 50%);
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 24px;
    }

    .card {
      background: var(--card);
      border-radius: 28px;
      box-shadow:
        0 1px 2px rgba(0,0,0,.04),
        0 4px 12px rgba(0,0,0,.06),
        0 20px 48px rgba(0,0,0,.10);
      padding: 40px;
      width: 100%;
      max-width: 460px;
      position: relative;
      overflow: hidden;
    }

    .card-accent {
      position: absolute;
      top: 0; left: 0; right: 0;
      height: 3px;
      background: linear-gradient(90deg, #6366f1 0%, #8b5cf6 45%, #06b6d4 100%);
    }

    .header { margin-bottom: 30px; }

    .header h1 {
      font-size: 21px;
      font-weight: 700;
      color: var(--text-1);
      letter-spacing: -.4px;
      margin-bottom: 3px;
    }

    .header p { font-size: 13px; color: var(--text-3); }

    .field { margin-bottom: 20px; }

    .field label,
    .currency-field label {
      display: block;
      font-size: 10.5px;
      font-weight: 700;
      color: var(--text-3);
      text-transform: uppercase;
      letter-spacing: .09em;
      margin-bottom: 8px;
    }

    .amount-input {
      width: 100%;
      padding: 14px 18px;
      font-size: 30px;
      font-weight: 800;
      color: var(--text-1);
      border: 2px solid var(--border);
      border-radius: 14px;
      outline: none;
      transition: border-color .15s, box-shadow .15s;
      font-family: 'Inter', sans-serif;
      letter-spacing: -.04em;
      -moz-appearance: textfield;
    }

    .amount-input::-webkit-outer-spin-button,
    .amount-input::-webkit-inner-spin-button { -webkit-appearance: none; }

    .amount-input::placeholder { color: #d1d5db; font-weight: 500; }

    .amount-input:focus {
      border-color: var(--primary);
      box-shadow: 0 0 0 4px rgba(99,102,241,.10);
    }

    .currency-row {
      display: flex;
      align-items: flex-end;
      gap: 10px;
      margin-bottom: 28px;
    }

    .currency-field { flex: 1; min-width: 0; }

    .select-wrap { position: relative; }

    .select-wrap::after {
      content: '';
      position: absolute;
      right: 13px; top: 50%;
      transform: translateY(-50%);
      width: 0; height: 0;
      border-left: 4px solid transparent;
      border-right: 4px solid transparent;
      border-top: 5px solid var(--text-2);
      pointer-events: none;
    }

    select {
      width: 100%;
      padding: 13px 36px 13px 13px;
      font-size: 15px;
      font-weight: 600;
      color: var(--text-1);
      border: 2px solid var(--border);
      border-radius: 12px;
      outline: none;
      appearance: none;
      -webkit-appearance: none;
      background: white;
      cursor: pointer;
      transition: border-color .15s, box-shadow .15s;
      font-family: 'Inter', sans-serif;
    }

    select:focus {
      border-color: var(--primary);
      box-shadow: 0 0 0 4px rgba(99,102,241,.10);
    }

    .swap-btn {
      flex-shrink: 0;
      width: 44px; height: 44px;
      border-radius: 12px;
      border: 2px solid var(--border);
      background: white;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-2);
      transition: border-color .15s, background .15s, color .15s;
      margin-bottom: 1px;
    }

    .swap-btn:hover {
      border-color: var(--primary);
      background: var(--primary-soft);
      color: var(--primary);
    }

    .swap-btn:active { transform: scale(.9); }

    .swap-btn svg {
      width: 18px; height: 18px;
      transition: transform .3s cubic-bezier(.34,1.56,.64,1);
    }

    .swap-btn.spin svg { transform: rotate(180deg); }

    .result-box {
      background: var(--result-bg);
      border-radius: 18px;
      padding: 26px 24px 22px;
      margin-bottom: 18px;
      text-align: center;
      border: 1.5px solid transparent;
      transition: border-color .2s;
    }

    .result-box.flash { border-color: rgba(99,102,241,.18); }

    .result-from {
      font-size: 13px;
      color: var(--text-3);
      font-weight: 500;
      margin-bottom: 8px;
      min-height: 18px;
    }

    .result-value {
      font-size: 54px;
      font-weight: 900;
      color: var(--text-1);
      line-height: 1;
      letter-spacing: -.04em;
      transition: font-size .1s ease;
      margin-bottom: 5px;
    }

    .result-code {
      font-size: 17px;
      font-weight: 600;
      color: var(--text-2);
      letter-spacing: .02em;
    }

    .footer {
      display: flex;
      align-items: center;
      justify-content: space-between;
      min-height: 20px;
    }

    .unit-rate { font-size: 13px; color: var(--text-3); font-weight: 500; }

    .status { display: flex; align-items: center; gap: 6px; }

    .dot {
      width: 7px; height: 7px;
      border-radius: 50%;
      flex-shrink: 0;
      transition: background .3s, box-shadow .3s;
    }

    .dot.live    { background: var(--success); box-shadow: 0 0 0 3px rgba(16,185,129,.18); }
    .dot.estimated { background: var(--warning); box-shadow: 0 0 0 3px rgba(245,158,11,.18); }
    .dot.fetching  { background: var(--text-3); animation: pulse 1.2s ease-in-out infinite; }

    @keyframes pulse { 0%,100% { opacity:1; } 50% { opacity:.3; } }

    .status-label { font-size: 12px; font-weight: 600; transition: color .3s; }
    .status-label.live      { color: var(--success); }
    .status-label.estimated { color: var(--warning); }
    .status-label.fetching  { color: var(--text-3); }
  </style>
</head>
<body>
  <div class="card">
    <div class="card-accent"></div>
    <div class="header">
      <h1>Currency Converter</h1>
      <p>Real-time exchange rates</p>
    </div>

    <div class="field">
      <label for="amount">Amount</label>
      <input type="number" id="amount" class="amount-input" placeholder="0" value="1" min="0" step="any">
    </div>

    <div class="currency-row">
      <div class="currency-field">
        <label for="from">From</label>
        <div class="select-wrap">
          <select id="from">
            <option value="USD">USD &mdash; US Dollar</option>
            <option value="EUR">EUR &mdash; Euro</option>
            <option value="GBP">GBP &mdash; British Pound</option>
            <option value="CAD">CAD &mdash; Canadian Dollar</option>
            <option value="NGN">NGN &mdash; Nigerian Naira</option>
          </select>
        </div>
      </div>

      <button class="swap-btn" id="swap" title="Swap currencies" aria-label="Swap currencies">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"
             stroke-linecap="round" stroke-linejoin="round">
          <path d="M7 16V4M7 4L3 8M7 4l4 4"/>
          <path d="M17 8v12m0 0-4-4m4 4 4-4"/>
        </svg>
      </button>

      <div class="currency-field">
        <label for="to">To</label>
        <div class="select-wrap">
          <select id="to">
            <option value="USD">USD &mdash; US Dollar</option>
            <option value="EUR">EUR &mdash; Euro</option>
            <option value="GBP">GBP &mdash; British Pound</option>
            <option value="CAD">CAD &mdash; Canadian Dollar</option>
            <option value="NGN">NGN &mdash; Nigerian Naira</option>
          </select>
        </div>
      </div>
    </div>

    <div class="result-box" id="result-box">
      <div class="result-from" id="result-from"></div>
      <div class="result-value" id="result-value">&mdash;</div>
      <div class="result-code" id="result-code">EUR</div>
    </div>

    <div class="footer">
      <span class="unit-rate" id="unit-rate"></span>
      <div class="status">
        <div class="dot fetching" id="dot"></div>
        <span class="status-label fetching" id="status-label">Fetching&hellip;</span>
      </div>
    </div>
  </div>

  <script>
    let rates = {USD:1, EUR:0.92, GBP:0.79, CAD:1.36, NGN:1610};

    const el = id => document.getElementById(id);

    function fmt(n) {
      if (!isFinite(n) || isNaN(n)) return '\u2014';
      if (n === 0) return '0.00';
      const abs = Math.abs(n);
      if (abs >= 100) return n.toLocaleString('en-US', {minimumFractionDigits:2, maximumFractionDigits:2});
      if (abs >= 1)   return n.toLocaleString('en-US', {minimumFractionDigits:2, maximumFractionDigits:4});
                      return n.toLocaleString('en-US', {minimumFractionDigits:4, maximumFractionDigits:6});
    }

    function scaleFontSize(text) {
      const digits = text.replace(/[^0-9]/g, '').length;
      const rv = el('result-value');
      if      (digits >= 12) rv.style.fontSize = '28px';
      else if (digits >= 10) rv.style.fontSize = '34px';
      else if (digits >= 8)  rv.style.fontSize = '42px';
      else                   rv.style.fontSize = '';
    }

    function convert() {
      const raw  = parseFloat(el('amount').value);
      const from = el('from').value;
      const to   = el('to').value;

      if (isNaN(raw) || raw < 0) {
        el('result-from').textContent = '';
        el('result-value').innerHTML  = '&mdash;';
        el('result-code').textContent = to;
        el('unit-rate').textContent   = '';
        return;
      }

      const rate       = rates[to] / rates[from];
      const resultText = fmt(raw * rate);

      el('result-from').textContent = fmt(raw) + ' ' + from + ' =';
      el('result-value').textContent = resultText;
      el('result-code').textContent  = to;
      scaleFontSize(resultText);
      el('unit-rate').textContent = '1 ' + from + ' = ' + fmt(rate) + ' ' + to;

      const box = el('result-box');
      box.classList.add('flash');
      clearTimeout(box._t);
      box._t = setTimeout(() => box.classList.remove('flash'), 500);
    }

    function setStatus(state) {
      const dot   = el('dot');
      const label = el('status-label');
      dot.className   = 'dot '   + state;
      label.className = 'status-label ' + state;
      label.textContent = state === 'live' ? 'Live rate'
                        : state === 'estimated' ? 'Estimated rate'
                        : 'Fetching\u2026';
    }

    async function loadRates() {
      try {
        const res  = await fetch('/api/rates');
        if (!res.ok) throw new Error('HTTP ' + res.status);
        const data = await res.json();
        rates = data.rates;
        setStatus(data.live ? 'live' : 'estimated');
      } catch {
        setStatus('estimated');
      }
      convert();
    }

    el('from').value = 'USD';
    el('to').value   = 'EUR';

    el('amount').addEventListener('input',  convert);
    el('from').addEventListener('change', convert);
    el('to').addEventListener('change',   convert);

    el('swap').addEventListener('click', () => {
      const btn = el('swap');
      btn.classList.toggle('spin');
      const tmp      = el('from').value;
      el('from').value = el('to').value;
      el('to').value   = tmp;
      convert();
    });

    convert();
    loadRates();
  </script>
</body>
</html>"""


if __name__ == '__main__':
    threading.Timer(1.2, lambda: webbrowser.open('http://127.0.0.1:5000')).start()
    app.run(host='127.0.0.1', port=5000, debug=False)
