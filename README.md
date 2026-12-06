# openbar-ticker

**English** | [简体中文](README.zh-CN.md)

[![Companion for OpenBar](https://img.shields.io/badge/Companion%20for-OpenBar-2EBD85.svg)](https://github.com/margbug01/OpenBar)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6.svg)](#quick-start)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

A lightweight, always-on-top desktop floating price widget built as a **child-linked companion add-on** for **[OpenBar](https://github.com/margbug01/OpenBar)** — without modifying or recompiling OpenBar itself.

> **Relationship with OpenBar (`margbug01/OpenBar`)**:  
> `openbar-ticker` (`Start-Ticker.vbs` / `启动悬浮价格.vbs`) is a companion sub-project designed specifically for [OpenBar](https://github.com/margbug01/OpenBar). It reads OpenBar's active chart state (`%APPDATA%\OpenBar\settings.json`) and language (`%APPDATA%\OpenBar\locale`) non-invasively, and by default **follows OpenBar's lifecycle** — staying synced while OpenBar runs and exiting automatically when OpenBar closes (toggleable anytime in the right-click menu).

---

## Features

- **Child-Linked OpenBar Companion**:
  - **Auto Symbol Sync**: Automatically tracks the active chart symbol in OpenBar (including multi-chart layouts — clicking another chart pane switches the ticker immediately).
  - **Lifecycle Binding (Default ON)**: Automatically exits cleanly ~3 seconds after `OpenBar.exe` closes. Switch to standalone mode anytime via the right-click menu or `--standalone`.
  - **Auto Bilingual UI (EN / 中文)**: Automatically follows `%APPDATA%\OpenBar\locale` (or Windows language), with instant live switching in the right-click menu.
- **Real-Time Multi-Market Feeds (Same Sources as OpenBar)**:
  - **Binance Perpetual (`.P`) & Spot**: Direct WebSocket (`aggTrade` + `miniTicker`) with sub-second price ticks, tick-direction flash, and automatic REST fallback.
  - **Other Markets**: Supports `BYBIT:`, `MEXC:`, US stocks (`US:`), CME futures (`CME:`), Forex (`FX:`), indices (`CBOE:`, `TVC:`), and China/HK equities (`SSE:`, `SZSE:`, `HKEX:`).
  - **System Proxy Ready**: Automatically respects Windows system proxy settings dynamically without restarting.
- **Minimal Always-on-Top Desktop UX**:
  - Frameless, ultra-compact pill window that stays above other applications (even after `Win+D` or fullscreen switches).
  - Left-drag to move (position auto-saved), scroll wheel to adjust opacity (`35%–100%`), double-click to toggle 24h change percentage, two built-in themes (**Dark Minimal** and **Warm Paper `#FBF6E2`**), and three font sizes (**Small / Medium / Large**).
  - Silent `.vbs` launchers (`Start-Ticker.vbs` / `启动悬浮价格.vbs`) with zero console window flicker and single-instance protection.

---

## Project Structure

```text
openbar-ticker/
├── openbar_ticker.pyw      # Main floating ticker application (Tkinter + asyncio WebSocket)
├── Start-Ticker.vbs        # Silent Windows launcher (English filename)
├── 启动悬浮价格.vbs         # Silent Windows launcher (Chinese filename, identical entry)
├── install-startup.ps1     # Register Windows Startup shortcut (optionally with OpenBar)
├── uninstall-startup.ps1   # Remove Windows Startup shortcut
├── requirements.txt        # Python dependencies (requests, websockets)
├── README.md               # English documentation
├── README.zh-CN.md         # 简体中文文档
└── LICENSE                 # MIT License
```

---

## Quick Start

### 1. Prerequisites
- Windows 10 / 11
- [OpenBar](https://github.com/margbug01/OpenBar) installed (optional if pinning symbols manually)
- Python 3.10+ (with `tkinter` included in the standard Windows installer)

### 2. Install Dependencies

```powershell
git clone https://github.com/FURUDERIKAto/openbar-ticker.git
cd openbar-ticker
pip install -r requirements.txt
```

### 3. Launch
Double-click **`Start-Ticker.vbs`** (or **`启动悬浮价格.vbs`**) to launch silently without a terminal window.

Optional CLI flags (usable via command line or custom shortcut):

```powershell
# Force lifecycle binding with OpenBar (default)
pythonw openbar_ticker.pyw --bind-openbar

# Run independently even after OpenBar closes
pythonw openbar_ticker.pyw --standalone

# Force UI language (auto / en / zh)
pythonw openbar_ticker.pyw --lang en
```

---

## Controls & Interactions

| Action | Behavior |
|---|---|
| **Left-drag** | Move the widget anywhere on screen (position is auto-saved) |
| **Mouse wheel** | Adjust window opacity (`35%` – `100%`) |
| **Double-click** | Toggle compact mode (hide / show 24h `%` change) |
| **Right-click** | Open settings menu: OpenBar link status, sync symbol, auto-exit toggle, pin watchlist symbol, theme, font size, language, quit |

**Status Dot Colors**:
- **Green**: Live WebSocket stream connected
- **Amber**: REST polling / connecting
- **Red**: Network error (auto-retrying)

---

## Supported Symbol Formats (Aligned with OpenBar)

| OpenBar Symbol Example | Market | Data Feed |
|---|---|---|
| `BTCUSDT.P` | Binance USDT-M Perpetual | Binance Futures WebSocket + REST |
| `BTCUSDT` | Binance Spot | Binance Vision WebSocket + REST |
| `BYBIT:BTCUSDT.P` / `BYBIT:BTCUSDT` | Bybit Linear / Spot | Bybit v5 REST |
| `MEXC:BTCUSDT.P` / `MEXC:BTCUSDT` | MEXC Perp / Spot | MEXC REST |
| `US:NVDA`, `CME:NQ`, `FX:EURUSD`, `TVC:DXY` | US Stocks, CME Futures, FX | Yahoo Finance REST |
| `SSE:000001`, `SZSE:000001`, `HKEX:00700` | China A-Shares & HK Stocks | Tencent Quote REST |

---

## Windows Startup (Optional)

Run in PowerShell inside the repository folder:

```powershell
# Register OpenBar Ticker for Windows Startup
.\install-startup.ps1

# Register both OpenBar Ticker and OpenBar.exe together
.\install-startup.ps1 -WithOpenBar

# Or specify OpenBar.exe path explicitly
.\install-startup.ps1 -WithOpenBar -OpenBarExe "C:\Path\To\OpenBar.exe"
```

To remove the ticker from Windows Startup:

```powershell
.\uninstall-startup.ps1
```

---

## Credits & License

- Built as an independent companion tool for **[OpenBar](https://github.com/margbug01/OpenBar)** by `@margbug01`.
- Released under the [MIT License](LICENSE).
