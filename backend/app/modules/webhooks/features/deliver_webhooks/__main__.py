"""`python -m app.modules.webhooks.features.deliver_webhooks`: run the delivery worker until
SIGTERM or SIGINT, then finish the current pass and exit."""

import asyncio
import logging
import signal
from datetime import timedelta

import app.persistence.soft_delete  # noqa: F401  (registers the soft-delete ORM listener)
from app.config import get_settings
from app.modules.webhooks.features.deliver_webhooks.sender import (
    Sender,
    make_client,
    system_resolve,
)
from app.modules.webhooks.features.deliver_webhooks.worker import run_forever
from app.modules.webhooks.persistence.mappers import start_mappers
from app.persistence.session import dispose_engine
from app.shared.logging import configure_logging

logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    delays = [timedelta(seconds=s) for s in settings.webhook_retry_delays]
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)

    logger.info(
        "webhook worker started (retry delays %s s, allowed hosts %s)",
        settings.webhook_retry_delays,
        settings.webhook_allowed_hosts or "none",
    )
    async with make_client() as client:
        sender = Sender(client, system_resolve, settings.webhook_allowed_hosts)
        try:
            await run_forever(sender, delays, stop)
        finally:
            await dispose_engine()
    logger.info("webhook worker stopped")


if __name__ == "__main__":
    configure_logging(get_settings().log_level)
    # Only the webhooks module's entities: the worker touches no other module's tables.
    start_mappers()
    asyncio.run(main())
