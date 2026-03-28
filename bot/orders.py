from __future__ import annotations

import logging
from dataclasses import asdict
from typing import Any

from .client import BinanceFuturesClient, OrderRequest

logger = logging.getLogger(__name__)


def summarize_request(order: OrderRequest) -> str:
    details = [
        f"symbol={order.symbol}",
        f"side={order.side}",
        f"type={order.order_type}",
        f"quantity={order.quantity}",
    ]
    if order.price is not None:
        details.append(f"price={order.price}")
    details.append(f"timeInForce={order.time_in_force}")
    return ", ".join(details)


def place_and_report(client: BinanceFuturesClient, order: OrderRequest) -> dict[str, Any]:
    logger.info("Placing order: %s", summarize_request(order))
    raw_response = client.place_order(order)

    # MARKET orders can return a RESULT payload directly; LIMIT orders often need a query.
    order_id = raw_response.get("orderId")
    enriched = dict(raw_response)

    if order_id is not None:
        try:
            queried = client.query_order(order.symbol, int(order_id))
            enriched.update(
                {
                    "status": queried.get("status", enriched.get("status")),
                    "executedQty": queried.get("executedQty", enriched.get("executedQty")),
                    "avgPrice": queried.get("avgPrice", enriched.get("avgPrice")),
                    "orderId": queried.get("orderId", enriched.get("orderId")),
                }
            )
        except Exception as exc:
            logger.warning("Could not query order %s after placement: %s", order_id, exc)

    return enriched


def format_order_report(order: OrderRequest, response: dict[str, Any]) -> str:
    lines = [
        "Order request summary",
        f"  symbol      : {order.symbol}",
        f"  side        : {order.side}",
        f"  type        : {order.order_type}",
        f"  quantity    : {order.quantity}",
    ]
    if order.price is not None:
        lines.append(f"  price       : {order.price}")
    lines.extend(
        [
            "",
            "Order response details",
            f"  orderId     : {response.get('orderId', 'N/A')}",
            f"  status      : {response.get('status', 'N/A')}",
            f"  executedQty : {response.get('executedQty', 'N/A')}",
            f"  avgPrice    : {response.get('avgPrice', 'N/A')}",
        ]
    )

    success = response.get("status") in {"NEW", "FILLED", "PARTIALLY_FILLED"}
    lines.extend(
        [
            "",
            f"Result      : {'SUCCESS' if success else 'UNKNOWN'}",
        ]
    )
    return "\n".join(lines)
