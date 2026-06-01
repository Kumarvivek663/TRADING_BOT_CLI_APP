# Trading Bot — Binance Futures Testnet (USDT-M)

A clean, well-structured Python CLI application for placing futures orders on the
[Binance Futures Testnet](https://testnet.binancefuture.com).

---

## Features

| Feature | Details |
|---|---|
| Order types | `MARKET`, `LIMIT`, `STOP_MARKET` (bonus) |
| Sides | `BUY` / `SELL` |
| CLI | `argparse` with `place`, `status`, `ping` subcommands |
| Logging | Rotating file log (DEBUG) + console (WARNING) |
| Error handling | Validation errors, API errors, network failures |
| Credentials | Loaded from `.env` via `python-dotenv` |

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py           # package marker
│   ├── client.py             # BinanceFuturesClient — low-level HTTP + signing
│   ├── orders.py             # OrderManager — place & query orders
│   ├── validators.py         # Input validation (ValidationError)
│   └── logging_config.py     # Rotating file + console logger
├── cli.py                    # CLI entry point (argparse)
├── .env.example              # Credential template
├── requirements.txt
├── README.md
└── logs/
    └── trading_bot.log       # Auto-created on first run
```

---

## Setup

### 1. Get Testnet API Credentials

1. Go to [https://testnet.binancefuture.com](https://testnet.binancefuture.com).
2. Sign in / register (free).
3. Navigate to **Account → API Management**.
4. Click **Generate** to create a new key pair.
5. Copy the **API Key** and **API Secret**.

### 2. Create Your `.env` File

```bash
# From the project root:
cp .env.example .env
```

Edit `.env` and paste your credentials:

```env
BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here
```

> ⚠️ **Never commit your `.env` file to version control.**
> The `.gitignore` excludes it by default.

### 3. Install Dependencies

Python 3.9+ is recommended.

```bash
pip install -r requirements.txt
```

---

## Running the Bot

All commands are run from the **project root** directory (where `cli.py` lives).

### Check Connectivity

```bash
python cli.py ping
```

### Place a MARKET Order

```bash
# Buy 0.01 BTC at market price
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --qty 0.01

# Sell 0.01 BTC at market price
python cli.py place --symbol BTCUSDT --side SELL --type MARKET --qty 0.01
```

### Place a LIMIT Order

```bash
# Buy 0.01 BTC with a limit price of $65,000
python cli.py place --symbol BTCUSDT --side BUY --type LIMIT --qty 0.01 --price 65000

# Sell 0.01 BTC with a limit price of $75,000
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --qty 0.01 --price 75000
```

### Place a STOP_MARKET Order (Bonus)

A `STOP_MARKET` order triggers a market order when the price reaches `--stop-price`.
Useful for stop-loss protection.

```bash
# Stop-loss: sell 0.01 BTC if price drops to $60,000
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --qty 0.01 --stop-price 60000
```

### Query an Order's Status

```bash
python cli.py status --symbol BTCUSDT --order-id 4016865271
```

### View All Help

```bash
python cli.py --help
python cli.py place --help
python cli.py status --help
```

---

## Sample Output

```
  ┌─ ORDER REQUEST SUMMARY
  ────────────────────────────────────────────────────
  │  Symbol:               BTCUSDT
  │  Side:                 BUY
  │  Type:                 MARKET
  │  Quantity:             0.01
  └────────────────────────────────────────────────────

  ⏳ Sending order to Binance Futures Testnet…

  ┌─ ORDER RESPONSE
  ────────────────────────────────────────────────────
  │  Order ID:             4016865271
  │  Client Order ID:      xxx...
  │  Symbol:               BTCUSDT
  │  Side:                 BUY
  │  Type:                 MARKET
  │  Status:               FILLED
  │  Original Qty:         0.01
  │  Executed Qty:         0.01
  │  Avg Fill Price:       67843.50
  │  Limit Price:          N/A
  │  Stop Price:           N/A
  │  Time In Force:        GTC
  └────────────────────────────────────────────────────

  ✔ Order placed successfully! Order ID: 4016865271
```

---

## Log Files

Logs are written to `logs/trading_bot.log` (auto-created on first run).

Each line follows the format:
```
YYYY-MM-DD HH:MM:SS | LEVEL    | module.name | message
```

The log captures:
- All API request parameters (DEBUG)
- Full API response bodies (DEBUG)
- Order placement confirmation (INFO)
- Warnings and errors (WARNING / ERROR)

Log files from test runs are included in the `logs/` directory:
- `trading_bot.log` — contains a MARKET order and a LIMIT order run

---

## Assumptions

1. **Testnet only** — The base URL is hardcoded to `https://testnet.binancefuture.com`. Production use would require updating `TESTNET_BASE_URL` in `bot/client.py`.
2. **USDT-M Futures** — Only USDT-margined perpetual futures are targeted (`/fapi/v1/` endpoints).
3. **Hedge-mode not assumed** — Orders are placed without `positionSide`, which means one-way mode. If your testnet account uses hedge-mode, add `--position-side LONG/SHORT`.
4. **Quantity precision** — The bot sends whatever quantity you provide. Binance may reject orders that violate the symbol's `LOT_SIZE` filter; adjust your quantity accordingly.
5. **STOP_MARKET direction** — For a stop-loss SELL, the stop price must be **below** the current market price. For a stop-loss BUY (short protection), it must be **above**.
6. **No order book queries** — This bot only places and queries orders; it does not fetch prices or order books.

---

## Error Handling

| Error type | Behaviour |
|---|---|
| Invalid CLI input | `ValidationError` printed; non-zero exit |
| Binance API error | `APIError` with code + message printed; logged |
| Network failure | `ConnectionError` or `Timeout` message printed; logged |
| Unexpected errors | Stack trace logged to file; friendly message to console |

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for Binance REST API |
| `python-dotenv` | Load API keys from `.env` file |
| `colorama` | Cross-platform terminal colour output |
