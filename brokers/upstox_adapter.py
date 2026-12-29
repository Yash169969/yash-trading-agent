"""Upstox API v2/v3 modular adapter (read-only / paper-only by default).

Verified official endpoints:
- OAuth dialog:   https://api.upstox.com/v2/login/authorization/dialog
- OAuth token:    https://api.upstox.com/v2/login/authorization/token
- Historical V3:  https://api.upstox.com/v3/historical-candle/{instrument_key}/{unit}/{interval}/{to_date}/{from_date}
- Market quotes:  https://api.upstox.com/v2/market-quote/quotes
- Order details:  https://api.upstox.com/v2/order/details
- Holdings:       https://api.upstox.com/v2/portfolio/long-term-holdings

Secrets are loaded strictly from environment variables. Real-money order placement
is disabled by default and requires explicit user opt-in outside this module.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlencode

from .base import BrokerAdapter

AUTH_DIALOG_URL = "https://api.upstox.com/v2/login/authorization/dialog"
TOKEN_URL = "https://api.upstox.com/v2/login/authorization/token"
HISTORICAL_V3_BASE = "https://api.upstox.com/v3/historical-candle"
MARKET_QUOTE_URL = "https://api.upstox.com/v2/market-quote/quotes"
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
            redirect_uri=os.getenv("UPSTOX_REDIRECT_URI", "http://127.0.0.1:8000/upstox/callback"),
            access_token=os.getenv("UPSTOX_ACCESS_TOKEN", ""),
            token_expires_at=os.getenv("UPSTOX_TOKEN_EXPIRES_AT"),
            live_trading_enabled=os.getenv("UPSTOX_LIVE_TRADING_ENABLED", "false").lower() == "true",
        )


class UpstoxAdapter(BrokerAdapter):
    """Modular Upstox REST adapter with offline/request-spec mode for safe testing."""

    name = "upstox"

    def __init__(self, config: UpstoxConfig | None = None):
        self.config = config or UpstoxConfig.from_env()
        self.rate_limits = {
            "historical_v3": {"per_second": 50, "per_minute": 500, "per_30_min": 2000}
        }

    def is_token_expired(self, now: datetime | None = None) -> bool:
        if not self.config.access_token:
            return True
        if not self.config.token_expires_at:
            return False
        ref = now or datetime.now(timezone.utc)
        exp = datetime.fromisoformat(self.config.token_expires_at)
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        return ref >= exp

    def get_authorization_url(self, state: str = "nse_paper_auth") -> str:
        if not self.config.api_key:
            raise ValueError("UPSTOX_API_KEY is required to build the authorization URL.")
        params = {
            "response_type": "code",
            "client_id": self.config.api_key,
            "redirect_uri": self.config.redirect_uri,
            "state": state,
        }
        return f"{AUTH_DIALOG_URL}?{urlencode(params)}"

    def build_token_exchange_request(self, auth_code: str) -> dict[str, Any]:
        """Return the exact HTTP request spec for exchanging an OAuth auth code for a token."""
        if not auth_code:
            raise ValueError("auth_code is required")
        if not self.config.api_key or not self.config.api_secret:
            raise ValueError("UPSTOX_API_KEY and UPSTOX_API_SECRET are required")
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
        return {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.config.access_token}",
        }

    def get_historical_candles(
        self, instrument_key: str, unit: str, interval: int, to_date: str, from_date: str
    ) -> dict[str, Any]:
        if unit not in VALID_V3_UNITS:
            raise ValueError(f"Invalid unit '{unit}'. Valid: {sorted(VALID_V3_UNITS)}")
        if interval <= 0:
            raise ValueError("interval must be positive")
        encoded_key = quote(instrument_key, safe="")
        url = f"{HISTORICAL_V3_BASE}/{encoded_key}/{unit}/{interval}/{to_date}/{from_date}"
        return {
            "method": "GET",
            "url": url,
            "headers": {"Accept": "application/json", "Authorization": "Bearer <REDACTED>" if not self.config.access_token else f"Bearer {self.config.access_token}"},
            "data_source": "upstox_v3_request_spec",
            "paper_only": not self.config.live_trading_enabled,
        }

    def get_market_quotes(self, instrument_keys: list[str]) -> dict[str, Any]:
        if not instrument_keys:
            raise ValueError("instrument_keys cannot be empty")
        return {
            "method": "GET",
            "url": f"{MARKET_QUOTE_URL}?{urlencode({'instrument_key': ','.join(instrument_keys)})}",
            "headers": self._auth_headers() if self.config.access_token else {"Accept": "application/json"},
            "data_source": "upstox_v2_request_spec",
        }

    def get_order_status(self, order_id: str) -> dict[str, Any]:
        if not order_id:
            raise ValueError("order_id is required")
        return {
            "method": "GET",
            "url": f"{ORDER_DETAILS_URL}?{urlencode({'order_id': order_id})}",
            "headers": self._auth_headers() if self.config.access_token else {"Accept": "application/json"},
            "read_only": True,
        }

    def get_portfolio_holdings(self) -> dict[str, Any]:
        return {
            "method": "GET",
            "url": HOLDINGS_URL,
            "headers": self._auth_headers() if self.config.access_token else {"Accept": "application/json"},
            "read_only": True,
        }

    def place_order_guard(self, *_args: Any, **_kwargs: Any) -> None:
        """Explicit safety guard blocking live order placement by default."""
        raise RuntimeError(
            "Safety block: live order execution is disabled. Keep PAPER_ONLY mode active."
        )
