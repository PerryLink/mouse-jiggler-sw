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
        config_file.write_text("interval: 30\ndistance: 2\nlog_level: DEBUG\n", encoding="utf-8")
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
        config_file.write_text("interval: 45\n", encoding="utf-8")
        cfg = Config(config_file)
        assert cfg.get("interval") == 45
        assert cfg.get("distance") == DEFAULT_CONFIG["distance"]


def test_invalid_yaml_uses_defaults():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        config_file.write_text(":::invalid yaml:::\n", encoding="utf-8")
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

        # 验证并发后状态仍然合法
        assert cfg.get("interval") == DEFAULT_CONFIG["interval"]
        assert cfg.get("distance") == DEFAULT_CONFIG["distance"]


def test_get_unknown_key_returns_none():
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = Path(tmpdir) / "config.yaml"
        cfg = Config(config_file)
        assert cfg.get("nonexistent_key") is None
