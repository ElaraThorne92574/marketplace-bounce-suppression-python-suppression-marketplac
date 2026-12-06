"""Marketplace order handoff with bounce suppression."""

from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None,
                 query: dict[str, str] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urlencode(query)
        body = json.dumps(payload).encode() if payload is not None else None
        request = Request(url, data=body, method=method, headers={
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
        })
        for attempt in range(3):
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read())
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read())
            except URLError as error:
                if attempt == 2:
                    raise RuntimeError("Infrai transport failed") from error
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error", {})
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(error.get("code", "REQUEST_FAILED"), error, status)
            return envelope
        raise RuntimeError("request retries exhausted")

    def add_suppression(self, email: str) -> dict[str, Any]:
        return self._request("POST", "/v1/email/suppression/add", {"email": email})

    def check_suppression(self, email: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/email/suppression/check/{quote(email, safe='')}")

    def send(self, to: str, subject: str, html: str) -> dict[str, Any]:
        return self._request("POST", "/v1/email/send", {
            "to": to,
            "subject": subject,
            "html": html,
        })


class _Suppression:
    def __init__(self, client: InfraiClient):
        self.client = client

    def add(self, email: str) -> dict[str, Any]:
        return self.client.add_suppression(email)

    def check(self, email: str) -> dict[str, Any]:
        return self.client.check_suppression(email)


class _Email:
    def __init__(self, client: InfraiClient):
        self.suppression = _Suppression(client)


class _Infrai:
    def __init__(self, client: InfraiClient):
        self.email = _Email(client)


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    seller_id: str
    buyer_email: str
    item_name: str


@dataclass(frozen=True)
class HandoffResult:
    order_id: str
    seller_id: str
    action: str
    buyer_email: str


def handle_bounce(order: OrderHandoff, client: InfraiClient) -> HandoffResult:
    """Keep the seller informed while preventing another message to a bounced buyer."""
    infrai = _Infrai(client)
    status = infrai.email.suppression.check(order.buyer_email)
    if status.get("data", {}).get("suppressed"):
        return HandoffResult(order.order_id, order.seller_id, "hold_buyer_updates", order.buyer_email)
    infrai.email.suppression.add(order.buyer_email)
    return HandoffResult(order.order_id, order.seller_id, "hold_buyer_updates", order.buyer_email)


def send_seller_update(order: OrderHandoff, client: InfraiClient) -> dict[str, Any]:
    return client.send(
        to=order.seller_id,
        subject=f"Order {order.order_id} needs a buyer contact update",
        html=f"<p>Hold updates for {order.item_name}; buyer email delivery bounced.</p>",
    )


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -m src.marketplace_bounce RECIPIENT")
    order = OrderHandoff("ORD-1042", sys.argv[1], "buyer@example.com", "linen apron")
    client = InfraiClient()
    result = handle_bounce(order, client)
    update = send_seller_update(order, client)
    print(json.dumps({"handoff": result.__dict__, "email": update}, sort_keys=True))


if __name__ == "__main__":
    main()
