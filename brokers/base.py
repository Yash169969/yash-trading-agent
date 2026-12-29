"""Abstract broker adapter interface to keep data/broker integrations modular."""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BrokerAdapter(ABC):
    """Base contract for read-only market data and optional explicit order integrations."""

    name: str = "base"

    @abstractmethod
    def get_authorization_url(self, state: str = "") -> str:
        """Build the OAuth login URL without embedding secrets in logs."""

    @abstractmethod
    def get_historical_candles(
        self, instrument_key: str, unit: str, interval: int, to_date: str, from_date: str
    ) -> dict[str, Any]:
        """Retrieve historical OHLCV candles."""

    @abstractmethod
    def get_market_quotes(self, instrument_keys: list[str]) -> dict[str, Any]:
        """Retrieve latest market quotes."""

    @abstractmethod
    def get_order_status(self, order_id: str) -> dict[str, Any]:
        """Read status for an existing order."""

    @abstractmethod
    def get_portfolio_holdings(self) -> dict[str, Any]:
        """Read portfolio/holdings information."""
