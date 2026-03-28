from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation


SYMBOL_RE = re.compile(r"^[A-Z0-9]{5,20}$")


def normalize_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not SYMBOL_RE.match(symbol):
        raise ValueError(
            "Invalid symbol. Use an uppercase futures symbol like BTCUSDT or ETHUSDT."
        )
    return symbol


def normalize_side(side: str) -> str:
    side = side.strip().upper()
    if side not in {"BUY", "SELL"}:
        raise ValueError("Invalid side. Use BUY or SELL.")
    return side


def normalize_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in {"MARKET", "LIMIT"}:
        raise ValueError("Invalid order type. Use MARKET or LIMIT.")
    return order_type


def parse_positive_decimal(raw_value: str, field_name: str) -> Decimal:
    try:
        value = Decimal(raw_value)
    except (InvalidOperation, TypeError) as exc:
        raise ValueError(f"{field_name} must be a valid decimal number.") from exc

    if value <= 0:
        raise ValueError(f"{field_name} must be greater than 0.")
    return value
