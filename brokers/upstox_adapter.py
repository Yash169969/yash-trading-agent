"""Upstox API adapter: real read-only market data and paper-trading support."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlencode

import requests

from .base import BrokerAdapter

AUTH_DIALOG_URL = "https://api.upstox.com/v2/login/authorization/dialog"
TOKEN_URL = "https://api.upstox.com/v2/login/authorization/token"
HISTORICAL_V3_BASE = "https://api.upstox.com/v3/historical-candle"
INTRADAY_V3_BASE = "https://api.upstox.com/v3/historical-candle/intraday"
MARKET_QUOTE_URL = "https://api.upstox.com/v3/market-quote/quotes"
ORDER_DETAILS_URL = "https://api.upstox.com/v2/order/details"
HOLDINGS_URL = "https://api.upstox.com/v2/portfolio/long-term-holdings"

VALID_V3_UNITS = {"minutes", "hours", "days", "weeks", "months"}


@dataclass
class UpstoxConfig:
    api_key: str = ""
    api_secret: str = ""
    redirect_uri: str = "http://127.0.0.1:8000/upstox/callback"
    access_token: str = ""
    token_expires_at: str | None = None
    live_trading_enabled: bool = False

    @classmethod
    def from_env(cls) -> "UpstoxConfig":
        return cls(
            api_key=os.getenv("UPSTOX_API_KEY", ""),
            api_secret=os.getenv("UPSTOX_API_SECRET", ""),
            redirect_uri=os.getenv(
                "UPSTOX_REDIRECT_URI",
                "http://127.0.0.1:8000/upstox/callback",
            ),
            access_token=os.getenv("UPSTOX_ACCESS_TOKEN", ""),
            token_expires_at=os.getenv("UPSTOX_TOKEN_EXPIRES_AT"),
            live_trading_enabled=False,
        )


class UpstoxAdapter(BrokerAdapter):
    """Read-only Upstox HTTP adapter. Live orders remain blocked."""

    name = "upstox"

    def __init__(self, config: UpstoxConfig | None = None):
        self.config = config or UpstoxConfig.from_env()
        self.timeout = (5, 30)
        self.session = requests.Session()
        self.rate_limits = {
            "historical_v3": {
                "per_second": 50,
                "per_minute": 500,
                "per_30_min": 2000,
            }
        }

    def is_token_expired(self, now: datetime | None = None) -> bool:
        if not self.config.access_token:
            return True
        if not self.config.token_expires_at:
            return False
        expiry = datetime.fromisoformat(self.config.token_expires_at)
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        return (now or datetime.now(timezone.utc)) >= expiry

    def get_authorization_url(self, state: str = "nse_paper_auth") -> str:
        if not self.config.api_key:
            raise ValueError("UPSTOX_API_KEY is required.")
        params = {
            "response_type": "code",
            "client_id": self.config.api_key,
            "redirect_uri": self.config.redirect_uri,
            "state": state,
        }
        return f"{AUTH_DIALOG_URL}?{urlencode(params)}"

    def build_token_exchange_request(self, auth_code: str) -> dict[str, Any]:
        if not auth_code:
            raise ValueError("auth_code is required.")
        if not self.config.api_key or not self.config.api_secret:
            raise ValueError("Upstox API key and secret are required.")
        return {
            "method": "POST",
            "url": TOKEN_URL,
            "headers": {
                "accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            },
            "data": {
                "code": auth_code,
                "client_id": self.config.api_key,
                "client_secret": self.config.api_secret,
                "redirect_uri": self.config.redirect_uri,
                "grant_type": "authorization_code",
            },
        }

    def _auth_headers(self) -> dict[str, str]:
        if not self.config.access_token:
            raise ValueError("UPSTOX_ACCESS_TOKEN is not configured.")
        if self.is_token_expired():
            raise ValueError("Upstox access token has expired.")
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.config.access_token}",
        }

    def _get(self, url: str, params: dict | None = None) -> dict[str, Any]:
        response = self.session.get(
            url, headers=self._auth_headers(), params=params, timeout=self.timeout
        )
        if not response.ok:
            raise RuntimeError(
                f"Upstox API request failed with HTTP {response.status_code}."
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise RuntimeError("Upstox returned invalid JSON.") from exc
        if not isinstance(payload, dict):
            raise RuntimeError("Unexpected Upstox response format.")
        if payload.get("status") == "error":
            raise RuntimeError("Upstox reported an API error.")
        return payload

    def get_historical_candles(
        self, instrument_key: str, unit: str, interval: int,
        to_date: str, from_date: str,
    ) -> dict[str, Any]:
        if not instrument_key:
            raise ValueError("instrument_key is required.")
        if unit not in VALID_V3_UNITS:
            raise ValueError(f"Invalid unit: {unit}")
        if interval <= 0:
            raise ValueError("interval must be positive.")
        encoded_key = quote(instrument_key, safe="")
        url = (
            f"{HISTORICAL_V3_BASE}/{encoded_key}/"
            f"{unit}/{interval}/{to_date}/{from_date}"
        )
        return self._get(url)

    def get_intraday_candles(
        self, instrument_key: str, unit: str = "minutes", interval: int = 1
    ) -> dict[str, Any]:
        """Fetch current-session candles from Upstox Historical Candle V3."""
        if not instrument_key:
            raise ValueError("instrument_key is required.")
        if unit not in {"minutes", "hours", "days"}:
            raise ValueError(f"Invalid intraday unit: {unit}")
        if interval <= 0:
            raise ValueError("interval must be positive.")
        encoded_key = quote(instrument_key, safe="")
        url = f"{INTRADAY_V3_BASE}/{encoded_key}/{unit}/{interval}"
        return self._get(url)

    def get_market_quotes(self, instrument_keys: list[str]) -> dict[str, Any]:
        if not instrument_keys:
            raise ValueError("instrument_keys cannot be empty.")
        if len(instrument_keys) > 500:
            raise ValueError("Maximum 500 instrument keys per request.")
        return self._get(
            MARKET_QUOTE_URL,
            params={"instrument_key": ",".join(instrument_keys)},
        )

    def get_order_status(self, order_id: str) -> dict[str, Any]:
        if not order_id:
            raise ValueError("order_id is required.")
        return self._get(ORDER_DETAILS_URL, params={"order_id": order_id})

    def get_portfolio_holdings(self) -> dict[str, Any]:
        return self._get(HOLDINGS_URL)

    def place_order_guard(self, *_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError(
            "Safety block: real-money order placement is disabled. Paper trading only."
        )
