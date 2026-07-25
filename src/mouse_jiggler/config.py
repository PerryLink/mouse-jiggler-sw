import logging as _logging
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
# mouse-jiggler configuration file
# interval: mouse move interval in seconds
# distance: mouse move distance in pixels
# log_level: log level (DEBUG/INFO/WARNING/ERROR)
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
        except (OSError, yaml.YAMLError) as e:
            _logging.warning("Failed to load config from %s: %s. Using defaults.", self._file, e)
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

    def save(self, data: dict) -> None:
        """将配置数据带注释头写入文件（线程安全）。"""
        content = _CONFIG_COMMENT + yaml.dump(data, default_flow_style=False)
        with self._lock:
            self._file.write_text(content, encoding="utf-8")
        self.reload()
