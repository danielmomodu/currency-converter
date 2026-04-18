import requests
from requests.exceptions import RequestException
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


def _fetch_rates() -> tuple[dict[str, float], bool]:
    """Fetch live rates from open.er-api.com. Returns (rates, is_live)."""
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
    except (RequestException, ValueError, KeyError, ConnectionError):
        return dict(FALLBACK), False


@st.cache_data(ttl=1800)
def get_rates() -> tuple[dict[str, float], bool]:
    return _fetch_rates()


def format_number(n: float) -> str:
    """Format n for currency display. Values below 1e-6 may display as '0.0000'."""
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


def convert_amount(amount: float, from_cur: str, to_cur: str, rates: dict[str, float]) -> float:
    """Convert amount from from_cur to to_cur using the given rates dict."""
    return amount * rates[to_cur] / rates[from_cur]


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

# ── Session state ────────────────────────────────────────────────────────────

if "from_cur" not in st.session_state:
    st.session_state["from_cur"] = "USD"
if "to_cur" not in st.session_state:
    st.session_state["to_cur"] = "EUR"


def _swap():
    st.session_state["from_cur"], st.session_state["to_cur"] = (
        st.session_state["to_cur"], st.session_state["from_cur"]
    )


# ── Page setup ────────────────────────────────────────────────────────────────

st.set_page_config(page_title="Currency Converter", page_icon="💱", layout="centered")
st.markdown(_CSS, unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────

st.markdown("## Currency Converter")
st.caption("Real-time exchange rates")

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
