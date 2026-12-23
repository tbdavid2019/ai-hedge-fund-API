"""Lightweight, resilient client for the core 888 Stock Quant Platform (stockdata.david888.com).

Provides TTL caching, short-circuit failure cooldown, strict Point-in-Time (PIT)
guardrails, and graceful degradation so upstream maintenance never interrupts
the ai-hedge-fund-API workflow.
"""

from __future__ import annotations

import logging
import os
import threading
import time
from typing import Any
from urllib.parse import quote

import requests

logger = logging.getLogger(__name__)

DEFAULT_STOCKDATA_BASE_URL = "https://stockdata.david888.com"
DEFAULT_TIMEOUT_SECONDS = 6.0
CIRCUIT_FAILURE_THRESHOLD = 3
CIRCUIT_COOLDOWN_SECONDS = 60.0


class _TTLCache:
    """Minimal thread-safe TTL cache with stale read support."""

    def __init__(self, max_size: int = 256) -> None:
        self._lock = threading.Lock()
        self._store: dict[str, tuple[float, Any]] = {}
        self._max_size = max_size

    def get(self, key: str) -> Any | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if now <= expires_at:
                return value
            return None

    def get_stale(self, key: str) -> Any | None:
        with self._lock:
            entry = self._store.get(key)
            return entry[1] if entry is not None else None

    def set(self, key: str, value: Any, ttl: float) -> None:
        now = time.monotonic()
        with self._lock:
            if len(self._store) >= self._max_size and key not in self._store:
                oldest_key = min(self._store, key=lambda k: self._store[k][0])
                self._store.pop(oldest_key, None)
            self._store[key] = (now + ttl, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


_cache = _TTLCache(max_size=512)
_circuit_lock = threading.Lock()
_consecutive_failures = 0
_circuit_open_until = 0.0


def reset_client_state() -> None:
    """Reset cache and circuit breaker state (primarily for unit tests)."""
    global _consecutive_failures, _circuit_open_until
    _cache.clear()
    with _circuit_lock:
        _consecutive_failures = 0
        _circuit_open_until = 0.0


def is_stockdata_enabled() -> bool:
    raw = os.getenv("UNDERDOG_STOCKDATA_ENABLED", "true").strip().lower()
    return raw not in {"0", "false", "no", "off"}


def get_stockdata_base_url() -> str:
    url = (
        os.getenv("UNDERDOG_STOCKDATA_BASE_URL")
        or os.getenv("STOCKDATA_BASE_URL")
        or DEFAULT_STOCKDATA_BASE_URL
    )
    return url.strip().rstrip("/")


def _get_timeout() -> float:
    raw = os.getenv("UNDERDOG_STOCKDATA_TIMEOUT", str(DEFAULT_TIMEOUT_SECONDS))
    try:
        val = float(raw)
        return max(1.0, min(val, 30.0))
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT_SECONDS


def is_pit_active() -> bool:
    """Return True if the current execution is inside a Point-in-Time backtest context.

    Live snapshot endpoints on stockdata.david888.com must NEVER be mixed into
    strict historical PIT runs to prevent lookahead bias.
    """
    try:
        from data.point_in_time import current_point_in_time_context
    except ImportError:
        try:
            from src.data.point_in_time import current_point_in_time_context
        except ImportError:
            return False
    return current_point_in_time_context() is not None


def normalize_ticker_for_stockdata(ticker: str) -> str:
    clean = (ticker or "").strip().upper()
    if clean.isdigit() and 4 <= len(clean) <= 6:
        return f"{clean}.TW"
    return clean


def is_taiwan_ticker(ticker: str) -> bool:
    norm = normalize_ticker_for_stockdata(ticker)
    return norm.endswith(".TW") or norm.endswith(".TWO")


def infer_market_for_ticker(ticker: str) -> str:
    norm = normalize_ticker_for_stockdata(ticker)
    if norm.endswith(".TW") or norm.endswith(".TWO"):
        return "TW"
    if norm.endswith(".T"):
        return "JP"
    return "US"


def _circuit_is_open() -> bool:
    with _circuit_lock:
        return time.monotonic() < _circuit_open_until


def _record_success() -> None:
    global _consecutive_failures, _circuit_open_until
    with _circuit_lock:
        _consecutive_failures = 0
        _circuit_open_until = 0.0


def _record_failure() -> None:
    global _consecutive_failures, _circuit_open_until
    with _circuit_lock:
        _consecutive_failures += 1
        if _consecutive_failures >= CIRCUIT_FAILURE_THRESHOLD:
            _circuit_open_until = time.monotonic() + CIRCUIT_COOLDOWN_SECONDS
            logger.warning(
                "[stockdata] Circuit breaker opened for %.0fs after %d consecutive failures",
                CIRCUIT_COOLDOWN_SECONDS,
                _consecutive_failures,
            )


def _build_headers(is_json_body: bool = False) -> dict[str, str]:
    headers = {
        "User-Agent": "ai-hedge-fund-API/2.1",
        "Accept": "application/json",
    }
    if is_json_body:
        headers["Content-Type"] = "application/json"
    api_key = os.getenv("UNDERDOG_STOCKDATA_API_KEY", "").strip()
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return headers


def _request_json(
    method: str,
    path: str,
    *,
    params: dict[str, Any] | None = None,
    json_body: dict[str, Any] | None = None,
    ttl: float = 300.0,
    allow_in_pit: bool = False,
) -> Any | None:
    """Execute an HTTP request against stockdata.david888.com with caching and failover."""
    if not is_stockdata_enabled():
        return None
    if not allow_in_pit and is_pit_active():
        return None

    cache_key = f"{method}:{path}:{sorted((params or {}).items())}:{repr(json_body) if json_body else ''}"
    if ttl > 0:
        cached = _cache.get(cache_key)
        if cached is not None:
            return cached

    if _circuit_is_open():
        return _cache.get_stale(cache_key)

    url = f"{get_stockdata_base_url()}/{path.lstrip('/')}"
    clean_params = {k: v for k, v in (params or {}).items() if v is not None}

    try:
        resp = requests.request(
            method=method.upper(),
            url=url,
            params=clean_params or None,
            json=json_body,
            headers=_build_headers(is_json_body=json_body is not None),
            timeout=_get_timeout(),
        )
        if resp.status_code == 200:
            payload = resp.json()
            _record_success()
            if ttl > 0:
                _cache.set(cache_key, payload, ttl)
            return payload
        if resp.status_code == 404:
            # Ticker not covered in underdog DB is normal (e.g. small/untracked symbols); do not trip circuit
            return None
        logger.warning("[stockdata] %s %s returned HTTP %s", method.upper(), path, resp.status_code)
        if resp.status_code >= 500:
            _record_failure()
    except Exception as exc:
        logger.warning("[stockdata] %s %s failed: %s", method.upper(), path, exc)
        _record_failure()

    return _cache.get_stale(cache_key)


# ==============================================================================
# 1. Foundation Model Consensus & Signal Alignment (5 Time-Series Models)
# ==============================================================================

def get_prediction_alignment(ticker: str) -> dict[str, Any] | None:
    """Fetch multi-model alignment & resonance card (/api/v1/predictions/alignment/{ticker})."""
    norm = normalize_ticker_for_stockdata(ticker)
    if not norm:
        return None
    data = _request_json("GET", f"/api/v1/predictions/alignment/{quote(norm, safe='')}", ttl=600.0)
    return data if isinstance(data, dict) else None


def get_ticker_model_performance(ticker: str, window: str = "30d") -> dict[str, Any] | None:
    """Fetch verified empirical forecast accuracy for a ticker (/api/v1/performance/tickers/{ticker})."""
    norm = normalize_ticker_for_stockdata(ticker)
    if not norm:
        return None
    data = _request_json(
        "GET",
        f"/api/v1/performance/tickers/{quote(norm, safe='')}",
        params={"window": window},
        ttl=1800.0,
    )
    return data if isinstance(data, dict) else None


def get_candlestick_patterns(
    ticker: str,
    *,
    lookback_bars: int = 60,
    recent_window: int = 5,
    include_top_wick: bool = True,
) -> dict[str, Any] | None:
    """Fetch 61 TA-Lib candlestick patterns + Top-Wick volume surge (/api/v1/market/patterns/{ticker})."""
    norm = normalize_ticker_for_stockdata(ticker)
    if not norm:
        return None
    data = _request_json(
        "GET",
        f"/api/v1/market/patterns/{quote(norm, safe='')}",
        params={
            "lookback_bars": lookback_bars,
            "recent_window": recent_window,
            "include_top_wick": str(include_top_wick).lower(),
        },
        ttl=900.0,
    )
    return data if isinstance(data, dict) and data.get("available") else None


# ==============================================================================
# 2. Macro Regime, Suggested Exposure & Prediction Market Sentiment
# ==============================================================================

def get_macro_regime(market: str | None = None) -> dict[str, Any] | None:
    """Fetch macro market regime & recommended exposure (/api/v1/macro/latest)."""
    params = {"market": market.upper()} if market else None
    data = _request_json("GET", "/api/v1/macro/latest", params=params, ttl=600.0)
    return data if isinstance(data, dict) else None


def get_macro_summary() -> dict[str, Any] | None:
    """Fetch Investing.com macro summary (FedWatch, calendar, commodities)."""
    data = _request_json("GET", "/api/v1/macro/investing/summary", ttl=900.0)
    return data if isinstance(data, dict) else None


def get_polymarket_sentiment() -> dict[str, Any] | None:
    """Fetch Polymarket macro odds and major catalyst sentiment."""
    data = _request_json("GET", "/api/v1/macro/polymarket/sentiment", ttl=600.0)
    return data if isinstance(data, dict) else None


def extract_recommended_exposure(macro_payload: dict[str, Any] | None) -> float | None:
    """Extract a normalized [0.1, 1.0] suggested portfolio exposure multiplier from macro/latest."""
    if not isinstance(macro_payload, dict):
        return None
    candidates = [
        macro_payload.get("recommended_exposure"),
        macro_payload.get("suggested_exposure"),
        macro_payload.get("target_exposure"),
    ]
    nested = macro_payload.get("data")
    if isinstance(nested, dict):
        candidates.extend([
            nested.get("recommended_exposure"),
            nested.get("suggested_exposure"),
            nested.get("target_exposure"),
        ])
    for val in candidates:
        if val is None:
            continue
        try:
            fval = float(val)
            if fval > 1.0:
                fval = fval / 100.0
            if 0.0 < fval <= 1.0:
                return round(max(0.1, min(1.0, fval)), 3)
        except (TypeError, ValueError):
            continue
    return None


# ==============================================================================
# 3. Taiwan-Exclusive Moat Data (Institutional, Broker, MOPS) & Earnings Calls
# ==============================================================================

def get_tw_institutional_flow(ticker: str, limit: int = 10) -> list[dict[str, Any]]:
    """Fetch TWSE/TPEx three-major institutional investor flows for Taiwan equities."""
    if not is_taiwan_ticker(ticker):
        return []
    norm = normalize_ticker_for_stockdata(ticker)
    data = _request_json(
        "GET",
        f"/api/v1/market/institutional/{quote(norm, safe='')}",
        params={"limit": limit},
        ttl=900.0,
    )
    if isinstance(data, list):
        return data[:limit]
    if isinstance(data, dict) and isinstance(data.get("data"), list):
        return data["data"][:limit]
    return []


def get_tw_broker_summary(ticker: str, days: int = 20) -> dict[str, Any] | None:
    """Fetch key broker branch net buy/sell concentration for Taiwan equities."""
    if not is_taiwan_ticker(ticker):
        return None
    norm = normalize_ticker_for_stockdata(ticker)
    data = _request_json(
        "GET",
        f"/api/v1/market/broker/summary/{quote(norm, safe='')}",
        params={"days": days},
        ttl=900.0,
    )
    return data if isinstance(data, dict) else None


def get_tw_mops_summary(ticker: str) -> dict[str, Any] | None:
    """Fetch Taiwan MOPS monthly revenue YoY momentum and material announcements."""
    if not is_taiwan_ticker(ticker):
        return None
    norm = normalize_ticker_for_stockdata(ticker)
    data = _request_json(
        "GET",
        f"/api/v1/market/mops/{quote(norm, safe='')}",
        ttl=1800.0,
    )
    return data if isinstance(data, dict) else None


def get_earnings_call_intel(ticker: str) -> dict[str, Any] | None:
    """Fetch cross-market (TW/US/JP/KR) upcoming and historical earnings call schedule."""
    norm = normalize_ticker_for_stockdata(ticker)
    if not norm:
        return None
    data = _request_json("GET", f"/api/v1/earnings-call/{quote(norm, safe='')}", ttl=1800.0)
    return data if isinstance(data, dict) else None


def get_tw_company_qualitative(ticker: str) -> dict[str, Any] | None:
    """Fetch Taiwan corporate group equity network and government tender stats (ToBid)."""
    if not is_taiwan_ticker(ticker):
        return None
    norm = normalize_ticker_for_stockdata(ticker)
    encoded = quote(norm, safe="")
    network = _request_json("GET", f"/api/v1/market/company-network/{encoded}", ttl=3600.0)
    tender = _request_json("GET", f"/api/v1/market/company-tender/{encoded}", ttl=3600.0)
    out: dict[str, Any] = {}
    if isinstance(network, dict) and network:
        out["company_network"] = network
    if isinstance(tender, dict) and tender:
        out["government_tenders"] = tender
    return out or None


# ==============================================================================
# 4. Portfolio Risk X-Ray & Asymmetric-Turnover Weight Optimization
# ==============================================================================

def post_portfolio_risk_xray(
    tickers: list[str],
    weights: dict[str, float] | None = None,
) -> dict[str, Any] | None:
    """Run portfolio Risk X-Ray (/api/v1/risk/xray) for multi-ticker correlation & concentration."""
    norm_tickers = [normalize_ticker_for_stockdata(t) for t in tickers if t]
    if len(norm_tickers) < 2:
        return None
    if weights:
        holdings = [
            {"ticker": normalize_ticker_for_stockdata(t), "weight": float(w)}
            for t, w in weights.items()
            if float(w) > 0
        ]
    else:
        equal_w = round(1.0 / len(norm_tickers), 4)
        holdings = [{"ticker": t, "weight": equal_w} for t in norm_tickers]
    payload = {"tickers": norm_tickers, "holdings": holdings}
    data = _request_json("POST", "/api/v1/risk/xray", json_body=payload, ttl=300.0)
    return data if isinstance(data, dict) else None


def post_optimize_weights(
    tickers: list[str],
    current_weights: dict[str, float] | None = None,
) -> dict[str, Any] | None:
    """Compute asymmetric-turnover convex optimal weights (/api/v1/risk/optimize-weights)."""
    norm_tickers = [normalize_ticker_for_stockdata(t) for t in tickers if t]
    if len(norm_tickers) < 2:
        return None
    payload: dict[str, Any] = {"tickers": norm_tickers}
    if current_weights:
        payload["current_weights"] = {
            normalize_ticker_for_stockdata(t): float(w) for t, w in current_weights.items()
        }
    data = _request_json("POST", "/api/v1/risk/optimize-weights", json_body=payload, ttl=300.0)
    return data if isinstance(data, dict) else None
