# infra/logger.py - 统一日志系统
import logging
import os
from logging.handlers import RotatingFileHandler

_initialized = False


def get_logger(name: str = "qbank") -> logging.Logger:
    global _initialized
    logger = logging.getLogger(name)

    if not _initialized:
        from config import get_base_dir
        LOG_DIR = os.path.join(get_base_dir(), "logs")
        os.makedirs(LOG_DIR, exist_ok=True)

        fmt = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )

        # 文件日志（滚动）
        fh = RotatingFileHandler(
            os.path.join(LOG_DIR, "qbank.log"),
            maxBytes=5 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8"
        )
        fh.setFormatter(fmt)
        fh.setLevel(logging.DEBUG)

        # 控制台日志
        ch = logging.StreamHandler()
        ch.setFormatter(fmt)
        ch.setLevel(logging.INFO)

        root = logging.getLogger()
        root.addHandler(fh)
        root.addHandler(ch)
        root.setLevel(logging.DEBUG)

        _initialized = True

    return logger