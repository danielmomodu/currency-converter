# Currency Converter

A real-time currency converter web app built with Python and Streamlit.

## What It Does

Enter an amount, select a source and target currency, and instantly see the converted result. Live exchange rates are fetched from [open.er-api.com](https://open.er-api.com) when the app loads and cached for 30 minutes. If no internet connection is available, the app falls back to hardcoded rates and displays an "Estimated rate" indicator.

## Features

- **Live exchange rates** fetched from open.er-api.com on startup
- **Instant conversion** — result updates as you type
- **Swap button** — flip source and target currencies in one click
- **Offline fallback** — hardcoded rates used when the API is unreachable
- **Rate status indicator** — green dot for live rates, amber for estimated
- **Clean styled UI** — Inter font, result card with large bold output, unit rate line

## Supported Currencies

| Code | Currency |
|------|----------|
| USD  | US Dollar |
| EUR  | Euro |
| GBP  | British Pound |
| CAD  | Canadian Dollar |
| NGN  | Nigerian Naira |

## Installation

1. Clone the repo:
   ```bash
   git clone https://github.com/danielmomodu/currency-converter.git
   cd currency-converter
   ```

2. Install dependencies:
   ```bash
   pip install streamlit requests
   ```

## Running the App

```bash
streamlit run converter.py
```

The app will open automatically in your browser at `http://localhost:8501`.

## Technologies

- [Python 3.10+](https://www.python.org)
- [Streamlit](https://streamlit.io) — web app framework
- [Requests](https://requests.readthedocs.io) — HTTP client for fetching live rates
- [open.er-api.com](https://open.er-api.com) — free exchange rate API
