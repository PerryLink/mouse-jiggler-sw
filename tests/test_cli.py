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
            with patch("mouse_jiggler.cli.DEFAULT_CONFIG_FILE", Path(tmpdir) / "config.yaml"):
                cmd_start(interval=None, distance=None)
        mock_dm.start.assert_called_once()


def test_cmd_stop_calls_daemon_stop(capsys):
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
    assert "1234" in captured.out or "running" in captured.out.lower()


def test_cmd_status_shows_not_running(capsys):
    mock_dm = MagicMock()
    mock_dm.is_running.return_value = False
    with patch("mouse_jiggler.cli.DaemonManager", return_value=mock_dm):
        cmd_status()
    captured = capsys.readouterr()
    assert "not running" in captured.out.lower() or "stopped" in captured.out.lower()
