import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from mouse_jiggler.daemon import DaemonManager


def test_status_not_running_when_no_pid_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        assert dm.is_running() is False


def test_status_not_running_when_pid_file_is_stale():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        # 写入一个不存在的 PID
        dm.pid_file.parent.mkdir(parents=True, exist_ok=True)
        dm.pid_file.write_text("999999999")
        assert dm.is_running() is False
        # 验证 stale PID 文件已被清理
        assert not dm.pid_file.exists()


def test_write_and_read_pid():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        dm._write_pid(12345)
        assert dm._read_pid() == 12345


def test_write_pid_creates_directory():
    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir) / "nested" / "dir"
        dm = DaemonManager(base_dir=base)
        dm._write_pid(42)
        assert dm.pid_file.exists()


def test_read_pid_returns_none_when_no_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        assert dm._read_pid() is None


def test_read_pid_returns_none_on_invalid_content():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        dm.pid_file.parent.mkdir(parents=True, exist_ok=True)
        dm.pid_file.write_text("not-a-number")
        assert dm._read_pid() is None


def test_stop_when_not_running_raises():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        with pytest.raises(RuntimeError, match="not running"):
            dm.stop()


def test_start_when_already_running_raises():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        with patch.object(dm, "is_running", return_value=True):
            with pytest.raises(RuntimeError, match="already running"):
                dm.start(config_file=Path(tmpdir) / "config.yaml")


def test_start_spawns_subprocess():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        mock_proc = MagicMock()
        mock_proc.pid = 9999
        with patch("mouse_jiggler.daemon.subprocess.Popen", return_value=mock_proc) as mock_popen:
            dm.start(config_file=Path(tmpdir) / "config.yaml")
            assert mock_popen.called
            assert dm._read_pid() == 9999


def test_stop_kills_process():
    with tempfile.TemporaryDirectory() as tmpdir:
        dm = DaemonManager(base_dir=Path(tmpdir))
        dm._write_pid(12345)
        mock_proc = MagicMock()
        mock_proc.is_running.return_value = True
        mock_proc.status.return_value = "running"  # 不是 zombie
        with patch("mouse_jiggler.daemon.psutil.Process", return_value=mock_proc):
            with patch("mouse_jiggler.daemon.psutil.STATUS_ZOMBIE", "zombie"):
                dm.stop()
                mock_proc.terminate.assert_called_once()
        assert not dm.pid_file.exists()
