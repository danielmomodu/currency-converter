# Currency Converter Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a single-file Streamlit currency converter with live rates from open.er-api.com, fallback to hardcoded rates, and a swap button, saved as `converter.py`.

**Architecture:** Pure helper functions (`_fetch_rates`, `format_number`, `convert_amount`) sit at the top of `converter.py` with no Streamlit dependency — making them fully unit-testable. Streamlit UI code runs at module level below. A `@st.cache_data(ttl=1800)` wrapper caches the network call; `st.session_state` + an `on_click` callback implement the swap.

**Tech Stack:** Python 3.10+, Streamlit ≥ 1.28, requests, pytest

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `converter.py` | Create | All app logic and UI |
| `requirements.txt` | Create | Runtime + test dependencies |
| `tests/__init__.py` | Create | Makes `tests/` a package |
| `tests/test_converter.py` | Create | Unit tests for pure functions |

---

## Task 1: Project scaffolding

**Files:**
- Create: `requirements.txt`
- Create: `tests/__init__.py`

- [ ] **Step 1: Create requirements.txt**

```
streamlit>=1.28.0
requests>=2.31.0
pytest>=7.0.0
```

- [ ] **Step 2: Create tests/__init__.py**

Empty file — just needs to exist.

```python
```

- [ ] **Step 3: Verify Streamlit is available**

Run: `streamlit --version`
Expected: prints a version string (e.g., `Streamlit, version 1.x.x`)

If missing: `pip install streamlit requests pytest`

- [ ] **Step 4: Commit**

```bash
git add requirements.txt tests/__init__.py
git commit -m "chore: add requirements and test scaffold"
```

---

## Task 2: format_number — TDD

**Files:**
- Create: `converter.py` (pure function only for now)
- Create: `tests/test_converter.py` (format_number tests only)

- [ ] **Step 1: Create tests/test_converter.py with format_number tests**

```python
import sys
from unittest.mock import MagicMock

# Patch streamlit before importing converter so module-level st.* calls don't fail
_st = MagicMock()
_st.cache_data = lambda ttl=None: (lambda f: f)
_st.session_state = {}
sys.modules["streamlit"] = _st

from converter import format_number  # noqa: E402


class TestFormatNumber:
    def test_zero_returns_zero_point_zero_zero(self):
        assert format_number(0) == "0.00"

    def test_large_number_two_decimals_with_comma(self):
        assert format_number(1610.0) == "1,610.00"

    def test_large_number_with_cents(self):
        assert format_number(12345.67) == "12,345.67"

    def test_between_1_and_100_strips_trailing_zeros_to_min_2(self):
        assert format_number(1.36) == "1.36"

    def test_between_1_and_100_keeps_at_least_2_decimals(self):
        assert format_number(2.0) == "2.00"

    def test_between_1_and_100_keeps_significant_decimals(self):
        assert format_number(1.2345) == "1.2345"

    def test_less_than_1_four_decimal_minimum(self):
        assert format_number(0.92) == "0.9200"

    def test_less_than_1_keeps_at_least_4_decimals(self):
        assert format_number(0.1) == "0.1000"

    def test_very_small_up_to_6_decimals(self):
        assert format_number(0.000123) == "0.000123"
```

- [ ] **Step 2: Create converter.py with just the format_number stub**

```python
import requests
import streamlit as st

CURRENCIES = ["USD", "EUR", "GBP", "CAD", "NGN"]
CURRENCY_NAMES = {
    "USD": "US Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
    "CAD": "Canadian Dollar",
    "NGN": "Nigerian Naira",
}
FALLBACK: dict[str, float] = {
    "USD": 1.0, "EUR": 0.92, "GBP": 0.79, "CAD": 1.36, "NGN": 1610.0
}


def format_number(n: float) -> str:
    raise NotImplementedError
```

- [ ] **Step 3: Run tests to confirm failure**

Run: `pytest tests/test_converter.py::TestFormatNumber -v`
Expected: all 9 tests FAIL with `NotImplementedError`

- [ ] **Step 4: Implement format_number**

Replace the stub with:

```python
def format_number(n: float) -> str:
    if n == 0:
        return "0.00"
    abs_n = abs(n)
    if abs_n >= 100:
        return f"{n:,.2f}"
    if abs_n >= 1:
        integer, frac = f"{n:.4f}".split(".")
        frac = frac.rstrip("0").ljust(2, "0")
        return f"{integer}.{frac}"
    integer, frac = f"{n:.6f}".split(".")
    frac = frac.rstrip("0").ljust(4, "0")
    return f"{integer}.{frac}"
```

- [ ] **Step 5: Run tests to confirm all pass**

Run: `pytest tests/test_converter.py::TestFormatNumber -v`
Expected: 9 tests PASS

- [ ] **Step 6: Commit**

```bash
git add converter.py tests/test_converter.py
git commit -m "feat: add format_number with tests"
```

---

## Task 3: _fetch_rates — TDD

**Files:**
- Modify: `converter.py` (add `_fetch_rates`, `get_rates`)
- Modify: `tests/test_converter.py` (add `TestFetchRates`)

- [ ] **Step 1: Add TestFetchRates to tests/test_converter.py**

Append after `TestFormatNumber`:

```python
from unittest.mock import MagicMock, patch
from converter import _fetch_rates, FALLBACK, CURRENCIES  # noqa: E402


class TestFetchRates:
    def test_successful_response_returns_rates_and_live_true(self):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "result": "success",
            "rates": {"USD": 1.0, "EUR": 0.92, "GBP": 0.79, "CAD": 1.36, "NGN": 1610.0},
        }
        mock_resp.raise_for_status.return_value = None
        with patch("requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is True
        assert rates["EUR"] == 0.92
        assert rates["NGN"] == 1610.0
        assert set(rates.keys()) == set(CURRENCIES)

    def test_network_error_returns_fallback_and_live_false(self):
        with patch("requests.get", side_effect=ConnectionError("no internet")):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_non_success_result_field_returns_fallback(self):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"result": "error", "rates": {}}
        mock_resp.raise_for_status.return_value = None
        with patch("requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_missing_currency_in_response_returns_fallback(self):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            "result": "success",
            "rates": {"USD": 1.0, "EUR": 0.92},  # missing GBP, CAD, NGN
        }
        mock_resp.raise_for_status.return_value = None
        with patch("requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_http_error_returns_fallback(self):
        from requests.exceptions import HTTPError
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = HTTPError("404")
        with patch("requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK
```

- [ ] **Step 2: Run tests to confirm failure**

Run: `pytest tests/test_converter.py::TestFetchRates -v`
Expected: all 5 tests FAIL with `ImportError: cannot import name '_fetch_rates'`

- [ ] **Step 3: Add _fetch_rates and get_rates to converter.py**

Add after `FALLBACK` and before `format_number`:

```python
def _fetch_rates() -> tuple[dict[str, float], bool]:
    try:
        resp = requests.get("https://open.er-api.com/v6/latest/USD", timeout=6)
        resp.raise_for_status()
        data = resp.json()
        if data.get("result") != "success" or "rates" not in data:
            raise ValueError("bad response")
        r = data["rates"]
        rates = {c: float(r[c]) for c in CURRENCIES if c in r}
        rates["USD"] = 1.0
        if len(rates) != len(CURRENCIES):
            raise ValueError("missing currencies")
        return rates, True
    except Exception:
        return dict(FALLBACK), False


@st.cache_data(ttl=1800)
def get_rates() -> tuple[dict[str, float], bool]:
    return _fetch_rates()
```

- [ ] **Step 4: Run tests to confirm all pass**

Run: `pytest tests/test_converter.py::TestFetchRates -v`
Expected: 5 tests PASS

- [ ] **Step 5: Commit**

```bash
git add converter.py tests/test_converter.py
git commit -m "feat: add rate fetching with fallback and tests"
```

---

## Task 4: convert_amount — TDD

**Files:**
- Modify: `converter.py` (add `convert_amount`)
- Modify: `tests/test_converter.py` (add `TestConvertAmount`)

- [ ] **Step 1: Add TestConvertAmount to tests/test_converter.py**

Append after `TestFetchRates`:

```python
from converter import convert_amount  # noqa: E402


class TestConvertAmount:
    def test_same_currency_returns_input_amount(self):
        rates = {"USD": 1.0, "EUR": 0.92}
        assert convert_amount(100.0, "USD", "USD", rates) == 100.0

    def test_usd_to_eur(self):
        rates = {"USD": 1.0, "EUR": 0.92}
        result = convert_amount(100.0, "USD", "EUR", rates)
        assert abs(result - 92.0) < 0.0001

    def test_eur_to_usd_is_inverse(self):
        rates = {"USD": 1.0, "EUR": 0.92}
        result = convert_amount(92.0, "EUR", "USD", rates)
        assert abs(result - 100.0) < 0.0001

    def test_zero_amount_returns_zero(self):
        rates = {"USD": 1.0, "NGN": 1610.0}
        assert convert_amount(0.0, "USD", "NGN", rates) == 0.0

    def test_usd_to_ngn(self):
        rates = {"USD": 1.0, "NGN": 1610.0}
        result = convert_amount(1.0, "USD", "NGN", rates)
        assert abs(result - 1610.0) < 0.0001
```

- [ ] **Step 2: Run tests to confirm failure**

Run: `pytest tests/test_converter.py::TestConvertAmount -v`
Expected: all 5 tests FAIL with `ImportError: cannot import name 'convert_amount'`

- [ ] **Step 3: Add convert_amount to converter.py**

Add after `format_number`:

```python
def convert_amount(amount: float, from_cur: str, to_cur: str, rates: dict[str, float]) -> float:
    return amount * rates[to_cur] / rates[from_cur]
```

- [ ] **Step 4: Run all tests to confirm all pass**

Run: `pytest tests/ -v`
Expected: 19 tests PASS

- [ ] **Step 5: Commit**

```bash
git add converter.py tests/test_converter.py
git commit -m "feat: add convert_amount with tests"
```

---

## Task 5: Build the complete Streamlit UI

**Files:**
- Modify: `converter.py` (add CSS constant, session state, page config, all UI code)

- [ ] **Step 1: Add the CSS constant to converter.py**

Add after `FALLBACK` (before `_fetch_rates`):

```python
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }
.result-card {
    background: #ffffff; border-radius: 16px; padding: 28px 24px 22px;
    text-align: center; border: 1.5px solid #e2e8f0; margin: 4px 0 12px;
}
.result-from { font-size: 13px; color: #94a3b8; font-weight: 500; margin-bottom: 6px; }
.result-value {
    font-size: 52px; font-weight: 900; color: #0f172a;
    line-height: 1; letter-spacing: -0.03em; margin-bottom: 4px;
}
.result-code { font-size: 16px; font-weight: 600; color: #475569; margin-bottom: 10px; }
.result-rate { font-size: 13px; color: #94a3b8; }
.status-row {
    display: flex; align-items: center; justify-content: flex-end;
    gap: 7px; padding-top: 4px;
}
.dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; }
.dot-live { background: #10b981; box-shadow: 0 0 0 3px rgba(16,185,129,.18); }
.dot-est  { background: #f59e0b; box-shadow: 0 0 0 3px rgba(245,158,11,.18); }
.lbl-live { font-size: 12px; font-weight: 600; color: #10b981; }
.lbl-est  { font-size: 12px; font-weight: 600; color: #f59e0b; }
</style>
"""
```

- [ ] **Step 2: Add session state init and swap callback**

Add at the end of `converter.py`, after `convert_amount`:

```python
# ── Session state ────────────────────────────────────────────────────────────

if "from_cur" not in st.session_state:
    st.session_state.from_cur = "USD"
if "to_cur" not in st.session_state:
    st.session_state.to_cur = "EUR"


def _swap():
    st.session_state.from_cur, st.session_state.to_cur = (
        st.session_state.to_cur, st.session_state.from_cur
    )
```

- [ ] **Step 3: Add page config and header**

Append to `converter.py`:

```python
# ── Page setup ────────────────────────────────────────────────────────────────

st.set_page_config(page_title="Currency Converter", page_icon="💱", layout="centered")
st.markdown(_CSS, unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown("## Currency Converter")
st.caption("Real-time exchange rates")
```

- [ ] **Step 4: Add rate fetch, amount input, currency row**

Append to `converter.py`:

```python
# ── Fetch rates ───────────────────────────────────────────────────────────────

with st.spinner("Fetching rates…"):
    rates, is_live = get_rates()

# ── Amount input ──────────────────────────────────────────────────────────────

amount = st.number_input("Amount", min_value=0.0, value=1.0, step=1.0, format="%g")

# ── Currency row ──────────────────────────────────────────────────────────────

col_from, col_swap, col_to = st.columns([5, 1, 5])

with col_from:
    from_cur = st.selectbox(
        "From", CURRENCIES, key="from_cur",
        format_func=lambda c: f"{c} — {CURRENCY_NAMES[c]}",
    )

with col_swap:
    st.markdown("<br>", unsafe_allow_html=True)
    st.button("⇅", on_click=_swap, help="Swap currencies", use_container_width=True)

with col_to:
    to_cur = st.selectbox(
        "To", CURRENCIES, key="to_cur",
        format_func=lambda c: f"{c} — {CURRENCY_NAMES[c]}",
    )
```

- [ ] **Step 5: Add result card and status indicator**

Append to `converter.py`:

```python
# ── Conversion ────────────────────────────────────────────────────────────────

result = convert_amount(amount, from_cur, to_cur, rates)
rate   = rates[to_cur] / rates[from_cur]

st.markdown(f"""
<div class="result-card">
  <div class="result-from">{format_number(amount)} {from_cur} =</div>
  <div class="result-value">{format_number(result)}</div>
  <div class="result-code">{to_cur}</div>
  <div class="result-rate">1 {from_cur} = {format_number(rate)} {to_cur}</div>
</div>""", unsafe_allow_html=True)

# ── Status indicator ──────────────────────────────────────────────────────────

dot_cls = "dot-live" if is_live else "dot-est"
lbl_cls = "lbl-live" if is_live else "lbl-est"
lbl_txt = "Live rate" if is_live else "Estimated rate"

st.markdown(f"""
<div class="status-row">
  <span class="dot {dot_cls}"></span>
  <span class="{lbl_cls}">{lbl_txt}</span>
</div>""", unsafe_allow_html=True)
```

- [ ] **Step 6: Run all unit tests to confirm nothing broke**

Run: `pytest tests/ -v`
Expected: 19 tests PASS

- [ ] **Step 7: Commit**

```bash
git add converter.py
git commit -m "feat: complete Streamlit UI with result card and status indicator"
```

---

## Task 6: Manual end-to-end verification

**Files:** none

- [ ] **Step 1: Launch the app**

Run: `streamlit run converter.py`
Expected: browser opens at `http://localhost:8501` showing "Currency Converter"

- [ ] **Step 2: Verify live rate fetch**

Check: status indicator at bottom-right shows a green dot + "Live rate"
If no internet: verify it shows amber dot + "Estimated rate" and still converts correctly

- [ ] **Step 3: Verify basic conversion**

Set amount to `100`, From = `USD`, To = `EUR`
Expected result card shows approximately `92.00 EUR` (or live rate equivalent)
Expected unit rate line: `1 USD = 0.9200 EUR`

- [ ] **Step 4: Verify swap button**

Click `⇅`
Expected: From becomes `EUR`, To becomes `USD`, result updates instantly

- [ ] **Step 5: Verify NGN conversion**

Set amount to `1`, From = `USD`, To = `NGN`
Expected: result around `1,610.00 NGN` (comma-formatted)

- [ ] **Step 6: Verify amount = 0**

Set amount to `0`
Expected: result card shows `0.00`

- [ ] **Step 7: Final commit if any cosmetic tweaks were made**

```bash
git add converter.py
git commit -m "fix: cosmetic tweaks from manual verification"
```

---

## Run command

```bash
streamlit run converter.py
```

Install dependencies first if needed:
```bash
pip install streamlit requests
```
