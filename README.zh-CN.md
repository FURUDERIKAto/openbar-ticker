# openbar-ticker

[English](README.md) | **简体中文**

[![OpenBar 伴侣子项目](https://img.shields.io/badge/Companion%20for-OpenBar-2EBD85.svg)](https://github.com/margbug01/OpenBar)
[![平台: Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6.svg)](#快速开始)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![许可证: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

专为 **[OpenBar](https://github.com/margbug01/OpenBar)** 打造的轻量级 Windows **桌面置顶实时价格悬浮伴侣挂件**——无需改动或重编译 OpenBar 本体，即插即用。

> **与 OpenBar（`margbug01/OpenBar`）的子联系说明**：  
> 本项目及启动脚本 **`启动悬浮价格.vbs`**（`Start-Ticker.vbs`）是 [OpenBar](https://github.com/margbug01/OpenBar) 的附属伴侣子工具：
> 1. **品种联动**：非侵入式监听 `%APPDATA%\OpenBar\settings.json`，在 OpenBar 切换品种或点击多图分屏中的任意子图，悬浮价格自动同步跟随；
> 2. **启停联动（默认开启）**：检测到 `OpenBar.exe` 运行时自动绑定生命周期，OpenBar 关闭约 3 秒后挂件自动随之退出；随时可在右键菜单取消勾选切为独立运行；
> 3. **语言联动**：自动读取 `%APPDATA%\OpenBar\locale`，支持中英双语界面并在右键菜单一键切换。

---

## 核心特性

- **与 OpenBar 深度子联系**：
  - **自动跟随当前品种**：实时同步 OpenBar 当前激活图表的品种（支持多图布局），也可在右键菜单里直接锁定 OpenBar 自选列表中的某个品种。
  - **跟随 OpenBar 启停（默认开启）**：采用原生 Win32 进程检测（无命令行闪窗），OpenBar 关闭时挂件自动清理退出；若 OpenBar 尚未启动也会先正常显示并等待自动绑定。
  - **英中双语自适应**：默认跟随 OpenBar 的界面语言，也可在右键菜单手动切为 `English` 或 `简体中文`。
- **与 OpenBar 同源的多市场实时行情**：
  - **币安永续（`.P`）与现货**：WebSocket 实时推价（`aggTrade` + `miniTicker`），跳价瞬间红绿闪烁，断线自动 REST 兜底重连。
  - **全市场兼容**：同时支持 Bybit（`BYBIT:`）、MEXC（`MEXC:`）、美股（`US:`）、CME 期货（`CME:`）、外汇（`FX:`）、指数（`CBOE:` / `TVC:`）及 A 股/港股（`SSE:` / `SZSE:` / `HKEX:`）。
  - **自动读取系统代理**：动态跟随 Windows 系统代理设置，开关代理无需重启挂件。
- **极简桌面置顶交互**：
  - 无边框迷你悬浮条，持续置顶（切全屏或 `Win+D` 后自动维持置顶）。
  - 左键拖动定位（自动记忆坐标）、滚轮调透明度（`35%–100%`）、双击切简洁/完整模式、内置 **深色极简** 与 **米黄护眼（`#FBF6E2`）** 两套主题及 **小 / 中 / 大** 三档字号。
  - 提供静默启动脚本 `启动悬浮价格.vbs` / `Start-Ticker.vbs`，无黑框闪现且自带单实例防多开。

---

## 项目结构

```text
openbar-ticker/
├── openbar_ticker.pyw      # 悬浮价格挂件主程序（Tkinter + asyncio WebSocket）
├── 启动悬浮价格.vbs         # Windows 静默双击启动脚本（中文入口）
├── Start-Ticker.vbs        # Windows 静默双击启动脚本（英文入口，功能一致）
├── install-startup.ps1     # 一键注册 Windows 开机自启动（可选同时注册 OpenBar）
├── uninstall-startup.ps1   # 一键移除开机自启动快捷方式
├── requirements.txt        # Python 依赖（requests、websockets）
├── README.md               # English Documentation
├── README.zh-CN.md         # 简体中文文档
└── LICENSE                 # MIT 开源协议
```

---

## 快速开始

### 1. 环境要求
- Windows 10 / 11
- 已安装 [OpenBar](https://github.com/margbug01/OpenBar)（独立锁定品种模式也可单独使用）
- Python 3.10+（Windows 官方安装包默认自带 `tkinter`）

### 2. 安装依赖

```powershell
git clone https://github.com/FURUDERIKAto/openbar-ticker.git
cd openbar-ticker
pip install -r requirements.txt
```

### 3. 启动使用
直接双击 **`启动悬浮价格.vbs`**（或 **`Start-Ticker.vbs`**）即可静默启动，无控制台黑框。

也支持通过命令行参数覆盖默认模式：

```powershell
# 跟随 OpenBar 启停（默认伴侣模式）
pythonw openbar_ticker.pyw --bind-openbar

# 独立运行模式（关闭 OpenBar 后继续保留挂件）
pythonw openbar_ticker.pyw --standalone

# 指定界面语言（auto / en / zh）
pythonw openbar_ticker.pyw --lang zh
```

---

## 鼠标操作与状态说明

| 操作 | 功能 |
|---|---|
| **左键拖动** | 移动到屏幕任意位置（松手自动保存坐标） |
| **鼠标滚轮** | 实时调节透明度（`35%` – `100%`） |
| **左键双击** | 切换「简洁模式 / 显示 24h 涨跌幅」 |
| **鼠标右键** | 打开设置菜单：查看 OpenBar 联动状态、开关品种同步、开关跟随启停、锁定自选品种、切主题/字号/语言、退出 |

**左侧状态圆点含义**：
- **绿色**：WebSocket 实时行情流已连接
- **黄色**：REST 轮询取价 / 连接中
- **红色**：网络异常（后台自动重试）

---

## 支持的品种格式（与 OpenBar 一致）

| OpenBar 品种示例 | 市场 | 行情源 |
|---|---|---|
| `BTCUSDT.P` | 币安 USDT 本位永续 | Binance Futures WebSocket + REST |
| `BTCUSDT` | 币安现货 | Binance Vision WebSocket + REST |
| `BYBIT:BTCUSDT.P` / `BYBIT:BTCUSDT` | Bybit 合约 / 现货 | Bybit v5 REST |
| `MEXC:BTCUSDT.P` / `MEXC:BTCUSDT` | MEXC 合约 / 现货 | MEXC REST |
| `US:NVDA`、`CME:NQ`、`FX:EURUSD`、`TVC:DXY` | 美股、CME 期货、外汇 | Yahoo Finance REST |
| `SSE:000001`、`SZSE:000001`、`HKEX:00700` | A 股、港股 | 腾讯行情 REST |

---

## 开机自启动（可选）

在项目目录打开 PowerShell 执行：

```powershell
# 仅为悬浮价格挂件注册开机自启
.\install-startup.ps1

# 同时为悬浮价格挂件与当前运行的 OpenBar 注册开机自启
.\install-startup.ps1 -WithOpenBar

# 或手动指定 OpenBar.exe 路径
.\install-startup.ps1 -WithOpenBar -OpenBarExe "E:\Path\To\OpenBar.exe"
```

取消开机自启：

```powershell
.\uninstall-startup.ps1
```

---

## 致谢与协议

- 本项目作为独立伴侣子工具服务于 `@margbug01` 的开源项目 **[OpenBar](https://github.com/margbug01/OpenBar)**。
- 基于 [MIT License](LICENSE) 开源。
