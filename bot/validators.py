"""
validators.py — Input validation for CLI arguments.

All validators return the cleaned/typed value on success or raise
ValidationError with a descriptive message on failure.
"""

from __future__ import annotations

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}


class ValidationError(ValueError):
    """Raised when user-supplied input fails validation."""


# ── Individual validators ─────────────────────────────────────────────────────

def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise the trading symbol.

    Rules:
    - Must be a non-empty string.
    - Converted to uppercase (e.g. btcusdt → BTCUSDT).
    - Must contain only alphanumeric characters.
    """
    if not symbol or not isinstance(symbol, str):
        raise ValidationError("Symbol must be a non-empty string.")

    symbol = symbol.strip().upper()

    if not symbol.isalnum():
        raise ValidationError(
            f"Symbol '{symbol}' contains invalid characters. "
            "Only letters and digits are allowed (e.g. BTCUSDT)."
        )

    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side.

    Accepted values (case-insensitive): BUY, SELL.
    """
    if not side or not isinstance(side, str):
        raise ValidationError("Side must be a non-empty string.")

    side = side.strip().upper()

    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )

    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Accepted values (case-insensitive): MARKET, LIMIT, STOP_MARKET.
    """
    if not order_type or not isinstance(order_type, str):
        raise ValidationError("Order type must be a non-empty string.")

    order_type = order_type.strip().upper()

    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. "
            f"Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )

    return order_type


def validate_quantity(qty: str | float) -> float:
    """
    Validate order quantity.

    Rules:
    - Must be a positive number.
    - Accepts string or numeric input.
    """
    try:
        qty_float = float(qty)
    except (TypeError, ValueError):
        raise ValidationError(
            f"Quantity '{qty}' is not a valid number. "
            "Please provide a positive numeric value (e.g. 0.01)."
        )

    if qty_float <= 0:
        raise ValidationError(
            f"Quantity must be greater than 0, got {qty_float}."
        )

    return qty_float


def validate_price(
    price: str | float | None,
    order_type: str,
    field_name: str = "price",
) -> float | None:
    """
    Validate limit/stop price.

    Rules:
    - Required for LIMIT orders; optional for STOP_MARKET.
    - Must not be provided (or is ignored) for plain MARKET orders.
    - Must be a positive number when provided.
    """
    order_type = order_type.upper()

    if order_type == "MARKET":
        # Price is irrelevant for pure MARKET orders; silently ignore.
        return None

    if order_type == "LIMIT" and price is None:
        raise ValidationError(
            "A price is required for LIMIT orders. "
            "Use --price <value>."
        )

    if order_type == "STOP_MARKET" and price is None:
        raise ValidationError(
            "A stop price is required for STOP_MARKET orders. "
            "Use --stop-price <value>."
        )

    try:
        price_float = float(price)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValidationError(
            f"{field_name.capitalize()} '{price}' is not a valid number. "
            "Please provide a positive numeric value (e.g. 30000.5)."
        )

    if price_float <= 0:
        raise ValidationError(
            f"{field_name.capitalize()} must be greater than 0, got {price_float}."
        )

    return price_float


# ── Composite validator ───────────────────────────────────────────────────────

def validate_order_params(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str | float,
    price: str | float | None = None,
    stop_price: str | float | None = None,
) -> dict:
    """
    Run all validators and return a dict of clean typed values.

    Raises ValidationError on the first failure.
    """
    clean_symbol = validate_symbol(symbol)
    clean_side = validate_side(side)
    clean_type = validate_order_type(order_type)
    clean_qty = validate_quantity(quantity)

    # Validate price based on order type
    if clean_type == "LIMIT":
        clean_price = validate_price(price, clean_type, "price")
        clean_stop_price = None
    elif clean_type == "STOP_MARKET":
        clean_price = None
        clean_stop_price = validate_price(stop_price, clean_type, "stop_price")
    else:  # MARKET
        clean_price = None
        clean_stop_price = None

    return {
        "symbol": clean_symbol,
        "side": clean_side,
        "order_type": clean_type,
        "quantity": clean_qty,
        "price": clean_price,
        "stop_price": clean_stop_price,
    }
