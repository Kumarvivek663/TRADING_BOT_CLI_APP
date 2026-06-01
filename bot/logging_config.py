"""
Logging configuration for the Trading Bot.

- File handler  → logs/trading_bot.log  (DEBUG level, full traces)
- Console handler → stderr              (WARNING level, clean output)
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_FORMATTER_FILE = logging.Formatter(
    fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
_FORMATTER_CONSOLE = logging.Formatter(
    fmt="%(levelname)s: %(message)s",
)


def get_logger(name: str) -> logging.Logger:
    """
    Return a configured logger with the given name.

    Each module should call get_logger(__name__) once at module level.
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    logger = logging.getLogger(name)

    # Prevent duplicate handlers if get_logger is called more than once
    if logger.handlers:
        return logger

    logger.setLevel(logging.DEBUG)

    # ── File handler (DEBUG) ──────────────────────────────────────────────────
    file_handler = RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(_FORMATTER_FILE)

    # ── Console handler (WARNING) ─────────────────────────────────────────────
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(_FORMATTER_CONSOLE)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    logger.propagate = False

    return logger
