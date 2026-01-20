# Mouse Jiggler 设计方案

**日期**: 2026-03-04
**状态**: 已批准
**作者**: Claude Opus 4.6

## 概述

Mouse Jiggler 是一个防止电脑休眠的鼠标抖动工具。通过每隔 60 秒移动鼠标 1 像素来模拟用户活动,解决公司电脑自动锁屏或 IM 软件状态变为"离开"的问题。

## 核心决策

- **架构**: 轻量级守护进程 + PID 文件管理
- **配置**: YAML 配置文件 + watchdog 热加载
- **日志**: 简单日志 (仅启动/停止/错误)
- **跨平台**: Windows/macOS/Linux

## 技术栈

- `pyautogui` - 鼠标控制
- `PyYAML` - 配置文件解析
- `watchdog` - 文件监听实现热加载
- `rich` - 友好的终端输出
- Python 标准库 - 守护进程、日志、信号处理

## 架构设计

### 进程模型

```
用户命令 (mouse-jiggler start/stop/status)
    ↓
CLI 入口 (cli.py)
    ↓
守护进程管理器 (daemon.py)
    ↓
[后台守护进程]
    ├─ 配置监听线程 (watchdog)
    ├─ 鼠标抖动主循环 (core.py)
    └─ 信号处理 (SIGTERM/SIGINT)
```

### 数据流

1. 用户执行 `mouse-jiggler start`
2. CLI 读取配置文件 `~/.mouse-jiggler/config.yaml`
3. 启动守护进程,写入 PID 到 `~/.mouse-jiggler/mouse-jiggler.pid`
4. 守护进程启动两个线程:
   - 主线程: 每隔 N 秒移动鼠标
   - 监听线程: 监听配置文件变化,热加载参数
5. 用户执行 `mouse-jiggler stop` 时,读取 PID 文件,发送 SIGTERM 信号

## 目录结构

```
mouse-jiggler-sw/
├── src/
│   └── mouse_jiggler/
│       ├── __init__.py          # 版本号、包初始化
│       ├── __main__.py          # 入口点: python -m mouse_jiggler
│       ├── cli.py               # CLI 命令解析 (start/stop/status)
│       ├── daemon.py            # 守护进程管理 (启动/停止/PID 管理)
│       ├── core.py              # 核心逻辑 (鼠标移动循环)
│       ├── config.py            # 配置加载和热加载
│       └── logger.py            # 简单日志封装
├── tests/                       # 测试文件
├── docs/
│   └── plans/
│       └── 2026-03-04-mouse-jiggler-design.md
├── .gitignore
├── LICENSE
├── README.md
├── pyproject.toml               # Poetry 配置
└── Creative.txt                 # 原始设计文档
```

**用户配置目录** (自动创建):
```
~/.mouse-jiggler/
├── config.yaml                  # 用户配置文件
├── mouse-jiggler.pid            # 进程 PID 文件
└── mouse-jiggler.log            # 日志文件
```

## 核心组件

### CLI 命令 (cli.py)

**命令接口**:
```bash
mouse-jiggler start    # 启动守护进程
mouse-jiggler stop     # 停止守护进程
mouse-jiggler status   # 查看运行状态
mouse-jiggler config   # 打开配置文件编辑
```

**实现要点**:
- 使用 `argparse` 解析命令
- 调用 `daemon.py` 的启动/停止函数
- 提供友好的错误提示 (使用 `rich` 库)

### 守护进程管理 (daemon.py)

**核心功能**:
- `start_daemon()` - 启动守护进程
  - 检查 PID 文件,防止重复启动
  - Fork 进程,脱离终端
  - 写入 PID 文件
  - 启动核心循环
- `stop_daemon()` - 停止守护进程
  - 读取 PID 文件
  - 发送 SIGTERM 信号
  - 等待进程退出,清理 PID 文件
- `get_status()` - 查询运行状态
  - 检查 PID 文件是否存在
  - 验证进程是否真实运行

**跨平台兼容性**:
- Windows: 使用 `subprocess.Popen` + `DETACHED_PROCESS` 标志
- Linux/macOS: 使用标准 Unix fork + setsid

### 核心逻辑 (core.py)

**主循环伪代码**:
```python
def run_jiggler(config):
    while True:
        # 读取当前配置
        interval = config.get('interval', 60)
        distance = config.get('distance', 1)

        # 移动鼠标
        current_x, current_y = pyautogui.position()
        pyautogui.moveRel(-distance, 0, duration=0.1)
        pyautogui.moveRel(distance, 0, duration=0.1)

        # 记录日志
        logger.debug(f"Moved mouse at ({current_x}, {current_y})")

        # 等待下一次
        time.sleep(interval)
```

**错误处理**:
- 捕获 `pyautogui.FailSafeException` (鼠标移到屏幕角落时触发)
- 捕获 `KeyboardInterrupt` 和 `SIGTERM` 信号,优雅退出

### 配置管理 (config.py)

**默认配置**:
```yaml
# ~/.mouse-jiggler/config.yaml
interval: 60        # 移动间隔(秒)
distance: 1         # 移动距离(像素)
log_level: INFO     # 日志级别: DEBUG/INFO/WARNING/ERROR
```

**热加载实现**:
- 使用 `watchdog` 库监听配置文件变化
- 文件修改时重新加载配置
- 使用线程安全的配置对象 (threading.Lock)

### 日志系统 (logger.py)

**日志内容**:
- 启动时: `[INFO] Mouse jiggler started (PID: 12345)`
- 停止时: `[INFO] Mouse jiggler stopped`
- 配置变化: `[INFO] Config reloaded: interval=30, distance=2`
- 错误: `[ERROR] Failed to move mouse: <error message>`

**日志轮转**:
- 使用 `logging.handlers.RotatingFileHandler`
- 最大 5MB,保留 3 个备份文件

## 错误处理

### 场景 1: 重复启动
- 检查 PID 文件是否存在
- 验证进程是否真实运行
- 提示: "Mouse jiggler is already running (PID: 12345)"

### 场景 2: PID 文件损坏
- 尝试读取 PID,如果失败则删除文件
- 提示: "Stale PID file removed, please try again"

### 场景 3: 配置文件格式错误
- 捕获 YAML 解析异常
- 使用默认配置继续运行
- 记录错误日志: "Invalid config file, using defaults"

### 场景 4: pyautogui 权限不足
- macOS 需要辅助功能权限
- 捕获异常,提示用户授权
- 提示: "Please grant accessibility permissions in System Preferences"

### 场景 5: 配置文件被删除
- 检测到文件不存在时,自动创建默认配置
- 记录日志: "Config file not found, created default config"

## 用户体验

### 首次使用流程
1. 安装: `pip install mouse-jiggler-sw`
2. 启动: `mouse-jiggler start`
3. 自动创建配置目录和默认配置
4. 输出: "✓ Mouse jiggler started successfully"

### 配置修改流程
1. 执行: `mouse-jiggler config` (打开配置文件)
2. 修改参数,保存
3. 守护进程自动检测变化,热加载
4. 日志记录: "Config reloaded: interval=30"

### 停止流程
1. 执行: `mouse-jiggler stop`
2. 输出: "✓ Mouse jiggler stopped"

### 状态查询
```bash
$ mouse-jiggler status
✓ Mouse jiggler is running (PID: 12345)
  Interval: 60s
  Distance: 1px
  Uptime: 2h 34m
```

## 测试策略

### 单元测试 (pytest)
- `test_config.py` - 配置加载、热加载、默认值
- `test_daemon.py` - PID 文件管理、进程启动/停止
- `test_core.py` - 鼠标移动逻辑 (mock pyautogui)

### 集成测试
- 启动守护进程,验证 PID 文件创建
- 修改配置文件,验证热加载生效
- 停止守护进程,验证进程退出和清理

### 手动测试清单
- [ ] 在 Windows/macOS/Linux 上启动和停止
- [ ] 修改配置文件,观察日志确认热加载
- [ ] 重复启动,验证错误提示
- [ ] 删除 PID 文件后停止,验证错误处理
- [ ] 运行 24 小时,验证稳定性

## 部署与发布

### 打包方式
- 使用 Poetry 管理依赖
- 发布到 PyPI: `poetry publish`
- 安装命令: `pip install mouse-jiggler-sw`

### 版本规划
- v0.1.0 - MVP 版本 (基本功能)
- v0.2.0 - 添加更多配置选项
- v1.0.0 - 稳定版本

### README 内容
- 一句话介绍 + GIF 演示
- 快速开始 (安装、启动、配置)
- 配置说明
- 常见问题
- 贡献指南

### CI/CD
- GitHub Actions 自动运行测试
- 自动发布到 PyPI (打 tag 时触发)

## 开发时间估算

- 核心功能: 4-6 小时
- 测试和调试: 2-3 小时
- 文档和打包: 1-2 小时
- **总计**: 8-12 小时 (符合 24 小时内完成的目标)

## 下一步

转入实现计划阶段,使用 `writing-plans` 技能创建详细的实现计划。
