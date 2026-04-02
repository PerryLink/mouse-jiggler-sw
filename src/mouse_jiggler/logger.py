import logging
import logging.handlers
from pathlib import Path


def setup_logger(log_file: Path, level: str = "INFO") -> logging.Logger:
    """设置并返回 rotating file logger。"""
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("mouse_jiggler")

    numeric_level = getattr(logging, level.upper(), None)
    if numeric_level is None:
        raise ValueError(f"Invalid log level: {level!r}")
    logger.setLevel(numeric_level)
    logger.propagate = False

    # 避免重复添加 handler
    if logger.handlers:
        for h in logger.handlers:
            h.close()
        logger.handlers.clear()

    handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,  # 5MB
        backupCount=3,
        encoding="utf-8",
    )
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger
