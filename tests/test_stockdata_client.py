import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from data.point_in_time import point_in_time_context
from tools import stockdata_client as sd
from tools import url2md


class TestUrl2MdEndpoints(unittest.TestCase):
    def test_default_endpoints_use_david888_and_glsoft(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("TWOMD_PRIMARY_URL", None)
            os.environ.pop("TWOMD_BACKUP1_URL", None)
            os.environ.pop("TWOMD_BACKUP2_URL", None)
            endpoints = url2md._build_endpoints()
            self.assertEqual(endpoints, ["https://2md.david888.com", "https://2md.glsoft.ai"])
            self.assertNotIn("https://2md.aiurl.tw", endpoints)


class TestStockdataClient(unittest.TestCase):
    def setUp(self):
        sd.reset_client_state()

    def test_ticker_normalization_and_market_inference(self):
        self.assertEqual(sd.normalize_ticker_for_stockdata("2330"), "2330.TW")
        self.assertEqual(sd.normalize_ticker_for_stockdata("2330.tw"), "2330.TW")
        self.assertTrue(sd.is_taiwan_ticker("2330"))
        self.assertTrue(sd.is_taiwan_ticker("6488.TWO"))
        self.assertFalse(sd.is_taiwan_ticker("NVDA"))
        self.assertEqual(sd.infer_market_for_ticker("2330"), "TW")
        self.assertEqual(sd.infer_market_for_ticker("7203.T"), "JP")
        self.assertEqual(sd.infer_market_for_ticker("NVDA"), "US")

    def test_extract_recommended_exposure(self):
        self.assertEqual(sd.extract_recommended_exposure({"recommended_exposure": 0.65}), 0.65)
        self.assertEqual(sd.extract_recommended_exposure({"data": {"suggested_exposure": 75}}), 0.75)
        self.assertEqual(sd.extract_recommended_exposure({"recommended_exposure": 0.02}), 0.1)
        self.assertIsNone(sd.extract_recommended_exposure(None))

    def test_pit_guardrail_skips_live_endpoints(self):
        with patch("tools.stockdata_client.requests.request") as mock_req:
            with point_in_time_context("2025-06-01T00:00:00Z", strict=True):
                self.assertIsNone(sd.get_prediction_alignment("2330.TW"))
                self.assertIsNone(sd.get_macro_regime("TW"))
                self.assertEqual(sd.get_tw_institutional_flow("2330.TW"), [])
            mock_req.assert_not_called()

    def test_ttl_cache_and_graceful_degradation(self):
        resp_ok = MagicMock(status_code=200)
        resp_ok.json.return_value = {"consensus": "bullish", "score": 0.82}

        with patch("tools.stockdata_client.requests.request", return_value=resp_ok) as mock_req:
            first = sd.get_prediction_alignment("2330")
            second = sd.get_prediction_alignment("2330.TW")
            self.assertEqual(first, {"consensus": "bullish", "score": 0.82})
            self.assertEqual(second, first)
            self.assertEqual(mock_req.call_count, 1)

    def test_circuit_breaker_opens_after_consecutive_failures(self):
        with patch("tools.stockdata_client.requests.request", side_effect=RuntimeError("timeout")) as mock_req:
            for _ in range(5):
                self.assertIsNone(sd.get_macro_regime("US"))
            # Should stop hammering upstream once threshold (3) is reached
            self.assertEqual(mock_req.call_count, sd.CIRCUIT_FAILURE_THRESHOLD)

    def test_candlestick_patterns_endpoint(self):
        resp_ok = MagicMock(status_code=200)
        resp_ok.json.return_value = {
            "success": True,
            "available": True,
            "engine": "ta-lib",
            "summary": {"bias": "bearish", "top_wick_count": 1},
            "recent_events": [{"pattern_code": "TOP_WICK_VOLUME", "direction": "bearish"}],
        }
        with patch("tools.stockdata_client.requests.request", return_value=resp_ok):
            out = sd.get_candlestick_patterns("2330")
            self.assertIsNotNone(out)
            self.assertEqual(out["summary"]["top_wick_count"], 1)


if __name__ == "__main__":
    unittest.main()
