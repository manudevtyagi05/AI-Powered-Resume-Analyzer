from __future__ import annotations

import logging


def configure_logging(debug: bool = False) -> None:
    """Configure application logging once for local development and tests."""

    level = logging.DEBUG if debug else logging.INFO
    root_logger = logging.getLogger()

    if not root_logger.handlers:
        logging.basicConfig(
            level=level,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        )
        return

    root_logger.setLevel(level)
