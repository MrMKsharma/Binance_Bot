# Binance Futures Trading Bot

A production-ready Python CLI application for placing **market** and **limit** orders on the **Binance Futures Testnet (USDT-M)**, with comprehensive logging, input validation, and error handling.

---

## Features

- ✅ Place **MARKET** orders (BUY / SELL)
- ✅ Place **LIMIT** orders (BUY / SELL)
- ✅ CLI interface with order confirmation prompts
- ✅ Interactive mode for multiple orders in a single session
- ✅ Comprehensive input validation (symbol, side, quantity, price)
- ✅ Dual-file logging – `app.log` (all events) + `orders.log` (trades only)
- ✅ Rotating log files (10 MB / 5 backups)
- ✅ Robust error handling with custom exception hierarchy
- ✅ Account information retrieval
- ✅ Order status checking and cancellation
- ✅ In-session order history tracking

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| pip | latest |
| Binance Futures Testnet account | — |

---

## Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd trading_bot
```

### 2. Create and activate a virtual environment

```bash
# Create
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (macOS / Linux)
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure credentials

```bash
# Copy the example file
copy .env.example .env        # Windows
cp .env.example .env          # macOS / Linux

# Edit .env and add your real Binance Testnet API credentials
```

### Getting Binance Testnet Credentials

1. Visit **https://testnet.binancefuture.com**
2. Log in or register a new account
3. Navigate to **Account → API Management**
4. Create a new API key with **Futures** permissions
5. Copy the **API Key** and **Secret Key** into your `.env` file

---

## Usage

### Place a Market Order

```bash
python cli.py place-order --symbol BTCUSDT --side BUY --order-type MARKET --quantity 0.001
```

### Place a Limit Order

```bash
python cli.py place-order --symbol ETHUSDT --side SELL --order-type LIMIT --quantity 0.1 --price 2000
```

### Interactive Mode

```bash
python cli.py interactive
```

In interactive mode you can:
1. Place Market Orders
2. Place Limit Orders
3. View Account Info
4. Check Order Status
5. View Session Order History
6. Exit

### View Account Information

```bash
python cli.py info
```

### Check Order Status

```bash
python cli.py status --symbol BTCUSDT --order-id 1234567890
```

### Cancel an Order

```bash
python cli.py cancel --symbol BTCUSDT --order-id 1234567890
```

### Help

```bash
python cli.py --help
python cli.py place-order --help
```

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py              # Package exports
│   ├── client.py                # Binance API client (auth, signing, HTTP)
│   ├── orders.py                # Order management & history
│   ├── validators.py            # Input validation
│   ├── exceptions.py            # Custom exception hierarchy
│   └── logging_config.py        # Logging configuration
├── cli.py                       # CLI entry point (Click)
├── requirements.txt             # Python dependencies
├── .env.example                 # Example environment variables
├── .gitignore                   # Git ignore rules
├── README.md                    # This file
└── logs/                        # Generated at runtime
    ├── app.log                  # Application-wide logs
    └── orders.log               # Order-specific logs
```

---

## Architecture

```
┌─────────────────────────────────────────────┐
│            CLI Layer  (cli.py)              │
│  • Parse arguments / menus                  │
│  • Display formatted tables                 │
│  • User confirmation prompts                │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────┴───────────────────────────┐
│    Business Logic Layer  (orders.py)        │
│  • Order construction & history             │
│  • Response formatting                      │
│  • Dedicated order logging                  │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────┴───────────────────────────┐
│     Validation Layer  (validators.py)       │
│  • Symbol / side / type / qty / price       │
│  • Aggregated validate_all()                │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────┴───────────────────────────┐
│       API Client Layer  (client.py)         │
│  • HMAC-SHA256 signing                      │
│  • HTTP session management                  │
│  • Response parsing & error translation     │
└─────────────────┬───────────────────────────┘
                  │
         ┌────────┴────────┐
         │   Binance API   │
         │   (Testnet)     │
         └─────────────────┘
```

---

## Configuration

### Environment Variables (`.env`)

| Variable | Required | Description |
|---|---|---|
| `BINANCE_API_KEY` | ✅ | Your Binance Testnet API key |
| `BINANCE_API_SECRET` | ✅ | Your Binance Testnet API secret |
| `BINANCE_TESTNET_URL` | ❌ | Override the testnet URL (default: `https://testnet.binancefuture.com`) |
| `LOG_LEVEL` | ❌ | Console log level (default: `INFO`) |

### Logging

| File | Level | Description |
|---|---|---|
| `logs/app.log` | DEBUG | All application events |
| `logs/orders.log` | INFO | Trade placements only |

Both files rotate at **10 MB** with up to **5** backups.

---

## Error Handling

The bot handles all of the following gracefully:

| Error Type | Description |
|---|---|
| `ValidationError` | Invalid symbol, side, quantity, or price |
| `AuthenticationError` | Missing or invalid API credentials |
| `NetworkError` | Connection failures or timeouts |
| `APIError` | Binance API error responses |
| `OrderPlacementError` | General order placement failures |

Every error is:
- Displayed to the user with a clear message
- Logged to `logs/app.log` with full context

---

## Sample Output

### Market Order

```
============================================================
  ORDER REQUEST SUMMARY
============================================================
+-----------+--------------+
| Parameter | Value        |
+-----------+--------------+
| Symbol    | BTCUSDT      |
| Side      | BUY          |
| Order Type| MARKET       |
| Quantity  | 0.001        |
| Price     | Market Price |
+-----------+--------------+

Proceed with order placement? [y/N]: y

============================================================
  ORDER RESPONSE
============================================================
+----------------+------------------+
| Field          | Value            |
+----------------+------------------+
| Order ID       | 1234567890       |
| Status         | FILLED           |
| Symbol         | BTCUSDT          |
| Side           | BUY              |
| Type           | MARKET           |
| Quantity       | 0.001            |
| Executed Qty   | 0.001            |
| Average Price  | 95000.00         |
| Price          | 0                |
| Time In Force  | GTC              |
+----------------+------------------+

============================================================
  ✓ Order placed successfully!
  Order ID: 1234567890
============================================================
```

---

## Assumptions

1. Binance Futures Testnet is available and accessible
2. API credentials are correctly configured with Futures permissions
3. USDT-M trading pairs (e.g. BTCUSDT, ETHUSDT) are available on testnet
4. Network connectivity is stable
5. System clock is reasonably synchronised (±5 s via `recvWindow`)

## Limitations

- **Testnet only** – switching to mainnet requires changing the base URL and using live credentials
- No position tracking or P&L calculations
- Synchronous order placement (no async/websocket streaming)
- In-memory order history (resets on restart)

---

## Future Enhancements

- Stop-Loss / Take-Profit orders
- OCO (One-Cancels-Other) orders
- WebSocket streaming for real-time updates
- Database-backed order history
- Web dashboard (Flask / FastAPI)
- Docker containerisation

---

## Troubleshooting

### "Missing API credentials"
- Ensure `.env` file exists in the `trading_bot/` directory
- Verify `BINANCE_API_KEY` and `BINANCE_API_SECRET` are set

### "Invalid API credentials" (HTTP 401)
- Double-check credentials were copied correctly (no leading/trailing spaces)
- Ensure the API key has **Futures** permissions enabled

### "Network connection error"
- Check internet connectivity
- Verify `https://testnet.binancefuture.com` is reachable
- Check firewall / proxy settings

### "Validation Error"
- Symbol must be uppercase alphanumeric (e.g. `BTCUSDT`)
- Quantity must be ≥ 0.001
- LIMIT orders **require** a price

### Debugging
- Review `logs/app.log` for detailed trace with DEBUG-level entries
- Review `logs/orders.log` for trade-specific records

---

## License

MIT License - feel free to use and modify.

---

## Author

**Manish Sharma**  
LinkedIn: [manishsharma31](https://www.linkedin.com/in/manishsharma31/)

