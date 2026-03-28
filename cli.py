from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal

from bot.client import BinanceAPIError, BinanceFuturesClient, BinanceNetworkError, OrderRequest
from bot.logging_config import setup_logging
from bot.orders import format_order_report, place_and_report
from bot.validators import (
    normalize_order_type,
    normalize_side,
    normalize_symbol,
    parse_positive_decimal,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Simplified Binance Futures Testnet trading bot",
    )

    parser.add_argument("--api-key", default=os.getenv("BINANCE_API_KEY"), help="Binance API key")
    parser.add_argument(
        "--api-secret", default=os.getenv("BINANCE_API_SECRET"), help="Binance API secret"
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("BINANCE_FUTURES_BASE_URL", "https://testnet.binancefuture.com"),
        help="Binance Futures base URL",
    )
    parser.add_argument(
        "--log-file",
        default=os.getenv("BOT_LOG_FILE", "logs/trading_bot.log"),
        help="Path for the application log file",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    place = subparsers.add_parser("place", help="Place a new futures order")
    place.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    place.add_argument("--side", required=True, help="BUY or SELL")
    place.add_argument("--type", required=True, dest="order_type", help="MARKET or LIMIT")
    place.add_argument("--quantity", required=True, help="Order quantity")
    place.add_argument("--price", help="Limit price (required for LIMIT orders)")
    place.add_argument(
        "--time-in-force",
        default="GTC",
        help="Time in force for LIMIT orders (default: GTC)",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    setup_logging(args.log_file)

    if not args.api_key or not args.api_secret:
        parser.error("API key and secret are required. Use --api-key/--api-secret or env vars.")

    try:
        symbol = normalize_symbol(args.symbol)
        side = normalize_side(args.side)
        order_type = normalize_order_type(args.order_type)
        quantity = parse_positive_decimal(args.quantity, "quantity")
        price = None

        if order_type == "LIMIT":
            if not args.price:
                raise ValueError("price is required for LIMIT orders.")
            price = parse_positive_decimal(args.price, "price")
        elif args.price is not None:
            # Friendly warning, because humans love typing extra knobs.
            print("Warning: price was provided for a MARKET order and will be ignored.")

        client = BinanceFuturesClient(
            api_key=args.api_key,
            api_secret=args.api_secret,
            base_url=args.base_url,
        )

        order = OrderRequest(
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            time_in_force=args.time_in_force.upper(),
        )

        response = place_and_report(client, order)
        print(format_order_report(order, response))
        return 0

    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    except BinanceAPIError as exc:
        print(f"Binance API error: {exc}", file=sys.stderr)
        return 3
    except BinanceNetworkError as exc:
        print(f"Network error: {exc}", file=sys.stderr)
        return 4
    except KeyboardInterrupt:
        print("Cancelled by user.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
