"""The one logger of this project. It writes to stderr so stdout stays pure JSON."""

import logging
import sys

from testing_tools.constants import APP_NAME, LOG_FORMAT


class AppLogger:
    """Wraps `logging`; the only place that configures or creates a logger."""

    @staticmethod
    def get() -> logging.Logger:
        logger = logging.getLogger(APP_NAME)
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stderr)
            handler.setFormatter(logging.Formatter(LOG_FORMAT))
            logger.addHandler(handler)
            logger.setLevel(logging.WARNING)
        return logger

    @staticmethod
    def set_verbose() -> None:
        AppLogger.get().setLevel(logging.INFO)
