"""A demo webhook receiver: logs each delivery and checks its signature. Standard library only.

Listens on 0.0.0.0:8080. With `WEBHOOK_RECEIVER_SECRET` set (the secret shown once when the
webhook was registered) it logs `signature OK` or `signature MISMATCH`, otherwise `unverified`.
It answers `WEBHOOK_RECEIVER_STATUS` (default 200); set it to e.g. 500 to watch the tracker
retry, give up and, after 3 failed deliveries in a row, disable the webhook.

This is how a real receiver verifies a delivery: HMAC-SHA256 of the raw body bytes, as
received, with the webhook's secret, compared in constant time to `X-Signature`.
"""

import hashlib
import hmac
import json
import logging
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PREFIX = "sha256="

logger = logging.getLogger("webhook-receiver")


def verify(secret: str, body: bytes, header: str) -> bool:
    """Whether `header` is `sha256=<hex HMAC-SHA256 of body with secret>`."""
    if not header.startswith(PREFIX):
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(header.removeprefix(PREFIX), expected)


def signature_check(body: bytes, header: str) -> str:
    secret = os.environ.get("WEBHOOK_RECEIVER_SECRET", "")
    if not secret:
        return "unverified"
    return "signature OK" if verify(secret, body, header) else "signature MISMATCH"


def reply_status() -> int:
    try:
        return int(os.environ.get("WEBHOOK_RECEIVER_STATUS", "200"))
    except ValueError:
        return 200


class Handler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        event = self.headers.get("X-Event", "?")
        delivery_id = self.headers.get("X-Delivery-Id", "?")
        check = signature_check(body, self.headers.get("X-Signature", ""))
        status = reply_status()
        logger.info("%s delivery %s %s -> %d", event, delivery_id, check, status)
        try:
            logger.info("  %s", json.dumps(json.loads(body), ensure_ascii=False))
        except ValueError:
            logger.info("  (body is not JSON) %r", body[:500])
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:
        """Silence the default access log; `do_POST` logs what matters."""


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    server = ThreadingHTTPServer(("0.0.0.0", 8080), Handler)  # noqa: S104 - a container port
    logger.info(
        "listening on :8080, answering %d, %s",
        reply_status(),
        "checking signatures" if os.environ.get("WEBHOOK_RECEIVER_SECRET") else "no secret set",
    )
    server.serve_forever()


if __name__ == "__main__":
    main()
