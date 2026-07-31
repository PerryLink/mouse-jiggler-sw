# mouse-jiggler-sw

Keep your computer awake. Prevent auto-lock, idle timeouts, and "Away" status in messaging apps — without touching any system settings.

[![PyPI version](https://badge.fury.io/py/mouse-jiggler-sw.svg)](https://badge.fury.io/py/mouse-jiggler-sw)
[![Tests](https://github.com/PerryLink/mouse-jiggler-sw/actions/workflows/test.yml/badge.svg)](https://github.com/PerryLink/mouse-jiggler-sw/actions)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)](https://github.com/PerryLink/mouse-jiggler-sw)

[English](#english) | [中文](#中文)

---

## English

### Features

- **Background daemon** — runs silently, doesn't interrupt your work
- **Invisible movement** — moves the mouse 1 pixel and back; you won't notice it
- **Hot-reload config** — change settings and they take effect immediately, no restart needed
- **Cross-platform** — Windows, macOS, and Linux
- **Configurable** — adjust interval (seconds) and movement distance (pixels) via CLI or config file
- **Lightweight** — no GUI, no tray icon, minimal resource usage

### Quick Start

```bash
# Install
pip install mouse-jiggler-sw

# Start (runs in background)
mouse-jiggler start

# Check status
mouse-jiggler status

# Stop
mouse-jiggler stop
```

### Usage

| Command | Description |
|---------|-------------|
| `mouse-jiggler start` | Start the background daemon |
| `mouse-jiggler start --interval 30` | Jiggle every 30 seconds |
| `mouse-jiggler start --distance 2` | Move 2 pixels each time |
| `mouse-jiggler stop` | Stop the daemon |
| `mouse-jiggler status` | Show current status |
| `mouse-jiggler config` | Open the config file in your default editor |

**Status output example:**

```
$ mouse-jiggler status
● Status   running
  PID      12345
  Interval 60s
  Distance 1px
  Uptime   2h 34m 10s
```

### Configuration

The config file is located at `~/.mouse-jiggler/config.yaml`:

```yaml
interval: 60    # Jiggle interval in seconds
distance: 1     # Movement distance in pixels
log_level: INFO # Log level (DEBUG / INFO / WARNING / ERROR)
```

Changes are picked up **automatically** — no restart required.

Logs are written to `~/.mouse-jiggler/mouse-jiggler.log` (max 5 MB, 3 rotating backups).

> **macOS users:** On first run, grant Python accessibility permissions under
> System Preferences → Security & Privacy → Accessibility.

### Project Structure

```
mouse-jiggler-sw/
├── src/mouse_jiggler/
│   ├── __init__.py      # Package version
│   ├── __main__.py      # python -m mouse_jiggler entry point
│   ├── cli.py           # CLI commands (start / stop / status / config)
│   ├── config.py        # Thread-safe Config class with hot-reload
│   ├── core.py          # Jiggler — the mouse movement loop
│   ├── daemon.py        # DaemonManager — cross-platform background process
│   └── logger.py        # Rotating file logger setup
├── tests/               # 39 tests across 5 test files
├── .github/workflows/   # CI: 3 OS × 3 Python versions + PyPI publish
└── pyproject.toml
```

### Tech Stack

| Component | Library |
|-----------|---------|
| Mouse control | [pyautogui](https://pyautogui.readthedocs.io/) |
| Config parsing | [PyYAML](https://pyyaml.org/) |
| Config hot-reload | [watchdog](https://python-watchdog.readthedocs.io/) |
| Terminal output | [rich](https://rich.readthedocs.io/) |
| Process management | [psutil](https://psutil.readthedocs.io/) |
| Testing | pytest + pytest-mock |
| Packaging | Poetry |

### Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report issues and submit pull requests.

### License

Copyright 2026 PerryLink (novelnexusai@outlook.com)

Licensed under the [Apache License 2.0](LICENSE).

---

## 中文

### 功能特性

- **后台守护进程** — 静默运行，不打断你的工作
- **不可感知的移动** — 鼠标移动 1 像素再移回，你不会察觉
- **配置热重载** — 修改配置文件后立即生效，无需重启
- **跨平台** — 支持 Windows、macOS 和 Linux
- **灵活配置** — 通过 CLI 参数或配置文件调整抖动间隔和移动距离
- **轻量** — 无 GUI，无托盘图标，资源占用极低

### 快速开始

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

### 使用指南

| 命令 | 说明 |
|------|------|
| `mouse-jiggler start` | 启动守护进程 |
| `mouse-jiggler start --interval 30` | 每 30 秒抖动一次 |
| `mouse-jiggler start --distance 2` | 每次移动 2 像素 |
| `mouse-jiggler stop` | 停止守护进程 |
| `mouse-jiggler status` | 查看运行状态 |
| `mouse-jiggler config` | 用默认编辑器打开配置文件 |

**状态输出示例：**

```
$ mouse-jiggler status
● Status   running
  PID      12345
  Interval 60s
  Distance 1px
  Uptime   2h 34m 10s
```

### 配置

配置文件位于 `~/.mouse-jiggler/config.yaml`：

```yaml
interval: 60    # 抖动间隔（秒）
distance: 1     # 移动距离（像素）
log_level: INFO # 日志级别（DEBUG / INFO / WARNING / ERROR）
```

修改保存后**自动生效**，无需重启。

日志文件位于 `~/.mouse-jiggler/mouse-jiggler.log`，最大 5MB，保留 3 份备份。

> **macOS 用户**：首次运行需要在「系统偏好设置 → 安全性与隐私 → 辅助功能」中授权 Python。

### 项目结构

```
mouse-jiggler-sw/
├── src/mouse_jiggler/
│   ├── __init__.py      # 包版本
│   ├── __main__.py      # python -m mouse_jiggler 入口
│   ├── cli.py           # CLI 命令（start / stop / status / config）
│   ├── config.py        # 线程安全的 Config 类，支持热重载
│   ├── core.py          # Jiggler — 鼠标移动循环
│   ├── daemon.py        # DaemonManager — 跨平台后台进程管理
│   └── logger.py        # 滚动日志配置
├── tests/               # 5 个测试文件，共 39 个测试
├── .github/workflows/   # CI：3 操作系统 × 3 Python 版本 + PyPI 发布
└── pyproject.toml
```

### 技术栈

| 组件 | 库 |
|------|----|
| 鼠标控制 | [pyautogui](https://pyautogui.readthedocs.io/) |
| 配置解析 | [PyYAML](https://pyyaml.org/) |
| 配置热重载 | [watchdog](https://python-watchdog.readthedocs.io/) |
| 终端输出 | [rich](https://rich.readthedocs.io/) |
| 进程管理 | [psutil](https://psutil.readthedocs.io/) |
| 测试 | pytest + pytest-mock |
| 打包 | Poetry |

### 贡献

请参阅 [CONTRIBUTING.md](CONTRIBUTING.md) 了解如何报告问题和提交 PR。

### 许可证

Copyright 2026 PerryLink (novelnexusai@outlook.com)

基于 [Apache License 2.0](LICENSE) 授权。
