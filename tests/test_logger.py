import logging
import tempfile
import pytest
from pathlib import Path
from mouse_jiggler.logger import setup_logger


def _close_logger(logger: logging.Logger) -> None:
    """关闭 logger 的所有 handler，释放文件句柄（Windows 需要）。"""
    for handler in logger.handlers[:]:
        handler.close()
        logger.removeHandler(handler)


def test_setup_logger_returns_logger():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "DEBUG")
        try:
            assert isinstance(logger, logging.Logger)
            assert logger.level == logging.DEBUG
        finally:
            _close_logger(logger)


def test_setup_logger_creates_log_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "subdir" / "test.log"
        logger = setup_logger(log_file, "INFO")
        try:
            logger.info("test message")
            assert log_file.exists()
        finally:
            _close_logger(logger)


def test_setup_logger_writes_message():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "INFO")
        try:
            logger.info("hello world")
            content = log_file.read_text()
            assert "hello world" in content
        finally:
            _close_logger(logger)


def test_setup_logger_respects_level():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "WARNING")
        try:
            logger.debug("should not appear")
            logger.warning("should appear")
            content = log_file.read_text()
            assert "should not appear" not in content
            assert "should appear" in content
        finally:
            _close_logger(logger)


def test_setup_logger_raises_on_invalid_level():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        with pytest.raises(ValueError, match="Invalid log level"):
            setup_logger(log_file, "INVALID_LEVEL")
