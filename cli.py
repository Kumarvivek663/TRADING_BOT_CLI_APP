"""
cli.py — Command-Line Interface entry point for the Trading Bot.

Subcommands
-----------
  place   Place a new order (MARKET / LIMIT / STOP_MARKET).
  status  Query an existing order by order ID.
  ping    Check connectivity to Binance Futures Testnet.

Usage examples
--------------
  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --qty 0.01
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --qty 0.01 --price 70000
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 65000
  python cli.py status --symbol BTCUSDT --order-id 123456789
  python cli.py ping
"""

from __future__ import annotations

import argparse
import sys
import io

# ── Force UTF-8 output on Windows to handle Unicode symbols ──────────────────
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

import requests

# ── Optional colour support (degrades gracefully if colorama is absent) ───────
try:
    import colorama
    from colorama import Fore, Style

    colorama.init(autoreset=True)

    def _ok(msg: str) -> str:  # noqa: E306
        return f"{Fore.GREEN}{msg}{Style.RESET_ALL}"

    def _err(msg: str) -> str:
        return f"{Fore.RED}{msg}{Style.RESET_ALL}"

    def _warn(msg: str) -> str:
        return f"{Fore.YELLOW}{msg}{Style.RESET_ALL}"

    def _bold(msg: str) -> str:
        return f"{Style.BRIGHT}{msg}{Style.RESET_ALL}"

    def _cyan(msg: str) -> str:
        return f"{Fore.CYAN}{msg}{Style.RESET_ALL}"

except ImportError:
    def _ok(msg: str) -> str:
        return msg

    def _err(msg: str) -> str:
        return msg

    def _warn(msg: str) -> str:
        return msg

    def _bold(msg: str) -> str:
        return msg

    def _cyan(msg: str) -> str:
        return msg


# ── Local imports ─────────────────────────────────────────────────────────────
from bot.client import BinanceFuturesClient, APIError
from bot.logging_config import get_logger
from bot.orders import OrderManager, OrderResult
from bot.validators import ValidationError, validate_order_params

logger = get_logger(__name__)

# ── Pretty-print helpers ──────────────────────────────────────────────────────

_DIVIDER = "─" * 52


def _header(title: str) -> None:
    print()
    print(_bold(_cyan(f"  ┌─ {title} ")))
    print(_bold(_cyan(f"  {_DIVIDER}")))


def _row(label: str, value: str) -> None:
    print(f"  │  {_bold(label + ':'): <22} {value}")


def _footer() -> None:
    print(_bold(_cyan(f"  └{_DIVIDER}")))
    print()


def _print_order_summary(params: dict) -> None:
    """Print the request summary before sending to the API."""
    _header("ORDER REQUEST SUMMARY")
    _row("Symbol", params["symbol"])
    _row("Side", params["side"])
    _row("Type", params["order_type"])
    _row("Quantity", str(params["quantity"]))
    if params.get("price"):
        _row("Limit Price", str(params["price"]))
    if params.get("stop_price"):
        _row("Stop Price", str(params["stop_price"]))
    _footer()


def _print_order_result(result: OrderResult) -> None:
    """Print the normalised order response."""
    status_display = (
        _ok(result.status)
        if result.status in ("FILLED", "NEW", "PARTIALLY_FILLED")
        else _warn(result.status)
    )

    _header("ORDER RESPONSE")
    _row("Order ID", str(result.order_id))
    _row("Client Order ID", result.client_order_id)
    _row("Symbol", result.symbol)
    _row("Side", result.side)
    _row("Type", result.order_type)
    _row("Status", status_display)
    _row("Original Qty", result.orig_qty)
    _row("Executed Qty", result.executed_qty)
    _row("Avg Fill Price", result.avg_price if result.avg_price != "0" else "N/A")
    _row("Limit Price", result.price if result.price != "0" else "N/A")
    _row("Stop Price", result.stop_price if result.stop_price != "0" else "N/A")
    _row("Time In Force", result.time_in_force or "N/A")
    _footer()


# ── Subcommand handlers ───────────────────────────────────────────────────────

def cmd_place(args: argparse.Namespace, manager: OrderManager) -> int:
    """Handle the 'place' subcommand."""
    # ── 1. Validate input ─────────────────────────────────────────────────────
    try:
        params = validate_order_params(
            symbol=args.symbol,
            side=args.side,
            order_type=args.type,
            quantity=args.qty,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        print(_err(f"\n  [ERROR] Validation error: {exc}\n"))
        logger.error("Validation error: %s", exc)
        return 1

    # ── 2. Display summary ────────────────────────────────────────────────────
    _print_order_summary(params)

    # ── 3. Place order ────────────────────────────────────────────────────────
    print(_cyan("  >> Sending order to Binance Futures Testnet..."))
    try:
        result = manager.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params["price"],
            stop_price=params["stop_price"],
        )
    except ValidationError as exc:
        print(_err(f"\n  [ERROR] Validation error: {exc}\n"))
        logger.error("Validation error during place_order: %s", exc)
        return 1
    except APIError as exc:
        print(_err(f"\n  [ERROR] API error [{exc.code}]: {exc.message}\n"))
        logger.error("APIError: %s", exc)
        return 1
    except requests.exceptions.ConnectionError:
        print(_err("\n  [ERROR] Network error: Could not connect to Binance Futures Testnet.\n"))
        logger.error("ConnectionError while placing order.")
        return 1
    except requests.exceptions.Timeout:
        print(_err("\n  [ERROR] Request timed out. The exchange may be busy.\n"))
        logger.error("Timeout while placing order.")
        return 1
    except Exception as exc:
        print(_err(f"\n  [ERROR] Unexpected error: {exc}\n"))
        logger.exception("Unexpected error in cmd_place.")
        return 1

    # ── 4. Display result ─────────────────────────────────────────────────────
    _print_order_result(result)
    print(_ok(f"  [OK] Order placed successfully! Order ID: {result.order_id}\n"))
    return 0


def cmd_status(args: argparse.Namespace, manager: OrderManager) -> int:
    """Handle the 'status' subcommand."""
    symbol = args.symbol.strip().upper()
    order_id = args.order_id

    print(_cyan(f"\n  >> Querying order {order_id} for {symbol}..."))
    try:
        result = manager.get_order_status(symbol, order_id)
    except APIError as exc:
        print(_err(f"\n  [ERROR] API error [{exc.code}]: {exc.message}\n"))
        logger.error("APIError in status query: %s", exc)
        return 1
    except requests.exceptions.ConnectionError:
        print(_err("\n  [ERROR] Network error: Could not connect to Binance Futures Testnet.\n"))
        logger.error("ConnectionError during status query.")
        return 1
    except Exception as exc:
        print(_err(f"\n  [ERROR] Unexpected error: {exc}\n"))
        logger.exception("Unexpected error in cmd_status.")
        return 1

    _print_order_result(result)
    return 0


def cmd_ping(_args: argparse.Namespace, client: BinanceFuturesClient) -> int:
    """Handle the 'ping' subcommand."""
    print(_cyan("\n  >> Pinging Binance Futures Testnet..."))
    if client.ping():
        print(_ok("  [OK] Connection successful!\n"))
        return 0
    else:
        print(_err("  [FAIL] Connection failed. Check your network or the testnet URL.\n"))
        return 1


# ── Argument parser ───────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description=(
            "Binance Futures Testnet Trading Bot\n"
            "Place MARKET, LIMIT, or STOP_MARKET orders on USDT-M futures."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python cli.py ping\n"
            "  python cli.py place --symbol BTCUSDT --side BUY  --type MARKET --qty 0.01\n"
            "  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT  --qty 0.01 --price 70000\n"
            "  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 65000\n"
            "  python cli.py status --symbol BTCUSDT --order-id 123456789\n"
        ),
    )

    subparsers = parser.add_subparsers(dest="command", metavar="<command>")
    subparsers.required = True

    # ── place ─────────────────────────────────────────────────────────────────
    place_parser = subparsers.add_parser(
        "place",
        help="Place a new futures order.",
        description="Place a MARKET, LIMIT, or STOP_MARKET order on Binance Futures Testnet.",
    )
    place_parser.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol (e.g. BTCUSDT).",
    )
    place_parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL", "buy", "sell"],
        metavar="SIDE",
        help="Order side: BUY or SELL.",
    )
    place_parser.add_argument(
        "--type", "-t",
        required=True,
        dest="type",
        choices=["MARKET", "LIMIT", "STOP_MARKET", "market", "limit", "stop_market"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET.",
    )
    place_parser.add_argument(
        "--qty", "-q",
        required=True,
        metavar="QTY",
        help="Order quantity in base asset (e.g. 0.01 for 0.01 BTC).",
    )
    place_parser.add_argument(
        "--price", "-p",
        default=None,
        metavar="PRICE",
        help="Limit price (required for LIMIT orders).",
    )
    place_parser.add_argument(
        "--stop-price",
        default=None,
        metavar="STOP_PRICE",
        dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET orders).",
    )

    # ── status ────────────────────────────────────────────────────────────────
    status_parser = subparsers.add_parser(
        "status",
        help="Query the status of an existing order.",
    )
    status_parser.add_argument(
        "--symbol", "-s",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol (e.g. BTCUSDT).",
    )
    status_parser.add_argument(
        "--order-id",
        required=True,
        type=int,
        metavar="ORDER_ID",
        dest="order_id",
        help="Binance order ID to query.",
    )

    # ── ping ──────────────────────────────────────────────────────────────────
    subparsers.add_parser(
        "ping",
        help="Check connectivity to Binance Futures Testnet.",
    )

    return parser


# ── Entry point ───────────────────────────────────────────────────────────────

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    logger.debug("CLI invoked with args: %s", vars(args))

    # Initialise shared client + manager
    client = BinanceFuturesClient()
    manager = OrderManager(client)

    # Dispatch
    if args.command == "place":
        exit_code = cmd_place(args, manager)
    elif args.command == "status":
        exit_code = cmd_status(args, manager)
    elif args.command == "ping":
        exit_code = cmd_ping(args, client)
    else:
        parser.print_help()
        exit_code = 1

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
