import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import MagicMock, patch, call
import pytest
from mouse_jiggler.config import Config
from mouse_jiggler.core import Jiggler


def make_config(tmpdir, interval=1, distance=1):
    import yaml
    cfg_file = Path(tmpdir) / "config.yaml"
    cfg_file.write_text(yaml.dump({"interval": interval, "distance": distance, "log_level": "INFO"}), encoding="utf-8")
    return Config(cfg_file)


def test_jiggler_moves_mouse_and_returns():
    """单次 jiggle 应移动鼠标左再移回。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            mock_pg.position.return_value = (100, 100)
            mock_pg.FailSafeException = Exception
            jiggler = Jiggler(cfg)
            jiggler.jiggle_once()
            assert mock_pg.moveRel.call_count == 2
            calls = mock_pg.moveRel.call_args_list
            assert calls[0] == call(-1, 0, duration=0.1)
            assert calls[1] == call(1, 0, duration=0.1)


def test_jiggler_uses_config_distance():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir, distance=3)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            mock_pg.position.return_value = (50, 50)
            mock_pg.FailSafeException = Exception
            jiggler = Jiggler(cfg)
            jiggler.jiggle_once()
            calls = mock_pg.moveRel.call_args_list
            assert calls[0] == call(-3, 0, duration=0.1)
            assert calls[1] == call(3, 0, duration=0.1)


def test_jiggler_handles_failsafe_exception():
    """FailSafeException 不应导致崩溃，应记录并继续。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            import pyautogui
            mock_pg.FailSafeException = pyautogui.FailSafeException
            mock_pg.position.return_value = (0, 0)
            mock_pg.moveRel.side_effect = pyautogui.FailSafeException
            jiggler = Jiggler(cfg)
            # 不应抛出异常
            jiggler.jiggle_once()


def test_jiggler_run_calls_jiggle_multiple_times():
    """run() 应在 stop() 之前循环调用 jiggle_once。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir, interval=0)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            mock_pg.position.return_value = (100, 100)
            mock_pg.FailSafeException = Exception
            jiggler = Jiggler(cfg)
            call_count = [0]
            original_jiggle = jiggler.jiggle_once

            def counting_jiggle():
                original_jiggle()
                call_count[0] += 1
                if call_count[0] >= 3:
                    jiggler.stop()

            jiggler.jiggle_once = counting_jiggle
            jiggler.run()
            assert call_count[0] >= 3


def test_jiggler_stop_exits_run():
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir, interval=0)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            mock_pg.position.return_value = (100, 100)
            mock_pg.FailSafeException = Exception
            jiggler = Jiggler(cfg)
            # 启动后立即停止
            t = threading.Thread(target=jiggler.run)
            t.start()
            time.sleep(0.05)
            jiggler.stop()
            t.join(timeout=2)
            assert not t.is_alive()
