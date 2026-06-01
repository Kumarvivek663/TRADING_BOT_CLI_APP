"""
client.py — Low-level Binance Futures Testnet REST client.

Responsibilities:
- Load API credentials from environment / .env file.
- Sign every private request with HMAC-SHA256.
- Wrap requests.Session to provide get/post helpers.
- Raise APIError on non-2xx responses or exchange error payloads.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import time
from typing import Any
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

from bot.logging_config import get_logger

load_dotenv()  # Load .env if present

logger = get_logger(__name__)

TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class APIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, status_code: int, code: int, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(f"[HTTP {status_code}] Binance API error {code}: {message}")


class BinanceFuturesClient:
    """
    Thin wrapper around requests.Session targeting Binance Futures Testnet.

    Usage
    -----
    client = BinanceFuturesClient()          # reads from env vars
    client = BinanceFuturesClient(api_key=..., api_secret=...)
    """

    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = TESTNET_BASE_URL,
        timeout: int = 15,
    ) -> None:
        self.api_key: str = api_key or os.getenv("BINANCE_API_KEY", "")
        self.api_secret: str = api_secret or os.getenv("BINANCE_API_SECRET", "")
        self.base_url: str = base_url.rstrip("/")
        self.timeout: int = timeout

        if not self.api_key or not self.api_secret:
            logger.warning(
                "BINANCE_API_KEY or BINANCE_API_SECRET is not set. "
                "Signed endpoints will fail."
            )

        self._session = requests.Session()
        self._session.headers.update(
            {
                "X-MBX-APIKEY": self.api_key,
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            }
        )
        logger.debug("BinanceFuturesClient initialised. base_url=%s", self.base_url)

    # ── Signing ───────────────────────────────────────────────────────────────

    def _sign(self, params: dict) -> dict:
        """Add timestamp and HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    # ── Raw HTTP helpers ──────────────────────────────────────────────────────

    def _handle_response(self, response: requests.Response) -> Any:
        """Parse JSON and raise APIError on failure."""
        logger.debug(
            "HTTP %s %s → status %d | body: %s",
            response.request.method,
            response.url,
            response.status_code,
            response.text[:2000],  # truncate very large payloads in logs
        )

        try:
            data = response.json()
        except ValueError:
            response.raise_for_status()
            return response.text

        # Binance wraps errors as {"code": -XXXX, "msg": "..."}
        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise APIError(
                status_code=response.status_code,
                code=data.get("code", 0),
                message=data.get("msg", "Unknown error"),
            )

        if not response.ok:
            raise APIError(
                status_code=response.status_code,
                code=response.status_code,
                message=response.text,
            )

        return data

    def get(self, path: str, params: dict | None = None) -> Any:
        """Unsigned GET request (public endpoints)."""
        url = f"{self.base_url}{path}"
        logger.debug("GET %s params=%s", url, params)
        resp = self._session.get(url, params=params or {}, timeout=self.timeout)
        return self._handle_response(resp)

    def signed_get(self, path: str, params: dict | None = None) -> Any:
        """Signed GET request (private endpoints)."""
        params = self._sign(params or {})
        url = f"{self.base_url}{path}"
        logger.debug("SIGNED GET %s params=%s", url, params)
        resp = self._session.get(url, params=params, timeout=self.timeout)
        return self._handle_response(resp)

    def signed_post(self, path: str, params: dict | None = None) -> Any:
        """Signed POST request (private endpoints)."""
        params = self._sign(params or {})
        url = f"{self.base_url}{path}"
        logger.debug("SIGNED POST %s params=%s", url, params)
        resp = self._session.post(url, data=params, timeout=self.timeout)
        return self._handle_response(resp)

    def ping(self) -> bool:
        """Check connectivity. Returns True if the server is reachable."""
        try:
            self.get("/fapi/v1/ping")
            logger.debug("Ping successful.")
            return True
        except Exception as exc:
            logger.warning("Ping failed: %s", exc)
            return False
