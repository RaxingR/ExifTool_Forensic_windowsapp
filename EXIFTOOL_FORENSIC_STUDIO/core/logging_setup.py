"""Error logging to a rotating file (the packaged app has no console)."""
from __future__ import annotations

import logging
import sys
import threading
from logging.handlers import RotatingFileHandler

from core.paths import logs_dir

LOG_NAME = "efs"
LOG_FILE = "exiftool_forensic_studio.log"


def setup_logging() -> logging.Logger:
    logger = logging.getLogger(LOG_NAME)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    try:
        handler = RotatingFileHandler(
            logs_dir() / LOG_FILE, maxBytes=1_000_000, backupCount=3, encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        logger.addHandler(handler)
    except OSError:
        logger.addHandler(logging.NullHandler())

    def _hook(exc_type, exc, tb):
        logger.critical("Unhandled exception", exc_info=(exc_type, exc, tb))

    def _thread_hook(args):
        logger.critical("Unhandled thread exception",
                        exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

    sys.excepthook = _hook
    threading.excepthook = _thread_hook
    return logger


def log_path() -> str:
    return str(logs_dir() / LOG_FILE)
