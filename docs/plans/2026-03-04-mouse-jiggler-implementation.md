# Mouse Jiggler SW Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个跨平台的鼠标抖动守护进程工具，防止公司电脑自动锁屏或 IM 软件状态变为"离开"。

**Architecture:** 守护进程模型 — CLI 前端接受 start/stop/status/config 命令，通过 subprocess 启动后台进程写入 PID 文件管理生命周期；配置通过 watchdog 热加载，日志写入滚动文件。

**Tech Stack:** Python 3.9+, pyautogui, PyYAML, watchdog, rich, psutil, pytest, Poetry

---

## 前置条件

- 安装 Poetry: `pip install poetry`
- 工作目录: `./`
- 运行所有测试: `poetry run pytest`

---

### Task 1: 项目脚手架

**Files:**
- Create: `pyproject.toml`
- Create: `src/mouse_jiggler/__init__.py`
- Create: `src/mouse_jiggler/__main__.py`
- Create: `.gitignore`
- Create: `LICENSE`

**Step 1: 创建 pyproject.toml**

```toml
[tool.poetry]
name = "mouse-jiggler-sw"
version = "0.1.0"
description = "防止电脑休眠的鼠标抖动工具 — 摸鱼神器"
authors = ["PerryLink <novelnexusai@outlook.com>"]
readme = "README.md"
license = "MIT"
packages = [{include = "mouse_jiggler", from = "src"}]

[tool.poetry.scripts]
mouse-jiggler = "mouse_jiggler.cli:main"

[tool.poetry.dependencies]
python = "^3.9"
pyautogui = "^0.9.54"
PyYAML = "^6.0"
watchdog = "^4.0"
rich = "^13.0"
psutil = "^5.9"

[tool.poetry.group.dev.dependencies]
pytest = "^8.0"
pytest-mock = "^3.14"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"

[tool.pytest.ini_options]
testpaths = ["tests"]
```

**Step 2: 创建 src/mouse_jiggler/__init__.py**

```python
"""mouse-jiggler-sw — 防止电脑休眠的鼠标抖动工具"""

__version__ = "0.1.0"
```

**Step 3: 创建 src/mouse_jiggler/__main__.py**

```python
from mouse_jiggler.cli import main

if __name__ == "__main__":
    main()
```

**Step 4: 创建 .gitignore**

```
__pycache__/
*.py[cod]
*.egg-info/
dist/
.venv/
*.log
*.pid
.pytest_cache/
```

**Step 5: 创建 tests/__init__.py（空文件）**

```
(空文件)
```

**Step 6: 安装依赖**

```bash
poetry install
```

Expected: 所有依赖安装成功，无报错

**Step 7: Commit**

```bash
git add pyproject.toml src/ tests/ .gitignore LICENSE
git commit -m "chore: init project scaffold with Poetry"
```

---

### Task 2: Logger 模块

**Files:**
- Create: `src/mouse_jiggler/logger.py`
- Create: `tests/test_logger.py`

**Step 1: 写失败测试**

创建 `tests/test_logger.py`:

```python
import logging
import tempfile
from pathlib import Path
from mouse_jiggler.logger import setup_logger


def test_setup_logger_returns_logger():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "DEBUG")
        assert isinstance(logger, logging.Logger)
        assert logger.level == logging.DEBUG


def test_setup_logger_creates_log_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "subdir" / "test.log"
        logger = setup_logger(log_file, "INFO")
        logger.info("test message")
        assert log_file.exists()


def test_setup_logger_writes_message():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "INFO")
        logger.info("hello world")
        content = log_file.read_text()
        assert "hello world" in content


def test_setup_logger_respects_level():
    with tempfile.TemporaryDirectory() as tmpdir:
        log_file = Path(tmpdir) / "test.log"
        logger = setup_logger(log_file, "WARNING")
        logger.debug("should not appear")
        logger.warning("should appear")
        content = log_file.read_text()
        assert "should not appear" not in content
        assert "should appear" in content
```

**Step 2: 运行测试，确认失败**

```bash
poetry run pytest tests/test_logger.py -v
```

Expected: `ImportError: cannot import name 'setup_logger'`

**Step 3: 实现 src/mouse_jiggler/logger.py**

```python
import logging
import logging.handlers
from pathlib import Path


def setup_logger(log_file: Path, level: str = "INFO") -> logging.Logger:
    """设置并返回 rotating file logger。"""
    log_file.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("mouse_jiggler")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # 避免重复添加 handler
    if logger.handlers:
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
```

**Step 4: 运行测试，确认通过**

```bash
poetry run pytest tests/test_logger.py -v
```

Expected: 4 passed

**Step 5: Commit**

```bash
git add src/mouse_jiggler/logger.py tests/test_logger.py
git commit -m "feat: add rotating file logger"
```

---

### Task 3: Config 模块

**Files:**
- Create: `src/mouse_jiggler/config.py`
- Create: `tests/test_config.py`

**Step 1: 写失败测试**

创建 `tests/test_config.py`:

```python
import tempfile
import threading
import time
from pathlib import Path
import yaml
import pytest
from mouse_jiggler.config import Config, DEFAULT_CONFIG


def test_default_config_values():
    assert DEFAULT_CONFIG["interval"] == 60
    assert DEFAULT_CONFIG["distance"] == 1
    assert DEFAULT_CONFIG["log_level"] == "INFO"


def test_load_config_from_file():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        config_file.write_text("interval: 30\ndistance: 2\nlog_level: DEBUG\n")
        cfg = Config(config_file)
        assert cfg.get("interval") == 30
        assert cfg.get("distance") == 2
        assert cfg.get("log_level") == "DEBUG"


def test_missing_config_file_uses_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "nonexistent.yaml"
        cfg = Config(config_file)
        assert cfg.get("interval") == DEFAULT_CONFIG["interval"]
        assert cfg.get("distance") == DEFAULT_CONFIG["distance"]


def test_missing_config_file_creates_default():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        Config(config_file)
        assert config_file.exists()
        data = yaml.safe_load(config_file.read_text())
        assert data["interval"] == DEFAULT_CONFIG["interval"]


def test_partial_config_uses_defaults_for_missing_keys():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        config_file.write_text("interval: 45\n")
        cfg = Config(config_file)
        assert cfg.get("interval") == 45
        assert cfg.get("distance") == DEFAULT_CONFIG["distance"]


def test_invalid_yaml_uses_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        config_file.write_text(":::invalid yaml:::\n")
        cfg = Config(config_file)
        assert cfg.get("interval") == DEFAULT_CONFIG["interval"]


def test_get_all_returns_full_dict():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        cfg = Config(config_file)
        all_cfg = cfg.get_all()
        assert "interval" in all_cfg
        assert "distance" in all_cfg
        assert "log_level" in all_cfg


def test_thread_safe_reload():
    """多线程同时 reload 不应崩溃"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        cfg = Config(config_file)
        errors = []

        def reload_many():
            try:
                for _ in range(50):
                    cfg.reload()
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=reload_many) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert errors == []
```

**Step 2: 运行测试，确认失败**

```bash
poetry run pytest tests/test_config.py -v
```

Expected: `ImportError: cannot import name 'Config'`

**Step 3: 实现 src/mouse_jiggler/config.py**

```python
import threading
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG: dict[str, Any] = {
    "interval": 60,
    "distance": 1,
    "log_level": "INFO",
}

_CONFIG_COMMENT = """\
# mouse-jiggler 配置文件
# interval: 鼠标移动间隔（秒）
# distance: 鼠标移动距离（像素）
# log_level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
"""


class Config:
    """线程安全的配置管理器，支持从 YAML 文件加载并热加载。"""

    def __init__(self, config_file: Path) -> None:
        self._file = config_file
        self._lock = threading.Lock()
        self._data: dict[str, Any] = {}
        self._ensure_file_exists()
        self.reload()

    def _ensure_file_exists(self) -> None:
        if not self._file.exists():
            self._file.parent.mkdir(parents=True, exist_ok=True)
            content = _CONFIG_COMMENT + yaml.dump(DEFAULT_CONFIG, default_flow_style=False)
            self._file.write_text(content, encoding="utf-8")

    def reload(self) -> None:
        """从文件重新加载配置（线程安全）。"""
        try:
            raw = yaml.safe_load(self._file.read_text(encoding="utf-8")) or {}
            if not isinstance(raw, dict):
                raw = {}
        except Exception:
            raw = {}

        merged = {**DEFAULT_CONFIG, **raw}
        with self._lock:
            self._data = merged

    def get(self, key: str) -> Any:
        with self._lock:
            return self._data.get(key, DEFAULT_CONFIG.get(key))

    def get_all(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._data)
```

**Step 4: 运行测试，确认通过**

```bash
poetry run pytest tests/test_config.py -v
```

Expected: 9 passed

**Step 5: Commit**

```bash
git add src/mouse_jiggler/config.py tests/test_config.py
git commit -m "feat: add thread-safe YAML config with hot-reload support"
```

---

### Task 4: Core 鼠标抖动逻辑

**Files:**
- Create: `src/mouse_jiggler/core.py`
- Create: `tests/test_core.py`

**Step 1: 写失败测试**

创建 `tests/test_core.py`:

```python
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
    cfg_file.write_text(yaml.dump({"interval": interval, "distance": distance, "log_level": "INFO"}))
    return Config(cfg_file)


def test_jiggler_moves_mouse_and_returns():
    """单次 jiggle 应移动鼠标左再移回。"""
    with tempfile.TemporaryDirectory() as tmpdir:
        cfg = make_config(tmpdir)
        with patch("mouse_jiggler.core.pyautogui") as mock_pg:
            mock_pg.position.return_value = (100, 100)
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
            mock_pg.FailSafeException = Exception  # dummy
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
```

**Step 2: 运行测试，确认失败**

```bash
poetry run pytest tests/test_core.py -v
```

Expected: `ImportError: cannot import name 'Jiggler'`

**Step 3: 实现 src/mouse_jiggler/core.py**

```python
import logging
import time

import pyautogui

from mouse_jiggler.config import Config

logger = logging.getLogger("mouse_jiggler")


class Jiggler:
    """鼠标抖动核心逻辑。"""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._running = False

    def jiggle_once(self) -> None:
        """移动鼠标左 distance 像素，再移回。"""
        distance = self._config.get("distance")
        try:
            x, y = pyautogui.position()
            pyautogui.moveRel(-distance, 0, duration=0.1)
            pyautogui.moveRel(distance, 0, duration=0.1)
            logger.debug("Jiggled mouse at (%d, %d) distance=%d", x, y, distance)
        except pyautogui.FailSafeException:
            logger.warning("FailSafe triggered (mouse at corner), skipping jiggle")

    def run(self) -> None:
        """主循环：每隔 interval 秒调用一次 jiggle_once，直到 stop() 被调用。"""
        self._running = True
        logger.info("Jiggler started")
        while self._running:
            self.jiggle_once()
            interval = self._config.get("interval")
            # 分段 sleep 以便快速响应 stop()
            for _ in range(max(1, int(interval * 10))):
                if not self._running:
                    break
                time.sleep(0.1)
        logger.info("Jiggler stopped")

    def stop(self) -> None:
        """请求停止主循环。"""
        self._running = False
```

**Step 4: 运行测试，确认通过**

```bash
poetry run pytest tests/test_core.py -v
```

Expected: 5 passed

**Step 5: Commit**

```bash
git add src/mouse_jiggler/core.py tests/test_core.py
git commit -m "feat: implement Jiggler core loop with FailSafe handling"
```

---

### Task 5: Daemon 进程管理

**Files:**
- Create: `src/mouse_jiggler/daemon.py`
- Create: `tests/test_daemon.py`

**Step 1: 写失败测试**

创建 `tests/test_daemon.py`:

```python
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
        dm.pid_file.write_text("999999999")
        assert dm.is_running() is False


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
        with patch("mouse_jiggler.daemon.psutil.Process", return_value=mock_proc):
            dm.stop()
            mock_proc.terminate.assert_called_once()
        assert not dm.pid_file.exists()
```

**Step 2: 运行测试，确认失败**

```bash
poetry run pytest tests/test_daemon.py -v
```

Expected: `ImportError: cannot import name 'DaemonManager'`

**Step 3: 实现 src/mouse_jiggler/daemon.py**

```python
import subprocess
import sys
from pathlib import Path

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

    def _read_pid(self) -> int | None:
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

    def get_pid(self) -> int | None:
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
            "close_fds": True,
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
```

**Step 4: 运行测试，确认通过**

```bash
poetry run pytest tests/test_daemon.py -v
```

Expected: 11 passed

**Step 5: Commit**

```bash
git add src/mouse_jiggler/daemon.py tests/test_daemon.py
git commit -m "feat: implement DaemonManager with PID file and psutil process control"
```

---

### Task 6: CLI 接口

**Files:**
- Create: `src/mouse_jiggler/cli.py`
- Create: `tests/test_cli.py`

**Step 1: 写失败测试**

创建 `tests/test_cli.py`:

```python
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch
import pytest
from mouse_jiggler.cli import create_parser, cmd_start, cmd_stop, cmd_status


def test_parser_has_start_subcommand():
    parser = create_parser()
    args = parser.parse_args(["start"])
    assert args.command == "start"


def test_parser_has_stop_subcommand():
    parser = create_parser()
    args = parser.parse_args(["stop"])
    assert args.command == "stop"


def test_parser_has_status_subcommand():
    parser = create_parser()
    args = parser.parse_args(["status"])
    assert args.command == "status"


def test_parser_has_config_subcommand():
    parser = create_parser()
    args = parser.parse_args(["config"])
    assert args.command == "config"


def test_parser_start_accepts_interval():
    parser = create_parser()
    args = parser.parse_args(["start", "--interval", "30"])
    assert args.interval == 30


def test_parser_start_accepts_distance():
    parser = create_parser()
    args = parser.parse_args(["start", "--distance", "2"])
    assert args.distance == 2


def test_cmd_start_calls_daemon_start(capsys):
    with tempfile.TemporaryDirectory() as tmpdir:
        mock_dm = MagicMock()
        mock_dm.is_running.return_value = False
        mock_dm.start.return_value = 9999
        with patch("mouse_jiggler.cli.DaemonManager", return_value=mock_dm):
            cmd_start(interval=None, distance=None)
        mock_dm.start.assert_called_once()


def test_cmd_stop_calls_daemon_stop(capsys):
    with tempfile.TemporaryDirectory() as tmpdir:
        mock_dm = MagicMock()
        mock_dm.is_running.return_value = True
        with patch("mouse_jiggler.cli.DaemonManager", return_value=mock_dm):
            cmd_stop()
        mock_dm.stop.assert_called_once()


def test_cmd_status_shows_running(capsys):
    mock_dm = MagicMock()
    mock_dm.is_running.return_value = True
    mock_dm.get_pid.return_value = 1234
    with patch("mouse_jiggler.cli.DaemonManager", return_value=mock_dm):
        with patch("mouse_jiggler.cli.Config") as mock_cfg_cls:
            mock_cfg = MagicMock()
            mock_cfg.get.side_effect = lambda k: {"interval": 60, "distance": 1}.get(k)
            mock_cfg_cls.return_value = mock_cfg
            with patch("mouse_jiggler.cli.psutil") as mock_psutil:
                mock_proc = MagicMock()
                mock_proc.create_time.return_value = 0
                mock_psutil.Process.return_value = mock_proc
                cmd_status()
    captured = capsys.readouterr()
    assert "running" in captured.out.lower() or "1234" in captured.out


def test_cmd_status_shows_not_running(capsys):
    mock_dm = MagicMock()
    mock_dm.is_running.return_value = False
    with patch("mouse_jiggler.cli.DaemonManager", return_value=mock_dm):
        cmd_status()
    captured = capsys.readouterr()
    assert "not running" in captured.out.lower() or "stopped" in captured.out.lower()
```

**Step 2: 运行测试，确认失败**

```bash
poetry run pytest tests/test_cli.py -v
```

Expected: `ImportError: cannot import name 'create_parser'`

**Step 3: 实现 src/mouse_jiggler/cli.py**

```python
"""CLI 入口：mouse-jiggler start/stop/status/config/_run"""

import argparse
import os
import sys
import time
from pathlib import Path

import psutil
from rich.console import Console
from rich.table import Table

from mouse_jiggler import __version__
from mouse_jiggler.config import Config, DEFAULT_CONFIG
from mouse_jiggler.daemon import DaemonManager

console = Console()

DEFAULT_BASE_DIR = Path.home() / ".mouse-jiggler"
DEFAULT_CONFIG_FILE = DEFAULT_BASE_DIR / "config.yaml"


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mouse-jiggler",
        description="防止电脑休眠的鼠标抖动工具 🐭",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # start
    p_start = sub.add_parser("start", help="启动守护进程")
    p_start.add_argument("--interval", type=int, default=None, help="移动间隔（秒），默认 60")
    p_start.add_argument("--distance", type=int, default=None, help="移动距离（像素），默认 1")

    # stop
    sub.add_parser("stop", help="停止守护进程")

    # status
    sub.add_parser("status", help="查看运行状态")

    # config
    sub.add_parser("config", help="打开配置文件")

    # _run (隐藏，供守护进程内部使用)
    p_run = sub.add_parser("_run", help=argparse.SUPPRESS)
    p_run.add_argument("--config", type=Path, default=DEFAULT_CONFIG_FILE)

    return parser


# ------------------------------------------------------------------
# 命令实现
# ------------------------------------------------------------------

def cmd_start(interval: int | None, distance: int | None) -> None:
    cfg = Config(DEFAULT_CONFIG_FILE)

    # 如果命令行传了参数，写入配置文件
    if interval is not None or distance is not None:
        import yaml
        data = cfg.get_all()
        if interval is not None:
            data["interval"] = interval
        if distance is not None:
            data["distance"] = distance
        DEFAULT_CONFIG_FILE.write_text(yaml.dump(data), encoding="utf-8")
        cfg.reload()

    dm = DaemonManager()
    try:
        pid = dm.start(config_file=DEFAULT_CONFIG_FILE)
        console.print(f"[green]✓[/green] Mouse jiggler started (PID: {pid})")
        console.print(f"  Interval: {cfg.get('interval')}s  Distance: {cfg.get('distance')}px")
    except RuntimeError as e:
        console.print(f"[red]✗[/red] {e}")
        sys.exit(1)


def cmd_stop() -> None:
    dm = DaemonManager()
    try:
        dm.stop()
        console.print("[green]✓[/green] Mouse jiggler stopped")
    except RuntimeError as e:
        console.print(f"[red]✗[/red] {e}")
        sys.exit(1)


def cmd_status() -> None:
    dm = DaemonManager()
    if not dm.is_running():
        console.print("[yellow]●[/yellow] Mouse jiggler is [bold]not running[/bold]")
        return

    pid = dm.get_pid()
    cfg = Config(DEFAULT_CONFIG_FILE)

    # 计算运行时长
    try:
        proc = psutil.Process(pid)
        uptime_sec = int(time.time() - proc.create_time())
        h, rem = divmod(uptime_sec, 3600)
        m, s = divmod(rem, 60)
        uptime_str = f"{h}h {m}m {s}s"
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        uptime_str = "unknown"

    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_row("[green]●[/green] Status", "[bold green]running[/bold green]")
    table.add_row("  PID", str(pid))
    table.add_row("  Interval", f"{cfg.get('interval')}s")
    table.add_row("  Distance", f"{cfg.get('distance')}px")
    table.add_row("  Uptime", uptime_str)
    console.print(table)


def cmd_config() -> None:
    # 确保配置文件存在
    Config(DEFAULT_CONFIG_FILE)
    editor = os.environ.get("EDITOR", "notepad" if sys.platform == "win32" else "nano")
    console.print(f"Opening config: [cyan]{DEFAULT_CONFIG_FILE}[/cyan]")
    os.system(f'"{editor}" "{DEFAULT_CONFIG_FILE}"')


def cmd_run_daemon(config_file: Path) -> None:
    """守护进程内部入口：实际运行抖动逻辑。"""
    import signal
    import logging
    from mouse_jiggler.logger import setup_logger
    from mouse_jiggler.core import Jiggler

    cfg = Config(config_file)
    log_file = config_file.parent / "mouse-jiggler.log"
    setup_logger(log_file, cfg.get("log_level"))

    # 启动 watchdog 热加载
    _start_config_watcher(cfg, config_file)

    jiggler = Jiggler(cfg)

    def handle_shutdown(signum, frame):
        jiggler.stop()

    signal.signal(signal.SIGTERM, handle_shutdown)
    if hasattr(signal, "SIGINT"):
        signal.signal(signal.SIGINT, handle_shutdown)

    jiggler.run()


def _start_config_watcher(cfg: Config, config_file: Path) -> None:
    """在后台线程监听配置文件变化，自动 reload。"""
    import threading
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    class _Handler(FileSystemEventHandler):
        def on_modified(self, event):
            if Path(event.src_path).resolve() == config_file.resolve():
                cfg.reload()
                import logging
                logging.getLogger("mouse_jiggler").info(
                    "Config reloaded: interval=%s distance=%s",
                    cfg.get("interval"),
                    cfg.get("distance"),
                )

    observer = Observer()
    observer.schedule(_Handler(), str(config_file.parent), recursive=False)
    t = threading.Thread(target=observer.start, daemon=True)
    t.start()


# ------------------------------------------------------------------
# 主入口
# ------------------------------------------------------------------

def main() -> None:
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "start":
        cmd_start(interval=args.interval, distance=args.distance)
    elif args.command == "stop":
        cmd_stop()
    elif args.command == "status":
        cmd_status()
    elif args.command == "config":
        cmd_config()
    elif args.command == "_run":
        cmd_run_daemon(config_file=args.config)
```

**Step 4: 运行测试，确认通过**

```bash
poetry run pytest tests/test_cli.py -v
```

Expected: 10 passed

**Step 5: 运行所有测试**

```bash
poetry run pytest -v
```

Expected: 全部通过

**Step 6: Commit**

```bash
git add src/mouse_jiggler/cli.py tests/test_cli.py
git commit -m "feat: implement CLI with start/stop/status/config commands"
```

---

### Task 7: README.md

**Files:**
- Create: `README.md`

**Step 1: 创建 README.md**

```markdown
# 🐭 mouse-jiggler-sw

> 防止公司电脑自动锁屏、IM 状态变为"离开"的鼠标抖动工具 — 摸鱼神器

[![PyPI version](https://badge.fury.io/py/mouse-jiggler-sw.svg)](https://badge.fury.io/py/mouse-jiggler-sw)
[![Tests](https://github.com/YOUR_USERNAME/mouse-jiggler-sw/actions/workflows/test.yml/badge.svg)](https://github.com/YOUR_USERNAME/mouse-jiggler-sw/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 原理

每隔 60 秒将鼠标向左移动 1 像素，再移回来。微到你感觉不到，却足以让系统认为你还在工作。

## 快速开始

```bash
# 安装
pip install mouse-jiggler-sw

# 启动（后台运行）
mouse-jiggler start

# 查看状态
mouse-jiggler status

# 停止
mouse-jiggler stop
```

## 配置

```bash
# 打开配置文件编辑器
mouse-jiggler config
```

配置文件位于 `~/.mouse-jiggler/config.yaml`：

```yaml
interval: 60    # 抖动间隔（秒）
distance: 1     # 移动距离（像素）
log_level: INFO # 日志级别
```

修改保存后**自动生效**，无需重启。

## 命令

| 命令 | 说明 |
|------|------|
| `mouse-jiggler start` | 启动守护进程 |
| `mouse-jiggler start --interval 30` | 每 30 秒抖动一次 |
| `mouse-jiggler stop` | 停止守护进程 |
| `mouse-jiggler status` | 查看运行状态 |
| `mouse-jiggler config` | 打开配置文件 |

## 系统要求

- Python 3.9+
- Windows / macOS / Linux

> macOS 用户：首次运行需要在「系统偏好设置 → 安全性与隐私 → 辅助功能」中授权 Python。

## License

MIT
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add README with quick start and configuration guide"
```

---

### Task 8: CI/CD GitHub Actions

**Files:**
- Create: `.github/workflows/test.yml`
- Create: `.github/workflows/publish.yml`

**Step 1: 创建 .github/workflows/test.yml**

```yaml
name: Tests

on:
  push:
    branches: [main, master]
  pull_request:
    branches: [main, master]

jobs:
  test:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
        python-version: ["3.9", "3.11", "3.12"]

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install Poetry
        uses: snok/install-poetry@v1

      - name: Install dependencies
        run: poetry install

      - name: Run tests
        run: poetry run pytest -v
```

**Step 2: 创建 .github/workflows/publish.yml**

```yaml
name: Publish to PyPI

on:
  push:
    tags:
      - "v*"

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install Poetry
        uses: snok/install-poetry@v1

      - name: Build and publish
        env:
          POETRY_PYPI_TOKEN_PYPI: ${{ secrets.PYPI_TOKEN }}
        run: |
          poetry build
          poetry publish
```

**Step 3: Commit**

```bash
git add .github/
git commit -m "ci: add GitHub Actions for test matrix and PyPI publish"
```

---

### Task 9: 本地冒烟测试

**Step 1: 安装本地包**

```bash
poetry install
```

**Step 2: 查看帮助**

```bash
poetry run mouse-jiggler --help
```

Expected: 显示 start/stop/status/config 命令说明

**Step 3: 启动守护进程**

```bash
poetry run mouse-jiggler start
```

Expected: `✓ Mouse jiggler started (PID: xxxxx)`

**Step 4: 查看状态**

```bash
poetry run mouse-jiggler status
```

Expected: 显示运行中、PID、间隔、距离、运行时长

**Step 5: 停止守护进程**

```bash
poetry run mouse-jiggler stop
```

Expected: `✓ Mouse jiggler stopped`

**Step 6: 再次查看状态**

```bash
poetry run mouse-jiggler status
```

Expected: `● Mouse jiggler is not running`

**Step 7: 运行完整测试套件**

```bash
poetry run pytest -v --tb=short
```

Expected: 全部通过

**Step 8: Final commit**

```bash
git add -A
git commit -m "chore: final cleanup and smoke test verification"
```

---

## 总览：文件清单

```
mouse-jiggler-sw/
├── .github/
│   └── workflows/
│       ├── test.yml
│       └── publish.yml
├── src/
│   └── mouse_jiggler/
│       ├── __init__.py      ← 版本号
│       ├── __main__.py      ← python -m mouse_jiggler 入口
│       ├── cli.py           ← argparse + rich 命令接口
│       ├── config.py        ← YAML 配置 + 热加载
│       ├── core.py          ← 鼠标抖动主循环
│       ├── daemon.py        ← PID 文件 + subprocess 守护进程
│       └── logger.py        ← RotatingFileHandler 封装
├── tests/
│   ├── __init__.py
│   ├── test_cli.py
│   ├── test_config.py
│   ├── test_core.py
│   ├── test_daemon.py
│   └── test_logger.py
├── docs/
│   └── plans/
│       ├── 2026-03-04-mouse-jiggler-design.md
│       └── 2026-03-04-mouse-jiggler-implementation.md
├── .gitignore
├── Creative.txt
├── LICENSE
├── README.md
└── pyproject.toml
```

## 用户数据目录（运行时自动创建）

```
~/.mouse-jiggler/
├── config.yaml          ← 用户配置（首次启动自动生成）
├── mouse-jiggler.pid    ← 守护进程 PID
└── mouse-jiggler.log    ← 滚动日志（最大 5MB × 3 份）
```
