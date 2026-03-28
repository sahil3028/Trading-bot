from __future__ import annotations

import hashlib
import hmac
import json
import logging
import time
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode, quote

import requests


import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class BinanceAPIError(RuntimeError):
    pass


class BinanceNetworkError(RuntimeError):
    pass


@dataclass(slots=True)
class OrderRequest:
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    time_in_force: str = "GTC"


class BinanceFuturesClient:
    def __init__(
        self,
        api_key: str | None = None,
        api_secret: str | None = None,
        base_url: str = "https://testnet.binancefuture.com",
        recv_window: int = 5000,
        timeout: int = 15,
    ) -> None:
        self.api_key = (api_key or os.getenv("API_KEY")).strip()
        self.api_secret = (api_secret or os.getenv("API_SECRET")).strip()
        self.base_url = base_url.rstrip("/")
        self.recv_window = recv_window
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign_params(self, params: dict[str, Any]) -> tuple[str, str]:
        # Binance signs the URL-encoded query string with HMAC SHA256.
        query_string = urlencode(params, doseq=True, quote_via=quote, safe="")
        signature = hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return query_string, signature

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> Any:
        params = dict(params or {})
        url = f"{self.base_url}{path}"

        if signed:
            params.setdefault("recvWindow", self.recv_window)
            params.setdefault("timestamp", self._timestamp())
            query_string, signature = self._sign_params(params)
            payload = f"{query_string}&signature={signature}"
        else:
            payload = urlencode(params, doseq=True, quote_via=quote, safe="") if params else ""

        full_url = f"{url}?{payload}" if payload else url
        logger.info("API request: %s %s", method.upper(), full_url)

        try:
            if method.upper() == "POST":
                response = self.session.post(
                    url,
                    params=params if signed else params,
                    timeout=self.timeout,
                )
            elif method.upper() == "GET":
                response = self.session.get(
                    url,
                    params=params if not signed else payload,
                    timeout=self.timeout,
                )
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
        except requests.RequestException as exc:
            logger.exception("Network failure calling %s", url)
            raise BinanceNetworkError(str(exc)) from exc

        body_text = response.text
        logger.info("API response status=%s body=%s", response.status_code, body_text)

        try:
            body = response.json()
        except json.JSONDecodeError:
            raise BinanceAPIError(f"Non-JSON response from Binance: {body_text[:200]}")

        if response.status_code >= 400:
            message = body.get("msg") if isinstance(body, dict) else body_text
            code = body.get("code") if isinstance(body, dict) else response.status_code
            raise BinanceAPIError(f"Binance API error {code}: {message}")

        return body

    def place_order(self, order: OrderRequest) -> dict[str, Any]:
        params: dict[str, Any] = {
            "symbol": order.symbol,
            "side": order.side,
            "type": order.order_type,
            "quantity": str(order.quantity),
        }

        if order.order_type == "LIMIT":
            params["timeInForce"] = order.time_in_force
            params["price"] = str(order.price)
            params["newOrderRespType"] = "ACK"
        else:
            params["newOrderRespType"] = "RESULT"

        return self._request("POST", "/fapi/v1/order", params=params, signed=True)

    def query_order(self, symbol: str, order_id: int) -> dict[str, Any]:
        params = {
            "symbol": symbol,
            "orderId": order_id,
        }
        return self._request("GET", "/fapi/v1/order", params=params, signed=True)