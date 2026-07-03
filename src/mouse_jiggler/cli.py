"""CLI 入口：mouse-jiggler start/stop/status/config/_run"""

import argparse
import os
import sys
import time
from pathlib import Path
from typing import Optional

import psutil
from rich.console import Console
from rich.table import Table

from mouse_jiggler import __version__
from mouse_jiggler.config import Config, DEFAULT_CONFIG
from mouse_jiggler.daemon import DaemonManager

DEFAULT_BASE_DIR = Path.home() / ".mouse-jiggler"
DEFAULT_CONFIG_FILE = DEFAULT_BASE_DIR / "config.yaml"


def _get_console() -> Console:
    """每次调用时创建绑定当前 sys.stdout 的 Console。

    pytest 的 capsys 在测试函数执行期间替换 sys.stdout，模块级 Console 对象
    在导入时已固化了旧 stdout 引用，因此必须在调用时动态取 sys.stdout。
    """
    return Console(file=sys.stdout, highlight=False, markup=True, force_terminal=False)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mouse-jiggler",
        description="防止电脑休眠的鼠标抖动工具",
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


def cmd_start(interval: Optional[int], distance: Optional[int]) -> None:
    con = _get_console()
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
        con.print(f"[green]✓[/green] Mouse jiggler started (PID: {pid})")
        con.print(f"  Interval: {cfg.get('interval')}s  Distance: {cfg.get('distance')}px")
    except RuntimeError as e:
        con.print(f"[red]✗[/red] {e}")
        sys.exit(1)


def cmd_stop() -> None:
    con = _get_console()
    dm = DaemonManager()
    try:
        dm.stop()
        con.print("[green]✓[/green] Mouse jiggler stopped")
    except RuntimeError as e:
        con.print(f"[red]✗[/red] {e}")
        sys.exit(1)


def cmd_status() -> None:
    con = _get_console()
    dm = DaemonManager()
    if not dm.is_running():
        con.print("[yellow]●[/yellow] Mouse jiggler is [bold]not running[/bold]")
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
    con.print(table)


def cmd_config() -> None:
    con = _get_console()
    Config(DEFAULT_CONFIG_FILE)  # 确保配置文件存在
    editor = os.environ.get("EDITOR", "notepad" if sys.platform == "win32" else "nano")
    con.print(f"Opening config: [cyan]{DEFAULT_CONFIG_FILE}[/cyan]")
    os.system(f'"{editor}" "{DEFAULT_CONFIG_FILE}"')


def cmd_run_daemon(config_file: Path) -> None:
    """守护进程内部入口：实际运行抖动逻辑。"""
    import signal
    from mouse_jiggler.logger import setup_logger
    from mouse_jiggler.core import Jiggler

    cfg = Config(config_file)
    log_file = config_file.parent / "mouse-jiggler.log"
    setup_logger(log_file, cfg.get("log_level"))

    _start_config_watcher(cfg, config_file)

    jiggler = Jiggler(cfg)

    def handle_shutdown(signum, frame):
        jiggler.stop()

    # 注意：Windows 上 psutil.Process.terminate() 使用 TerminateProcess()
    # 而非发送 SIGTERM 信号，因此 handle_shutdown 在 Windows 上可能不被调用。
    # 对于鼠标抖动工具，进程被终止时会直接退出，这是可接受的行为。
    signal.signal(signal.SIGTERM, handle_shutdown)
    if hasattr(signal, "SIGINT"):
        signal.signal(signal.SIGINT, handle_shutdown)

    jiggler.run()


def _start_config_watcher(cfg: Config, config_file: Path) -> None:
    """在后台线程监听配置文件变化，自动 reload。"""
    import logging
    import threading
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    class _Handler(FileSystemEventHandler):
        def on_modified(self, event):
            if Path(event.src_path).resolve() == config_file.resolve():
                cfg.reload()
                logging.getLogger("mouse_jiggler").info(
                    "Config reloaded: interval=%s distance=%s",
                    cfg.get("interval"),
                    cfg.get("distance"),
                )

    observer = Observer()
    observer.daemon = True  # 设置为守护线程，主线程退出时自动终止
    observer.schedule(_Handler(), str(config_file.parent), recursive=False)
    observer.start()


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
