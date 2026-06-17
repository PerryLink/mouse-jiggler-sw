"""Daemon process management for mouse-jiggler-sw.

Handles starting, stopping, and querying the background worker process
using a PID file for lifecycle tracking.
"""
import subprocess
import sys
from pathlib import Path
from typing import Optional

import psutil

DEFAULT_BASE_DIR = Path.home() / ".mouse-jiggler"


class DaemonManager:
    """管理后台守护进程的启动、停止和状态查询。"""

    def __init__(self, base_dir: Path = DEFAULT_BASE_DIR) -> None:
        self.base_dir = base_dir
        self.pid_file = base_dir / "mouse-jiggler.pid"

    # ------------------------------------------------------------------
    # PID 文件操作
    # ------------------------------------------------------------------

    def _write_pid(self, pid: int) -> None:
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        self.pid_file.write_text(str(pid), encoding="utf-8")

    def _read_pid(self) -> Optional[int]:
        if not self.pid_file.exists():
            return None
        try:
            return int(self.pid_file.read_text(encoding="utf-8").strip())
        except (ValueError, OSError):
            return None

    def _remove_pid(self) -> None:
        try:
            self.pid_file.unlink(missing_ok=True)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # 状态查询
    # ------------------------------------------------------------------

    def is_running(self) -> bool:
        pid = self._read_pid()
        if pid is None:
            return False
        try:
            proc = psutil.Process(pid)
            return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
        except psutil.NoSuchProcess:
            self._remove_pid()
            return False

    def get_pid(self) -> Optional[int]:
        if self.is_running():
            return self._read_pid()
        return None

    # ------------------------------------------------------------------
    # 启动 / 停止
    # ------------------------------------------------------------------

    def start(self, config_file: Path) -> int:
        """启动后台守护进程，返回 PID。"""
        if self.is_running():
            pid = self._read_pid()
            raise RuntimeError(f"Mouse jiggler is already running (PID: {pid})")

        cmd = [sys.executable, "-m", "mouse_jiggler", "_run", "--config", str(config_file)]

        kwargs: dict = {
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "close_fds": sys.platform != "win32",  # Windows 不支持 close_fds 同时重定向 stdio
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
        else:
            kwargs["start_new_session"] = True

        proc = subprocess.Popen(cmd, **kwargs)
        self._write_pid(proc.pid)
        return proc.pid

    def stop(self) -> None:
        """停止守护进程，等待最多 5 秒。"""
        if not self.is_running():
            raise RuntimeError("Mouse jiggler is not running")

        pid = self._read_pid()
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            proc.wait(timeout=5)
        except psutil.NoSuchProcess:
            pass
        except psutil.TimeoutExpired:
            try:
                proc.kill()
            except psutil.NoSuchProcess:
                pass
        finally:
            self._remove_pid()
