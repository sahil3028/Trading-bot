# Simplified Binance Futures Testnet Trading Bot

A small Python CLI app that places **MARKET** and **LIMIT** orders on Binance USDⓈ-M Futures Testnet, with input validation, logging, and error handling.

## What it does

- Places **BUY** and **SELL** orders
- Supports **MARKET** and **LIMIT**
- Validates CLI input
- Logs requests, responses, and errors to a file
- Prints a compact order summary and response report

## Project structure

```text
trading_bot/
  bot/
    __init__.py
    client.py
    orders.py
    validators.py
    logging_config.py
  cli.py
  requirements.txt
  sample_logs/
    market_order.log
    limit_order.log
```

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Export your Binance Futures Testnet credentials:

```bash
export BINANCE_API_KEY="your_testnet_key"
export BINANCE_API_SECRET="your_testnet_secret"
```

On Windows PowerShell:

```powershell
$env:BINANCE_API_KEY="your_testnet_key"
$env:BINANCE_API_SECRET="your_testnet_secret"
```

## Base URL

The app defaults to:

```text
https://testnet.binancefuture.com
```

That matches the task brief. Binance's official docs also show a futures testnet base URL of `https://demo-fapi.binance.com`, so the app keeps the base URL configurable in case Binance shifts things around again, because apparently stability is optional in exchange infrastructure.

## Run examples

Place a MARKET order:

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

Place a LIMIT order:

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

Custom log file:

```bash
python cli.py --log-file logs/bot.log place --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3000
```

## Assumptions

- One-way mode is used, so `positionSide` is omitted.
- LIMIT orders use `GTC` by default.
- MARKET orders use `newOrderRespType=RESULT` for richer response details.
- The app queries the placed order after submission when possible to surface `status`, `executedQty`, and `avgPrice`.

## Logging

Logs are written to `logs/trading_bot.log` by default.

Included sample logs:

- `sample_logs/market_order.log`
- `sample_logs/limit_order.log`

Those files are examples of the expected log format. Replace them with live logs from your own testnet run before submission if your evaluator requires proof of execution, because humans do love asking for evidence after they hand you an API and walk away.

## Notes

- Only use this on Binance Futures Testnet.
- Do not hardcode credentials into source control.
- A failed or delayed query can happen if the order is still being processed, so the app logs a warning instead of crashing.
