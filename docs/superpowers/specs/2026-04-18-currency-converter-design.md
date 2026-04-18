# Currency Converter — Streamlit App Design

**Date:** 2026-04-18  
**File:** `converter.py`  
**Stack:** Python, Streamlit, requests

---

## Overview

A single-file Streamlit currency converter that fetches live exchange rates on load, falls back to hardcoded rates on failure, and lets the user convert between USD, EUR, GBP, CAD, and NGN with a swap button and instant results.

---

## Architecture

Single script (`converter.py`) with three logical sections:

1. **Rate fetching** — `@st.cache_data(ttl=1800)` wraps a `requests.get` to `open.er-api.com/v6/latest/USD`. Returns `(dict[str, float], is_live: bool)`. All exceptions fall through to hardcoded fallback with `is_live=False`.

2. **State & swap logic** — `st.session_state` initialized with `from_currency="USD"` and `to_currency="EUR"`. Swap flag is evaluated at the top of the script before widgets render so selectboxes reflect the already-swapped values.

3. **UI rendering** — Custom CSS injected via `st.markdown(unsafe_allow_html=True)` + standard Streamlit widgets + a styled `st.markdown` result card.

---

## Currencies & Fallback Rates

| Code | Name             | Fallback (vs USD) |
|------|------------------|-------------------|
| USD  | US Dollar        | 1.0               |
| EUR  | Euro             | 0.92              |
| GBP  | British Pound    | 0.79              |
| CAD  | Canadian Dollar  | 1.36              |
| NGN  | Nigerian Naira   | 1610.0            |

---

## UI Layout

`st.set_page_config(layout="centered")`

```
[Currency Converter]
[Real-time exchange rates]

[Amount: number_input, min=0, default=1.0]

[From: selectbox (5)] [⇅ swap btn (1)] [To: selectbox (5)]

┌─────────────────────────────┐
│  1.00 USD =                 │
│  0.9200                     │
│  EUR                        │
│  1 USD = 0.9200 EUR         │
└─────────────────────────────┘

                    ● Live rate
```

---

## Styling

- Inter font via Google Fonts `@import` in injected CSS
- `.result-card`: white background, border-radius, padding, large bold number, muted subtext
- Indigo (`#6366f1`) accent for swap button hover and focus rings
- Status indicator: green dot (live), amber dot (estimated). No separate "fetching" state — Streamlit fetches synchronously so by render time the status is already known. A `st.spinner` wraps the initial fetch to give loading feedback.
- Streamlit's native `st.number_input` and `st.selectbox` used for inputs; only cosmetic CSS overrides applied

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Network unavailable | Returns fallback rates, status = "Estimated rate" (amber) |
| API returns non-success | Returns fallback rates, status = "Estimated rate" |
| Missing currency in response | Returns fallback rates, status = "Estimated rate" |
| Amount = 0 | Displays `0.00`, no error |
| Same currency both sides | Result equals input amount, no special case |
| Negative amount | Prevented by `min_value=0.0` in `st.number_input` |

---

## Number Formatting

- Result ≥ 100: 2 decimal places  
- Result 1–99: 2–4 decimal places  
- Result < 1: 4–6 decimal places  
- Unit rate line always shows 4 decimal places  

---

## Run Command

```bash
streamlit run converter.py
```

Dependencies: `streamlit`, `requests`  
Install: `pip install streamlit requests`
