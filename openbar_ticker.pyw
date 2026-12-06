# -*- coding: utf-8 -*-
"""
OpenBar Ticker — Lightweight Always-on-Top Floating Price Companion for OpenBar
OpenBar 桌面置顶实时价格伴侣挂件

Companion tool for OpenBar (https://github.com/margbug01/OpenBar):
- Syncs with the active chart symbol in %APPDATA%\\OpenBar\\settings.json
- Child-linked lifecycle with OpenBar (auto-exits when OpenBar closes; toggleable)
- Bilingual UI (English / 简体中文), auto-following %APPDATA%\\OpenBar\\locale
- Live WebSocket feed for Binance Perp (.P) & Spot, plus Bybit / MEXC / Yahoo / Tencent
- Left-drag to move, scroll wheel for opacity, double-click for compact mode, right-click menu
"""

import argparse
import asyncio
import ctypes
from ctypes import wintypes
import inspect
import json
import math
import os
import re
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Optional, Tuple

import requests
import tkinter as tk
import websockets

# ─── DPI awareness for sharp rendering on high-DPI Windows displays ───
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(APP_DIR, "widget_config.json")
OPENBAR_DIR = os.path.join(os.environ.get("APPDATA", ""), "OpenBar")
OPENBAR_SETTINGS_PATH = os.path.join(OPENBAR_DIR, "settings.json")
OPENBAR_LOCALE_PATH = os.path.join(OPENBAR_DIR, "locale")
OPENBAR_EXE_NAMES = ("openbar.exe", "candle.exe")

WS_SUPPORTS_PROXY = "proxy" in inspect.signature(websockets.connect).parameters

THEMES = {
    "dark": {
        "bg": "#151922",
        "border": "#2C3344",
        "sym": "#9BA4B5",
        "badge_bg": "#232A38",
        "badge_fg": "#8DA2C0",
        "price": "#F3F5F8",
        "up": "#2EBD85",
        "down": "#F6465D",
        "flat": "#9BA4B5",
        "dot_ws": "#2EBD85",
        "dot_poll": "#F0B90B",
        "dot_err": "#F6465D",
    },
    "light": {
        "bg": "#FBF6E2",
        "border": "#D6CEB2",
        "sym": "#5A574D",
        "badge_bg": "#EFE8CC",
        "badge_fg": "#6B6349",
        "price": "#131722",
        "up": "#1E8E6E",
        "down": "#C93B4B",
        "flat": "#6E6A5E",
        "dot_ws": "#1E8E6E",
        "dot_poll": "#C88A04",
        "dot_err": "#C93B4B",
    },
}

FONT_SIZES = {
    "small": {"sym": 9, "price": 13, "pct": 9, "badge": 8, "pad_x": 10, "pad_y": 5},
    "medium": {"sym": 10, "price": 16, "pct": 10, "badge": 8, "pad_x": 12, "pad_y": 6},
    "large": {"sym": 11, "price": 20, "pct": 11, "badge": 9, "pad_x": 14, "pad_y": 8},
}

STRINGS = {
    "en": {
        "title": "OpenBar Ticker",
        "badge_perp": "PERP",
        "badge_bybit_perp": "BYBIT PERP",
        "badge_mexc_perp": "MEXC PERP",
        "badge_lock": "PIN",
        "badge_lock_suffix": "·PIN",
        "menu_openbar_on": "OpenBar: Connected",
        "menu_openbar_wait": "OpenBar: Not Running (Waiting)",
        "menu_follow_sym": "Sync Symbol with OpenBar",
        "menu_bind_lifecycle": "Auto-Exit with OpenBar",
        "menu_pin_watch": "Pin Watchlist Symbol",
        "menu_theme": "Theme",
        "theme_dark": "Dark Minimal",
        "theme_light": "Warm Paper (#FBF6E2)",
        "menu_size": "Font Size",
        "size_small": "Small",
        "size_medium": "Medium",
        "size_large": "Large",
        "menu_lang": "Language / 语言",
        "lang_auto": "Auto (Follow OpenBar)",
        "lang_en": "English",
        "lang_zh": "简体中文",
        "menu_show_pct": "Show 24h Change (%)",
        "menu_alpha": "Opacity: {pct}% (Scroll Wheel)",
        "menu_quit": "Quit Ticker",
    },
    "zh": {
        "title": "OpenBar 实时价格",
        "badge_perp": "永续",
        "badge_bybit_perp": "BYBIT永续",
        "badge_mexc_perp": "MEXC永续",
        "badge_lock": "锁定",
        "badge_lock_suffix": "·锁",
        "menu_openbar_on": "OpenBar：运行中（已联动）",
        "menu_openbar_wait": "OpenBar：未运行（等待联动）",
        "menu_follow_sym": "自动跟随 OpenBar 品种",
        "menu_bind_lifecycle": "跟随 OpenBar 启停（关闭时退出）",
        "menu_pin_watch": "锁定自选品种",
        "menu_theme": "外观主题",
        "theme_dark": "深色极简",
        "theme_light": "米黄护眼 (#FBF6E2)",
        "menu_size": "字号大小",
        "size_small": "小",
        "size_medium": "中",
        "size_large": "大",
        "menu_lang": "语言 / Language",
        "lang_auto": "自动（跟随 OpenBar）",
        "lang_en": "English",
        "lang_zh": "简体中文",
        "menu_show_pct": "显示 24h 涨跌幅",
        "menu_alpha": "透明度：{pct}%（滚轮可调）",
        "menu_quit": "退出挂件",
    },
}


# ─── Native Win32 process check (fast, zero console flicker) ───
if sys.platform == "win32":
    TH32CS_SNAPPROCESS = 0x00000002
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    class _PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    _kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _kernel32.Process32FirstW.restype = wintypes.BOOL
    _kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESSENTRY32W)]
    _kernel32.Process32NextW.restype = wintypes.BOOL
    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype = wintypes.BOOL


def is_openbar_running() -> bool:
    """Return True if OpenBar.exe (or legacy Candle.exe) is running."""
    if sys.platform != "win32":
        return False
    snap = _kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID_HANDLE_VALUE:
        return False
    try:
        entry = _PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(_PROCESSENTRY32W)
        ok = _kernel32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            if entry.szExeFile.lower() in OPENBAR_EXE_NAMES:
                return True
            ok = _kernel32.Process32NextW(snap, ctypes.byref(entry))
        return False
    finally:
        _kernel32.CloseHandle(snap)


def detect_language(pref: str) -> str:
    """Resolve UI language ('en' or 'zh') from preference, OpenBar locale, or OS."""
    if pref in ("en", "zh"):
        return pref
    if OPENBAR_LOCALE_PATH and os.path.exists(OPENBAR_LOCALE_PATH):
        try:
            with open(OPENBAR_LOCALE_PATH, "r", encoding="utf-8") as f:
                tag = f.read().strip().lower()
            if tag:
                return "zh" if tag.startswith("zh") else "en"
        except Exception:
            pass
    if sys.platform == "win32":
        try:
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            if (lang_id & 0x3FF) == 0x04:  # LANG_CHINESE
                return "zh"
        except Exception:
            pass
    return "en"


@dataclass
class QuoteState:
    symbol: str = "BTCUSDT.P"
    price: Optional[float] = None
    prev_price: Optional[float] = None
    open_24h: Optional[float] = None
    change_pct: Optional[float] = None
    decimals: Optional[int] = None
    mode: str = "connecting"  # "ws" | "poll" | "connecting" | "error"
    last_tick_dir: int = 0  # 1 up, -1 down, 0 flat
    last_tick_ts: float = 0.0
    error_msg: str = ""
    lock: threading.Lock = field(default_factory=threading.Lock)


def load_config() -> dict:
    default = {
        "x": None,
        "y": None,
        "alpha": 0.92,
        "theme": "dark",
        "size": "medium",
        "lang": "auto",
        "show_pct": True,
        "follow_openbar": True,
        "bind_openbar_lifecycle": True,
        "manual_symbol": "BTCUSDT.P",
    }
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            default.update(data)
    except Exception:
        pass
    return default


def save_config(cfg: dict) -> None:
    try:
        tmp = CONFIG_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CONFIG_PATH)
    except Exception:
        pass


def read_openbar_state() -> Tuple[Optional[str], list]:
    """Read active chart symbol and watchlist from OpenBar settings.json."""
    if not OPENBAR_SETTINGS_PATH or not os.path.exists(OPENBAR_SETTINGS_PATH):
        return None, []
    try:
        with open(OPENBAR_SETTINGS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return None, []

    sym = None
    charts = data.get("Charts")
    active = data.get("Active", 0)
    if isinstance(charts, list) and charts:
        if isinstance(active, int) and 0 <= active < len(charts):
            sym = charts[active].get("Symbol")
        if not sym:
            sym = charts[0].get("Symbol")
    if not sym:
        sym = data.get("Symbol")

    watch = []
    seen = set()
    for item in data.get("Watch", []) or []:
        if isinstance(item, str) and item and item not in seen:
            seen.add(item)
            watch.append(item)
    for deck in data.get("WatchDecks", []) or []:
        for grp in deck.get("Groups", []) or []:
            for item in grp.get("Symbols", []) or []:
                if isinstance(item, str) and item and item not in seen:
                    seen.add(item)
                    watch.append(item)

    return (sym.strip() if isinstance(sym, str) and sym.strip() else None), watch


def decimals_from_tick_str(tick_str: str) -> Optional[int]:
    try:
        s = tick_str.strip()
        if "." not in s:
            return 0
        frac = s.split(".", 1)[1].rstrip("0")
        return len(frac)
    except Exception:
        return None


def format_price(price: Optional[float], decimals: Optional[int]) -> str:
    if price is None or math.isnan(price):
        return "--"
    if decimals is None:
        ap = abs(price)
        if ap >= 1000:
            decimals = 2
        elif ap >= 10:
            decimals = 2
        elif ap >= 1:
            decimals = 4
        elif ap >= 0.01:
            decimals = 5
        else:
            decimals = 6
    decimals = max(0, min(8, int(decimals)))
    if abs(price) >= 1000:
        return f"{price:,.{decimals}f}"
    return f"{price:.{decimals}f}"


def display_symbol(sym: str, lang: str) -> Tuple[str, str]:
    """Return (main_name, badge_text) localized to lang."""
    tr = STRINGS.get(lang, STRINGS["en"])
    s = sym.strip()
    if s.startswith("BYBIT:"):
        body = s[6:]
        if body.endswith(".P"):
            return body[:-2], tr["badge_bybit_perp"]
        return body, "BYBIT"
    if s.startswith("MEXC:"):
        body = s[5:]
        if body.endswith(".P"):
            return body[:-2], tr["badge_mexc_perp"]
        return body, "MEXC"
    if s.endswith(".P"):
        return s[:-2], tr["badge_perp"]
    if ":" in s:
        ex, code = s.split(":", 1)
        return code, ex
    return s, ""


class MarketClient:
    """Multi-market real-time quote client matching OpenBar's symbol conventions."""

    def __init__(self, state: QuoteState):
        self.state = state
        self._tick_cache: dict[str, int] = {}
        self._session = requests.Session()
        self._session.headers.update({"User-Agent": "Mozilla/5.0 OpenBarTicker/1.1"})

    def _get(self, url: str, timeout: float = 6.0):
        # Read system proxy dynamically so toggling proxy works without restart
        proxies = urllib.request.getproxies()
        req_proxies = {}
        if proxies.get("https"):
            req_proxies["https"] = proxies["https"]
        elif proxies.get("all"):
            req_proxies["https"] = proxies["all"]
        if proxies.get("http"):
            req_proxies["http"] = proxies["http"]
        elif proxies.get("all"):
            req_proxies["http"] = proxies["all"]
        return self._session.get(url, timeout=timeout, proxies=req_proxies or None)

    def _resolve_spot_decimals_async(self, sym: str, raw_sym: str) -> None:
        dec = self._fetch_binance_decimals(raw_sym, is_perp=False)
        if dec is not None:
            with self.state.lock:
                if self.state.symbol == sym:
                    self.state.decimals = dec

    def _fetch_binance_decimals(self, raw_sym: str, is_perp: bool) -> Optional[int]:
        key = f"{'P' if is_perp else 'S'}:{raw_sym}"
        if key in self._tick_cache:
            return self._tick_cache[key]
        if not is_perp:
            try:
                r = self._get(
                    f"https://data-api.binance.vision/api/v3/exchangeInfo?symbol={raw_sym}",
                    timeout=5,
                )
                if r.ok:
                    syms = r.json().get("symbols", [])
                    if syms:
                        for flt in syms[0].get("filters", []):
                            if flt.get("filterType") == "PRICE_FILTER":
                                dec = decimals_from_tick_str(flt.get("tickSize", ""))
                                if dec is not None:
                                    self._tick_cache[key] = dec
                                    return dec
            except Exception:
                pass
        return None

    def fetch_rest_quote(
        self, sym: str
    ) -> Optional[Tuple[float, Optional[float], Optional[float], Optional[int]]]:
        """Return (price, open_24h, change_pct, decimals)."""
        s = sym.strip()

        # 1) Binance Perpetual: BTCUSDT.P
        if ":" not in s and s.endswith(".P"):
            raw = s[:-2].upper()
            r = self._get(f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={raw}")
            r.raise_for_status()
            d = r.json()
            lp_str = str(d["lastPrice"])
            price = float(lp_str)
            open_p = float(d["openPrice"]) if d.get("openPrice") else None
            pct = float(d["priceChangePercent"]) if d.get("priceChangePercent") is not None else None
            dec = len(lp_str.split(".", 1)[1]) if "." in lp_str else 0
            self._tick_cache[f"P:{raw}"] = dec
            return price, open_p, pct, dec

        # 2) Binance Spot: BTCUSDT
        if ":" not in s:
            raw = s.upper()
            dec = self._tick_cache.get(f"S:{raw}")
            r = self._get(f"https://data-api.binance.vision/api/v3/ticker/24hr?symbol={raw}")
            r.raise_for_status()
            d = r.json()
            price = float(d["lastPrice"])
            open_p = float(d["openPrice"]) if d.get("openPrice") else None
            pct = float(d["priceChangePercent"]) if d.get("priceChangePercent") is not None else None
            if dec is None:
                threading.Thread(
                    target=self._resolve_spot_decimals_async,
                    args=(s, raw),
                    daemon=True,
                ).start()
            return price, open_p, pct, dec

        # 3) Bybit: BYBIT:BTCUSDT / BYBIT:BTCUSDT.P
        if s.startswith("BYBIT:"):
            body = s[6:]
            is_perp = body.endswith(".P")
            raw = (body[:-2] if is_perp else body).upper()
            cat = "linear" if is_perp else "spot"
            r = self._get(f"https://api.bybit.com/v5/market/tickers?category={cat}&symbol={raw}")
            r.raise_for_status()
            lst = r.json().get("result", {}).get("list", [])
            if lst:
                it = lst[0]
                lp_str = str(it["lastPrice"])
                price = float(lp_str)
                pct = float(it["price24hPcnt"]) * 100.0 if it.get("price24hPcnt") else None
                dec = len(lp_str.split(".", 1)[1]) if "." in lp_str else 0
                return price, None, pct, dec
            return None

        # 4) MEXC: MEXC:BTCUSDT / MEXC:BTCUSDT.P
        if s.startswith("MEXC:"):
            body = s[5:]
            if body.endswith(".P"):
                raw = body[:-2].upper()
                if "_" not in raw and raw.endswith("USDT"):
                    raw = raw[:-4] + "_USDT"
                r = self._get(f"https://contract.mexc.com/api/v1/contract/ticker?symbol={raw}")
                r.raise_for_status()
                it = r.json().get("data", {})
                if it and "lastPrice" in it:
                    lp_str = str(it["lastPrice"])
                    price = float(lp_str)
                    pct = float(it["riseFallRate"]) * 100.0 if it.get("riseFallRate") is not None else None
                    dec = len(lp_str.split(".", 1)[1]) if "." in lp_str else 0
                    return price, None, pct, dec
            else:
                raw = body.upper()
                r = self._get(f"https://api.mexc.com/api/v3/ticker/24hr?symbol={raw}")
                r.raise_for_status()
                d = r.json()
                lp_str = str(d["lastPrice"])
                price = float(lp_str)
                pct = float(d["priceChangePercent"]) * 100.0 if d.get("priceChangePercent") is not None else None
                dec = len(lp_str.split(".", 1)[1]) if "." in lp_str else 0
                return price, None, pct, dec
            return None

        # 5) A-Share / Hong Kong stocks (Tencent direct quote)
        if s.startswith(("SSE:", "SZSE:", "HKEX:")):
            ex, code = s.split(":", 1)
            prefix = {"SSE": "sh", "SZSE": "sz", "HKEX": "hk"}[ex]
            qcode = prefix + code
            r = self._session.get(f"https://qt.gtimg.cn/q={qcode}", timeout=6)
            r.raise_for_status()
            m = re.search(r'"([^"]+)"', r.text)
            if m:
                parts = m.group(1).split("~")
                if len(parts) > 32 and parts[3]:
                    price = float(parts[3])
                    prev_close = float(parts[4]) if parts[4] else None
                    pct = (
                        float(parts[32])
                        if parts[32]
                        else ((price - prev_close) / prev_close * 100.0 if prev_close else None)
                    )
                    dec = 3 if ex == "HKEX" and price < 10 else 2
                    return price, prev_close, pct, dec
            return None

        # 6) Yahoo Finance (US:, CME:, FX:, TVC:, CBOE:, TSE:, KRX:)
        yahoo_sym = self._to_yahoo_symbol(s)
        if yahoo_sym:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_sym}?interval=1m&range=1d"
            r = self._get(url, timeout=6)
            r.raise_for_status()
            res = r.json().get("chart", {}).get("result", [])
            if res:
                meta = res[0].get("meta", {})
                price = meta.get("regularMarketPrice")
                prev_close = meta.get("chartPreviousClose") or meta.get("previousClose")
                if price is not None:
                    price = float(price)
                    pct = ((price - float(prev_close)) / float(prev_close) * 100.0) if prev_close else None
                    dec = 4 if s.startswith("FX:") and price < 20 else 2
                    return price, (float(prev_close) if prev_close else None), pct, dec
        return None

    @staticmethod
    def _to_yahoo_symbol(s: str) -> Optional[str]:
        if s.startswith("US:"):
            return s[3:]
        if s.startswith("CME:"):
            return s[4:] + "=F"
        if s.startswith("FX:"):
            return s[3:] + "=X"
        if s.startswith("TSE:"):
            return s[4:] + ".T"
        if s.startswith("KRX:"):
            return s[4:] + ".KS"
        if s.startswith("CBOE:"):
            return "^" + s[5:]
        if s.startswith("TVC:"):
            code = s[4:]
            mapping = {
                "DXY": "DX-Y.NYB",
                "GOLD": "GC=F",
                "SILVER": "SI=F",
                "USOIL": "CL=F",
                "VIX": "^VIX",
            }
            return mapping.get(code, code)
        return None

    def update_state(
        self,
        sym: str,
        price: float,
        open_24h: Optional[float] = None,
        change_pct: Optional[float] = None,
        decimals: Optional[int] = None,
        mode: str = "ws",
    ) -> None:
        now = time.monotonic()
        with self.state.lock:
            if self.state.symbol != sym:
                return
            old = self.state.price
            if old is not None and price != old:
                self.state.last_tick_dir = 1 if price > old else -1
                self.state.last_tick_ts = now
            self.state.prev_price = old
            self.state.price = price
            if open_24h is not None and open_24h > 0:
                self.state.open_24h = open_24h
            if change_pct is not None:
                self.state.change_pct = change_pct
            elif self.state.open_24h and self.state.open_24h > 0:
                self.state.change_pct = (price - self.state.open_24h) / self.state.open_24h * 100.0
            if decimals is not None:
                self.state.decimals = decimals
            self.state.mode = mode
            self.state.error_msg = ""

    def set_status(self, sym: str, mode: str, err: str = "") -> None:
        with self.state.lock:
            if self.state.symbol != sym:
                return
            self.state.mode = mode
            self.state.error_msg = err


class QuoteRunner:
    """Async background quote engine: Binance WebSocket + REST fallback."""

    def __init__(self, state: QuoteState):
        self.state = state
        self.client = MarketClient(state)
        self.loop = asyncio.new_event_loop()
        self._stop_flag = False
        self._wake_event: Optional[asyncio.Event] = None
        self._target_symbol = state.symbol
        self._thread = threading.Thread(target=self._run_loop, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def set_symbol(self, sym: str) -> None:
        sym = sym.strip()
        if not sym or sym == self._target_symbol:
            return
        self._target_symbol = sym
        with self.state.lock:
            self.state.symbol = sym
            self.state.price = None
            self.state.prev_price = None
            self.state.open_24h = None
            self.state.change_pct = None
            self.state.decimals = None
            self.state.mode = "connecting"
            self.state.last_tick_dir = 0
            self.state.error_msg = ""
        if self._wake_event is not None:
            self.loop.call_soon_threadsafe(self._wake_event.set)

    def stop(self) -> None:
        self._stop_flag = True
        if self._wake_event is not None:
            self.loop.call_soon_threadsafe(self._wake_event.set)

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self.loop)
        self._wake_event = asyncio.Event()
        self.loop.run_until_complete(self._main())

    async def _main(self) -> None:
        while not self._stop_flag:
            sym = self._target_symbol
            self._wake_event.clear()

            # Fast first-frame REST quote
            try:
                snap = await asyncio.to_thread(self.client.fetch_rest_quote, sym)
                if snap and sym == self._target_symbol:
                    price, open_p, pct, dec = snap
                    self.client.update_state(sym, price, open_p, pct, dec, mode="poll")
            except Exception as e:
                self.client.set_status(sym, "connecting", str(e))

            if self._stop_flag or sym != self._target_symbol:
                continue

            # Real-time WebSocket stream for Binance Perp & Spot
            if ":" not in sym:
                ws_task = asyncio.create_task(self._binance_ws(sym))
                wake_task = asyncio.create_task(self._wake_event.wait())
                _, pending = await asyncio.wait(
                    {ws_task, wake_task}, return_when=asyncio.FIRST_COMPLETED
                )
                for t in pending:
                    t.cancel()
                for t in pending:
                    try:
                        await asyncio.wait_for(t, timeout=0.6)
                    except BaseException:
                        pass
                if self._stop_flag or sym != self._target_symbol:
                    continue
                # Brief REST fallback before reconnecting WS
                await self._poll_for(sym, duration=3.0, interval=1.2)
            else:
                interval = 1.5 if sym.startswith(("BYBIT:", "MEXC:")) else 3.0
                await self._poll_for(sym, duration=3600.0, interval=interval)

    async def _poll_for(self, sym: str, duration: float, interval: float) -> None:
        end = time.monotonic() + duration
        while not self._stop_flag and sym == self._target_symbol and time.monotonic() < end:
            try:
                snap = await asyncio.to_thread(self.client.fetch_rest_quote, sym)
                if snap and sym == self._target_symbol:
                    price, open_p, pct, dec = snap
                    self.client.update_state(sym, price, open_p, pct, dec, mode="poll")
            except Exception as e:
                self.client.set_status(sym, "error", str(e))
            try:
                await asyncio.wait_for(self._wake_event.wait(), timeout=interval)
                return
            except asyncio.TimeoutError:
                pass

    async def _binance_ws(self, sym: str) -> None:
        is_perp = sym.endswith(".P")
        raw = (sym[:-2] if is_perp else sym).lower()
        if is_perp:
            url = f"wss://fstream.binance.com/market/stream?streams={raw}@aggTrade/{raw}@miniTicker"
        else:
            url = f"wss://data-stream.binance.vision/stream?streams={raw}@aggTrade/{raw}@miniTicker"

        kwargs = {
            "open_timeout": 8,
            "close_timeout": 0.5,
            "ping_interval": 20,
            "ping_timeout": 15,
        }
        if WS_SUPPORTS_PROXY:
            kwargs["proxy"] = True

        try:
            async with websockets.connect(url, **kwargs) as ws:
                while not self._stop_flag and sym == self._target_symbol:
                    raw_msg = await asyncio.wait_for(ws.recv(), timeout=20)
                    pkt = json.loads(raw_msg)
                    data = pkt.get("data", pkt)
                    ev = data.get("e")
                    if ev == "aggTrade":
                        p_str = str(data["p"])
                        price = float(p_str)
                        dec = None
                        if is_perp and "." in p_str:
                            dec = len(p_str.split(".", 1)[1])
                        self.client.update_state(sym, price, decimals=dec, mode="ws")
                    elif ev == "24hrMiniTicker":
                        price = float(data["c"])
                        open_p = float(data["o"]) if data.get("o") else None
                        pct = (
                            (price - open_p) / open_p * 100.0
                            if (open_p and open_p > 0)
                            else None
                        )
                        self.client.update_state(
                            sym, price, open_24h=open_p, change_pct=pct, mode="ws"
                        )
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self.client.set_status(sym, "error", str(e))


class FloatingTickerApp:
    def __init__(self, standalone_override: Optional[bool] = None, lang_override: Optional[str] = None):
        self.cfg = load_config()
        self._bind_override: Optional[bool] = (
            False if standalone_override is True else (True if standalone_override is False else None)
        )
        self._lang_override: Optional[str] = lang_override if lang_override in ("auto", "en", "zh") else None

        self.lang = detect_language(self._lang_pref())
        openbar_sym, self.watchlist = read_openbar_state()
        init_sym = (
            openbar_sym
            if (self.cfg.get("follow_openbar", True) and openbar_sym)
            else self.cfg.get("manual_symbol", "BTCUSDT.P")
        )
        self.state = QuoteState(symbol=init_sym)
        self.runner = QuoteRunner(self.state)

        self.root = tk.Tk()
        self.root.title(self._t("title"))
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", float(self.cfg.get("alpha", 0.92)))

        self._drag_x = 0
        self._drag_y = 0
        self._dragging = False
        self._menu_open = False
        self._last_settings_mtime = 0.0
        self._last_locale_mtime = 0.0
        self._last_topmost_ts = 0.0

        # Child-linked OpenBar lifecycle tracking
        self._openbar_running = is_openbar_running()
        self._seen_openbar = self._openbar_running
        self._openbar_miss_count = 0

        self._build_ui()
        self._apply_theme()
        self._place_window()
        self._bind_events()

        self.runner.start()
        self.root.after(100, self._tick_ui)
        self.root.after(500, self._poll_openbar_files)
        self.root.after(1500, self._check_openbar_lifecycle)

    def _bind_enabled(self) -> bool:
        if self._bind_override is not None:
            return self._bind_override
        return bool(self.cfg.get("bind_openbar_lifecycle", True))

    def _lang_pref(self) -> str:
        if self._lang_override is not None:
            return self._lang_override
        return str(self.cfg.get("lang", "auto"))

    def _t(self, key: str, **kwargs) -> str:
        table = STRINGS.get(self.lang, STRINGS["en"])
        txt = table.get(key, STRINGS["en"].get(key, key))
        return txt.format(**kwargs) if kwargs else txt

    def _ui_font(self) -> str:
        return "Microsoft YaHei UI" if self.lang == "zh" else "Segoe UI"

    def _build_ui(self) -> None:
        self.border_frame = tk.Frame(self.root, bd=0, highlightthickness=0)
        self.border_frame.pack(fill="both", expand=True)

        self.inner = tk.Frame(self.border_frame, bd=0, highlightthickness=0)
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)

        # Live connection indicator dot
        self.dot_canvas = tk.Canvas(
            self.inner, width=8, height=8, bd=0, highlightthickness=0
        )
        self.dot_id = self.dot_canvas.create_oval(1, 1, 7, 7, outline="", fill="#F0B90B")
        self.dot_canvas.pack(side="left", padx=(0, 6))

        # Symbol name + badge
        self.sym_label = tk.Label(self.inner, text="", anchor="w", bd=0)
        self.sym_label.pack(side="left")

        self.badge_label = tk.Label(self.inner, text="", anchor="w", bd=0, padx=4, pady=0)
        self.badge_label.pack(side="left", padx=(4, 10))

        # Live price
        self.price_label = tk.Label(self.inner, text="--", anchor="e", bd=0)
        self.price_label.pack(side="left", padx=(0, 6))

        # 24h change percentage
        self.pct_label = tk.Label(self.inner, text="", anchor="e", bd=0)
        self.pct_label.pack(side="left")

        self._widgets = [
            self.border_frame,
            self.inner,
            self.dot_canvas,
            self.sym_label,
            self.badge_label,
            self.price_label,
            self.pct_label,
        ]

    def _apply_theme(self) -> None:
        th = THEMES.get(self.cfg.get("theme", "dark"), THEMES["dark"])
        fs = FONT_SIZES.get(self.cfg.get("size", "medium"), FONT_SIZES["medium"])
        ui_font = self._ui_font()

        self.root.title(self._t("title"))
        self.border_frame.configure(bg=th["border"])
        self.inner.configure(bg=th["bg"], padx=fs["pad_x"], pady=fs["pad_y"])
        self.dot_canvas.configure(bg=th["bg"])

        self.sym_label.configure(
            bg=th["bg"],
            fg=th["sym"],
            font=(ui_font, fs["sym"], "bold"),
        )
        self.badge_label.configure(
            bg=th["badge_bg"],
            fg=th["badge_fg"],
            font=(ui_font, fs["badge"]),
        )
        self.price_label.configure(
            bg=th["bg"],
            fg=th["price"],
            font=("Consolas", fs["price"], "bold"),
        )
        self.pct_label.configure(
            bg=th["bg"],
            fg=th["flat"],
            font=("Consolas", fs["pct"], "bold"),
        )

        if self.cfg.get("show_pct", True):
            self.price_label.pack_configure(padx=(0, 6))
            if not self.pct_label.winfo_ismapped():
                self.pct_label.pack(side="left")
        else:
            self.price_label.pack_configure(padx=(0, 0))
            if self.pct_label.winfo_ismapped():
                self.pct_label.pack_forget()

    def _place_window(self) -> None:
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = max(self.root.winfo_reqwidth(), 220)

        x = self.cfg.get("x")
        y = self.cfg.get("y")
        if not isinstance(x, int) or not isinstance(y, int):
            x = max(12, sw - w - 36)
            y = 48
        else:
            x = max(0, min(sw - 60, x))
            y = max(0, min(sh - 40, y))
        self.root.geometry(f"+{x}+{y}")

    def _bind_events(self) -> None:
        for w in self._widgets:
            w.bind("<ButtonPress-1>", self._on_drag_start)
            w.bind("<B1-Motion>", self._on_drag_move)
            w.bind("<ButtonRelease-1>", self._on_drag_end)
            w.bind("<Double-Button-1>", self._on_double_click)
            w.bind("<Button-3>", self._on_right_click)
            w.bind("<MouseWheel>", self._on_wheel)

    def _on_drag_start(self, event) -> None:
        self._dragging = True
        self._drag_x = event.x_root - self.root.winfo_x()
        self._drag_y = event.y_root - self.root.winfo_y()

    def _on_drag_move(self, event) -> None:
        if not self._dragging:
            return
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def _on_drag_end(self, _event) -> None:
        if self._dragging:
            self._dragging = False
            self.cfg["x"] = self.root.winfo_x()
            self.cfg["y"] = self.root.winfo_y()
            save_config(self.cfg)

    def _on_double_click(self, _event) -> None:
        self.cfg["show_pct"] = not self.cfg.get("show_pct", True)
        self._apply_theme()
        save_config(self.cfg)

    def _on_wheel(self, event) -> None:
        delta = 0.05 if event.delta > 0 else -0.05
        alpha = round(max(0.35, min(1.0, float(self.cfg.get("alpha", 0.92)) + delta)), 2)
        self.cfg["alpha"] = alpha
        self.root.attributes("-alpha", alpha)
        save_config(self.cfg)

    def _on_right_click(self, event) -> None:
        self._menu_open = True
        menu = tk.Menu(self.root, tearoff=0)

        # OpenBar companion link status
        status_key = "menu_openbar_on" if self._openbar_running else "menu_openbar_wait"
        menu.add_command(label=self._t(status_key), state="disabled")

        follow = bool(self.cfg.get("follow_openbar", True))
        menu.add_command(
            label=("✓ " if follow else "   ") + self._t("menu_follow_sym"),
            command=self._toggle_follow,
        )

        bind_life = self._bind_enabled()
        menu.add_command(
            label=("✓ " if bind_life else "   ") + self._t("menu_bind_lifecycle"),
            command=self._toggle_lifecycle,
        )

        # OpenBar watchlist quick pin submenu
        if self.watchlist:
            sub = tk.Menu(menu, tearoff=0)
            cur = self.state.symbol
            for s in self.watchlist[:25]:
                mark = "✓ " if (not follow and s == cur) else "   "
                sub.add_command(label=f"{mark}{s}", command=lambda sym=s: self._pin_symbol(sym))
            menu.add_cascade(label=self._t("menu_pin_watch"), menu=sub)

        menu.add_separator()

        # Theme submenu
        theme_menu = tk.Menu(menu, tearoff=0)
        cur_theme = self.cfg.get("theme", "dark")
        for key, label_key in [("dark", "theme_dark"), ("light", "theme_light")]:
            mark = "✓ " if key == cur_theme else "   "
            theme_menu.add_command(
                label=mark + self._t(label_key),
                command=lambda k=key: self._set_theme(k),
            )
        menu.add_cascade(label=self._t("menu_theme"), menu=theme_menu)

        # Font size submenu
        size_menu = tk.Menu(menu, tearoff=0)
        cur_size = self.cfg.get("size", "medium")
        for key, label_key in [("small", "size_small"), ("medium", "size_medium"), ("large", "size_large")]:
            mark = "✓ " if key == cur_size else "   "
            size_menu.add_command(
                label=mark + self._t(label_key),
                command=lambda k=key: self._set_size(k),
            )
        menu.add_cascade(label=self._t("menu_size"), menu=size_menu)

        # Language submenu
        lang_menu = tk.Menu(menu, tearoff=0)
        cur_lang_pref = self._lang_pref()
        for key, label_key in [("auto", "lang_auto"), ("en", "lang_en"), ("zh", "lang_zh")]:
            mark = "✓ " if key == cur_lang_pref else "   "
            lang_menu.add_command(
                label=mark + self._t(label_key),
                command=lambda k=key: self._set_lang(k),
            )
        menu.add_cascade(label=self._t("menu_lang"), menu=lang_menu)

        show_pct = bool(self.cfg.get("show_pct", True))
        menu.add_command(
            label=("✓ " if show_pct else "   ") + self._t("menu_show_pct"),
            command=self._toggle_pct,
        )
        pct_alpha = int(round(float(self.cfg.get("alpha", 0.92)) * 100))
        menu.add_command(
            label=self._t("menu_alpha", pct=pct_alpha),
            state="disabled",
        )

        menu.add_separator()
        menu.add_command(label=self._t("menu_quit"), command=self.quit)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()
            self._menu_open = False

    def _toggle_follow(self) -> None:
        new_val = not bool(self.cfg.get("follow_openbar", True))
        self.cfg["follow_openbar"] = new_val
        if new_val:
            sym, wl = read_openbar_state()
            if wl:
                self.watchlist = wl
            if sym:
                self.runner.set_symbol(sym)
        else:
            self.cfg["manual_symbol"] = self.state.symbol
        save_config(self.cfg)

    def _toggle_lifecycle(self) -> None:
        new_val = not self._bind_enabled()
        self._bind_override = None
        self.cfg["bind_openbar_lifecycle"] = new_val
        self._openbar_miss_count = 0
        if new_val:
            self._openbar_running = is_openbar_running()
            self._seen_openbar = self._openbar_running
        save_config(self.cfg)

    def _pin_symbol(self, sym: str) -> None:
        self.cfg["follow_openbar"] = False
        self.cfg["manual_symbol"] = sym
        self.runner.set_symbol(sym)
        save_config(self.cfg)

    def _set_theme(self, key: str) -> None:
        self.cfg["theme"] = key
        self._apply_theme()
        save_config(self.cfg)

    def _set_size(self, key: str) -> None:
        self.cfg["size"] = key
        self._apply_theme()
        save_config(self.cfg)

    def _set_lang(self, key: str) -> None:
        self._lang_override = None
        self.cfg["lang"] = key
        self.lang = detect_language(key)
        self._apply_theme()
        save_config(self.cfg)

    def _toggle_pct(self) -> None:
        self.cfg["show_pct"] = not bool(self.cfg.get("show_pct", True))
        self._apply_theme()
        save_config(self.cfg)

    def _poll_openbar_files(self) -> None:
        try:
            if OPENBAR_SETTINGS_PATH and os.path.exists(OPENBAR_SETTINGS_PATH):
                mtime = os.path.getmtime(OPENBAR_SETTINGS_PATH)
                if mtime != self._last_settings_mtime:
                    self._last_settings_mtime = mtime
                    sym, wl = read_openbar_state()
                    if wl:
                        self.watchlist = wl
                    if self.cfg.get("follow_openbar", True) and sym:
                        self.runner.set_symbol(sym)
        except Exception:
            pass

        try:
            if self._lang_pref() == "auto" and OPENBAR_LOCALE_PATH and os.path.exists(OPENBAR_LOCALE_PATH):
                lmtime = os.path.getmtime(OPENBAR_LOCALE_PATH)
                if lmtime != self._last_locale_mtime:
                    self._last_locale_mtime = lmtime
                    new_lang = detect_language("auto")
                    if new_lang != self.lang:
                        self.lang = new_lang
                        self._apply_theme()
        except Exception:
            pass

        self.root.after(500, self._poll_openbar_files)

    def _check_openbar_lifecycle(self) -> None:
        running = is_openbar_running()
        self._openbar_running = running
        if running:
            self._seen_openbar = True
            self._openbar_miss_count = 0
        elif self._bind_enabled() and self._seen_openbar:
            self._openbar_miss_count += 1
            if self._openbar_miss_count >= 2:
                self.quit()
                return
        else:
            self._openbar_miss_count = 0

        self.root.after(1500, self._check_openbar_lifecycle)

    def _tick_ui(self) -> None:
        th = THEMES.get(self.cfg.get("theme", "dark"), THEMES["dark"])
        now = time.monotonic()

        with self.state.lock:
            sym = self.state.symbol
            price = self.state.price
            pct = self.state.change_pct
            dec = self.state.decimals
            mode = self.state.mode
            tick_dir = self.state.last_tick_dir
            tick_ts = self.state.last_tick_ts

        main_sym, badge = display_symbol(sym, self.lang)
        if not self.cfg.get("follow_openbar", True):
            badge = (badge + self._t("badge_lock_suffix")) if badge else self._t("badge_lock")

        self.sym_label.configure(text=main_sym)
        if badge:
            self.sym_label.pack_configure(padx=(0, 0))
            self.badge_label.configure(text=badge)
            if not self.badge_label.winfo_ismapped():
                self.badge_label.pack(side="left", padx=(4, 10), after=self.sym_label)
        else:
            self.sym_label.pack_configure(padx=(0, 10))
            if self.badge_label.winfo_ismapped():
                self.badge_label.pack_forget()

        self.price_label.configure(text=format_price(price, dec))

        # Brief tick flash on price change, then return to crisp primary color
        if tick_dir != 0 and (now - tick_ts) < 0.7:
            self.price_label.configure(fg=th["up"] if tick_dir > 0 else th["down"])
        else:
            self.price_label.configure(fg=th["price"])

        if self.cfg.get("show_pct", True):
            if pct is None or math.isnan(pct):
                self.pct_label.configure(text="", fg=th["flat"])
            else:
                sign = "+" if pct > 0 else ""
                pcol = th["up"] if pct > 0 else (th["down"] if pct < 0 else th["flat"])
                self.pct_label.configure(text=f"{sign}{pct:.2f}%", fg=pcol)

        dot_col = (
            th["dot_ws"]
            if mode == "ws"
            else (th["dot_poll"] if mode in ("poll", "connecting") else th["dot_err"])
        )
        self.dot_canvas.itemconfig(self.dot_id, fill=dot_col)

        # Periodically reinforce topmost so Win+D or fullscreen switches don't bury it
        if not self._menu_open and (now - self._last_topmost_ts) >= 3.0:
            self._last_topmost_ts = now
            try:
                self.root.attributes("-topmost", True)
            except Exception:
                pass

        self.root.after(100, self._tick_ui)

    def quit(self) -> None:
        try:
            self.cfg["x"] = self.root.winfo_x()
            self.cfg["y"] = self.root.winfo_y()
            save_config(self.cfg)
        except Exception:
            pass
        self.runner.stop()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()


def acquire_single_instance():
    if sys.platform != "win32":
        return None
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, "Local\\OpenBarFloatingTickerMutex_v1")
    if kernel32.GetLastError() == 183:  # ERROR_ALREADY_EXISTS
        return False
    return handle


def parse_args():
    parser = argparse.ArgumentParser(
        description="Always-on-top floating price companion for OpenBar"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--bind-openbar",
        action="store_true",
        help="Auto-exit when OpenBar closes (companion mode)",
    )
    group.add_argument(
        "--standalone",
        action="store_true",
        help="Run independently even after OpenBar closes",
    )
    parser.add_argument(
        "--lang",
        choices=("auto", "en", "zh"),
        default=None,
        help="UI language override (auto follows OpenBar locale)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    _mutex = acquire_single_instance()
    if _mutex is False:
        sys.exit(0)
    standalone_override = True if args.standalone else (False if args.bind_openbar else None)
    app = FloatingTickerApp(
        standalone_override=standalone_override,
        lang_override=args.lang,
    )
    app.run()
