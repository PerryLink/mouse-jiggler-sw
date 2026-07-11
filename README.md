# 🐭 mouse-jiggler-sw

> 防止公司电脑自动锁屏、IM 状态变为"离开"的鼠标抖动工具 — 摸鱼神器

[![PyPI version](https://badge.fury.io/py/mouse-jiggler-sw.svg)](https://badge.fury.io/py/mouse-jiggler-sw)
[![Tests](https://github.com/YOUR_USERNAME/mouse-jiggler-sw/actions/workflows/test.yml/badge.svg)](https://github.com/YOUR_USERNAME/mouse-jiggler-sw/actions)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)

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
| `mouse-jiggler start --distance 2` | 每次移动 2 像素 |
| `mouse-jiggler stop` | 停止守护进程 |
| `mouse-jiggler status` | 查看运行状态 |
| `mouse-jiggler config` | 打开配置文件 |

## 运行状态示例

```
$ mouse-jiggler status
● Status   running
  PID      12345
  Interval 60s
  Distance 1px
  Uptime   2h 34m 10s
```

## 系统要求

- Python 3.9+
- Windows / macOS / Linux

> **macOS 用户**：首次运行需要在「系统偏好设置 → 安全性与隐私 → 辅助功能」中授权 Python。

## 日志

日志文件位于 `~/.mouse-jiggler/mouse-jiggler.log`，最大 5MB，保留 3 份备份。

## License

MIT
