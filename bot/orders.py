"""
orders.py — Order placement and management logic.

Provides OrderManager which uses BinanceFuturesClient to:
  - Place MARKET, LIMIT, and STOP_MARKET orders.
  - Query an existing order by ID.
  - Return normalised OrderResult dataclasses.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from bot.client import BinanceFuturesClient, APIError
from bot.logging_config import get_logger

logger = get_logger(__name__)

# Binance Futures order endpoint
_ORDER_ENDPOINT = "/fapi/v1/order"

# Time-in-force defaults
_TIF_LIMIT = "GTC"      # Good Till Cancelled


@dataclass
class OrderResult:
    """Normalised view of a Binance Futures order response."""

    order_id: int
    client_order_id: str
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str
    stop_price: str
    time_in_force: str
    raw: dict = field(repr=False)

    @classmethod
    def from_response(cls, data: dict) -> "OrderResult":
        return cls(
            order_id=data.get("orderId", 0),
            client_order_id=data.get("clientOrderId", ""),
            symbol=data.get("symbol", ""),
            side=data.get("side", ""),
            order_type=data.get("type", ""),
            status=data.get("status", ""),
            orig_qty=data.get("origQty", "0"),
            executed_qty=data.get("executedQty", "0"),
            avg_price=data.get("avgPrice", "0"),
            price=data.get("price", "0"),
            stop_price=data.get("stopPrice", "0"),
            time_in_force=data.get("timeInForce", ""),
            raw=data,
        )


class OrderManager:
    """
    High-level order operations on Binance Futures Testnet.

    Parameters
    ----------
    client : BinanceFuturesClient
        An initialised client instance.
    """

    def __init__(self, client: BinanceFuturesClient) -> None:
        self.client = client
        logger.debug("OrderManager initialised.")

    # ── Public API ────────────────────────────────────────────────────────────

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None = None,
        stop_price: float | None = None,
    ) -> OrderResult:
        """
        Place an order on Binance Futures Testnet.

        Parameters
        ----------
        symbol      : Trading pair (e.g. BTCUSDT).
        side        : BUY or SELL.
        order_type  : MARKET | LIMIT | STOP_MARKET.
        quantity    : Order size in base asset.
        price       : Limit price (required for LIMIT orders).
        stop_price  : Trigger price (required for STOP_MARKET orders).

        Returns
        -------
        OrderResult with normalised fields from the API response.

        Raises
        ------
        APIError        : On Binance API-level errors.
        requests.ConnectionError / Timeout : On network failures.
        """
        params = self._build_params(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
        )

        logger.info(
            "Placing %s %s order | symbol=%s qty=%s price=%s stopPrice=%s",
            side,
            order_type,
            symbol,
            quantity,
            price,
            stop_price,
        )

        try:
            response: dict[str, Any] = self.client.signed_post(
                _ORDER_ENDPOINT, params
            )
        except APIError:
            logger.exception("API error while placing order.")
            raise
        except Exception:
            logger.exception("Unexpected error while placing order.")
            raise

        result = OrderResult.from_response(response)
        logger.info(
            "Order placed successfully | orderId=%s status=%s executedQty=%s",
            result.order_id,
            result.status,
            result.executed_qty,
        )
        return result

    def get_order_status(self, symbol: str, order_id: int) -> OrderResult:
        """
        Query the status of an existing order.

        Parameters
        ----------
        symbol   : Trading pair (e.g. BTCUSDT).
        order_id : Binance order ID returned when placing the order.

        Returns
        -------
        OrderResult with current status fields.
        """
        params = {"symbol": symbol, "orderId": order_id}
        logger.info("Querying order status | symbol=%s orderId=%s", symbol, order_id)

        try:
            response: dict[str, Any] = self.client.signed_get(
                _ORDER_ENDPOINT, params
            )
        except APIError:
            logger.exception("API error while querying order status.")
            raise
        except Exception:
            logger.exception("Unexpected error while querying order.")
            raise

        result = OrderResult.from_response(response)
        logger.info(
            "Order status retrieved | orderId=%s status=%s",
            result.order_id,
            result.status,
        )
        return result

    # ── Private helpers ───────────────────────────────────────────────────────

    @staticmethod
    def _build_params(
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: float | None,
        stop_price: float | None,
    ) -> dict:
        """
        Construct the parameter dict for the POST /fapi/v1/order endpoint.

        Binance Futures order type mapping:
        - MARKET      → type=MARKET
        - LIMIT        → type=LIMIT, timeInForce=GTC, price=<value>
        - STOP_MARKET  → type=STOP_MARKET, stopPrice=<value>
        """
        params: dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            params["price"] = price
            params["timeInForce"] = _TIF_LIMIT

        elif order_type == "STOP_MARKET":
            params["stopPrice"] = stop_price

        logger.debug("Built order params: %s", params)
        return params
