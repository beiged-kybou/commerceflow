"""Background process that works through inbound events.

Run with: ``python -m commerceflow.worker``
"""

import logging
import time

from prometheus_client import start_http_server

from commerceflow.core.config import get_settings
from commerceflow.core.logging import configure_logging
from commerceflow.domains.events.processor import drain_queue

METRICS_PORT = 9100
BATCH_SIZE = 100
IDLE_SECONDS = 1.0
ERROR_PAUSE_SECONDS = 5.0

logger = logging.getLogger(__name__)


def run_once() -> float:
    """Process one batch and return how long to rest before the next."""
    try:
        return 0.0 if drain_queue(BATCH_SIZE) else IDLE_SECONDS
    except Exception:
        logger.exception("The worker could not reach the queue")
        return ERROR_PAUSE_SECONDS


def main() -> None:
    """Serve metrics and process events until stopped."""
    configure_logging(get_settings().log_level)
    start_http_server(METRICS_PORT)
    logger.info("Worker started")
    while True:
        time.sleep(run_once())


if __name__ == "__main__":
    main()
