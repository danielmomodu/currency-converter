import sys
from unittest.mock import MagicMock

# Patch streamlit before importing converter so module-level st.* calls don't fail
_st = MagicMock()
_st.cache_data = lambda ttl=None: (lambda f: f)
_st.session_state = {}
_st.number_input.return_value = 1.0
_st.selectbox.return_value = "USD"
_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock()]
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

    def test_exactly_100_uses_large_number_tier(self):
        assert format_number(100.0) == "100.00"

    def test_exactly_1_uses_mid_tier(self):
        assert format_number(1.0) == "1.00"

    def test_negative_large_number(self):
        assert format_number(-1610.0) == "-1,610.00"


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
        with patch("converter.requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is True
        assert rates["EUR"] == 0.92
        assert rates["NGN"] == 1610.0
        assert set(rates.keys()) == set(CURRENCIES)
        assert rates["USD"] == 1.0

    def test_network_error_returns_fallback_and_live_false(self):
        with patch("converter.requests.get", side_effect=ConnectionError("no internet")):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_non_success_result_field_returns_fallback(self):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"result": "error", "rates": {}}
        mock_resp.raise_for_status.return_value = None
        with patch("converter.requests.get", return_value=mock_resp):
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
        with patch("converter.requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_http_error_returns_fallback(self):
        from requests.exceptions import HTTPError
        mock_resp = MagicMock()
        mock_resp.raise_for_status.side_effect = HTTPError("404")
        with patch("converter.requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK

    def test_malformed_json_returns_fallback(self):
        mock_resp = MagicMock()
        mock_resp.json.side_effect = ValueError("not json")
        mock_resp.raise_for_status.return_value = None
        with patch("converter.requests.get", return_value=mock_resp):
            rates, is_live = _fetch_rates()
        assert is_live is False
        assert rates == FALLBACK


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
