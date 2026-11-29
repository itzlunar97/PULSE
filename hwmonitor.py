"""
PULSE - a sleek dark hardware monitor for Windows.

Requires:  pip install psutil
GPU stats come from NVML (nvml.dll, ships with NVIDIA drivers); nvidia-smi is the fallback.
"""
import ctypes
import json
import math
import os
import platform
import re
import urllib.request
import socket
import struct
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from collections import deque
from functools import lru_cache
from types import SimpleNamespace

import psutil

# ---------------------------------------------------------------- themes
# Each theme sets every colour PULSE draws with. The accent names are historical: CYAN is the
# CPU/upload accent, MAGENTA the GPU accent, VIOLET memory, LIME storage, AMBER network.
THEMES = {
    "pulse": dict(
        name="Pulse", dark=True,
        BG="#0A0C10", CARD="#12151C", CARD_EDGE="#1C212C", TRACK="#1E2430", TEXT="#E8ECF4", MUTED="#6B7488",
        CYAN="#22D3EE", MAGENTA="#FF4D8D", VIOLET="#A78BFA", LIME="#B6FF3B", AMBER="#FFB020",
        WARN="#FFB020", HOT="#FF4D4D",
        HEAT=["#141A26", "#3B2A8F", "#FF4D8D", "#FFB020", "#FFF3B0"],
        WAVE_DOWN=["#4A2A8F", "#FF4D8D", "#FFB020", "#FFF3B0"], WAVE_UP=["#0E4C5C", "#22D3EE", "#B5F5FF"],
        UNLIT="#161B26", AXIS="#2A3142"),
    "synthwave": dict(
        name="Synthwave", dark=True,
        BG="#0D0716", CARD="#160D24", CARD_EDGE="#2A1840", TRACK="#2A1B3D", TEXT="#F5E9FF", MUTED="#8A74A8",
        CYAN="#00E5FF", MAGENTA="#FF2E97", VIOLET="#B967FF", LIME="#FFE45C", AMBER="#FF8A3D",
        WARN="#FFB13B", HOT="#FF3B5C",
        HEAT=["#1A0F2B", "#5B1A8C", "#FF2E97", "#FF8A3D", "#FFE45C"],
        WAVE_DOWN=["#5B1A8C", "#FF2E97", "#FF8A3D", "#FFE45C"], WAVE_UP=["#0B3D5C", "#00E5FF", "#C2F7FF"],
        UNLIT="#1C1230", AXIS="#3A2752"),
    "terminal": dict(
        name="Terminal", dark=True,
        BG="#050805", CARD="#0A110B", CARD_EDGE="#15241A", TRACK="#142019", TEXT="#D4FFD9", MUTED="#5E8A66",
        CYAN="#39FF6A", MAGENTA="#A6FF00", VIOLET="#00FFC6", LIME="#7DFFB0", AMBER="#FFC23D",
        WARN="#FFC23D", HOT="#FF5544",
        HEAT=["#0B140D", "#0F4D22", "#22B24A", "#9BFF3D", "#EFFFB0"],
        WAVE_DOWN=["#0F4D22", "#22B24A", "#9BFF3D", "#EFFFB0"], WAVE_UP=["#0E3A33", "#00FFC6", "#C6FFF2"],
        UNLIT="#0E1810", AXIS="#1E3324"),
    "nord": dict(
        name="Nord", dark=True,
        BG="#242933", CARD="#2E3440", CARD_EDGE="#3B4252", TRACK="#3B4252", TEXT="#ECEFF4", MUTED="#8691A6",
        CYAN="#88C0D0", MAGENTA="#B48EAD", VIOLET="#81A1C1", LIME="#A3BE8C", AMBER="#EBCB8B",
        WARN="#EBCB8B", HOT="#BF616A",
        HEAT=["#2B313C", "#5E81AC", "#88C0D0", "#EBCB8B", "#ECEFF4"],
        WAVE_DOWN=["#5E81AC", "#B48EAD", "#EBCB8B", "#ECEFF4"], WAVE_UP=["#3B5566", "#88C0D0", "#D8EEF5"],
        UNLIT="#333A47", AXIS="#4C566A"),
    "ember": dict(
        name="Ember", dark=True,
        BG="#0D0907", CARD="#17100C", CARD_EDGE="#2A1D15", TRACK="#2A1C14", TEXT="#FFF1E6", MUTED="#9C8172",
        CYAN="#FF8A3D", MAGENTA="#FF3D3D", VIOLET="#FFC857", LIME="#FFE6A8", AMBER="#FF5E8A",
        WARN="#FFC857", HOT="#FF2D2D",
        HEAT=["#1A100B", "#5C1A0E", "#C2341B", "#FF8A3D", "#FFE6A8"],
        WAVE_DOWN=["#5C1A0E", "#C2341B", "#FF8A3D", "#FFE6A8"], WAVE_UP=["#4A1530", "#FF5E8A", "#FFD1DE"],
        UNLIT="#1E1510", AXIS="#3A2A1F"),
    "glacier": dict(
        name="Glacier", dark=True,
        BG="#070B12", CARD="#0D1420", CARD_EDGE="#1A2638", TRACK="#182233", TEXT="#E6F1FF", MUTED="#6E83A3",
        CYAN="#5CC8FF", MAGENTA="#7B9CFF", VIOLET="#B4C8FF", LIME="#6EF2E0", AMBER="#A0E9FF",
        WARN="#FFD166", HOT="#FF5C7A",
        HEAT=["#0F1826", "#1E3A6E", "#3F7FE0", "#7FD3FF", "#E8F7FF"],
        WAVE_DOWN=["#1E3A6E", "#3F7FE0", "#7FD3FF", "#E8F7FF"], WAVE_UP=["#123B44", "#6EF2E0", "#D6FFF9"],
        UNLIT="#111B2A", AXIS="#22324A"),
    "graphite": dict(
        name="Graphite", dark=True,
        BG="#0B0B0C", CARD="#141416", CARD_EDGE="#232326", TRACK="#232326", TEXT="#F2F2F2", MUTED="#7A7A80",
        CYAN="#E6E6E6", MAGENTA="#BDBDBD", VIOLET="#9E9E9E", LIME="#D4D4D4", AMBER="#F5F5F5",
        WARN="#FFB020", HOT="#FF4D4D",  # alerts keep their colour so they still stand out
        HEAT=["#18181B", "#3A3A40", "#7A7A82", "#C4C4CC", "#FFFFFF"],
        WAVE_DOWN=["#3A3A40", "#7A7A82", "#C4C4CC", "#FFFFFF"], WAVE_UP=["#2A2A2E", "#8A8A92", "#E0E0E6"],
        UNLIT="#18181B", AXIS="#2C2C31"),
    "daylight": dict(
        name="Daylight", dark=False,
        BG="#EEF1F6", CARD="#FFFFFF", CARD_EDGE="#D9DEE8", TRACK="#E3E7EF", TEXT="#141820", MUTED="#6B7385",
        CYAN="#0891B2", MAGENTA="#DB2777", VIOLET="#7C3AED", LIME="#65A30D", AMBER="#D97706",
        WARN="#D97706", HOT="#DC2626",
        HEAT=["#EDF0F6", "#C7D2FE", "#8B5CF6", "#DB2777", "#9F1239"],
        WAVE_DOWN=["#C4B5FD", "#8B5CF6", "#DB2777", "#9F1239"], WAVE_UP=["#A5F3FC", "#0891B2", "#155E75"],
        UNLIT="#EDF0F5", AXIS="#CBD2DE"),
}
THEME_ORDER = list(THEMES)
THEME = "pulse"

ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse.ico")
LOGO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pulse.png")

NUM = "Bahnschrift"
UI = "Segoe UI"
VERSION = "1.0.0"
HIST = 60
DEMO ="--demo" in sys.argv  # simulated data (for presentations and screenshots); nothing is read from this PC


@lru_cache(maxsize=256)
def blend(a, b, t):
    """Mix hex colour a into b by t (0..1)."""
    a = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(b[i] + (a[i] - b[i]) * t) for i in range(3))


def heat_color(t):
    t = min(max(t, 0.0), 1.0) * (len(HEAT_STOPS) - 1)
    i = min(int(t), len(HEAT_STOPS) - 2)
    return blend(HEAT_STOPS[i + 1], HEAT_STOPS[i], t - i)


WAVE_N = 300  # network waveform: 30 s of history at 10 samples/s


def apply_theme(key):
    """Switch every palette colour (module globals read at draw time) to the given theme."""
    global THEME, BG, CARD, CARD_EDGE, TRACK, TEXT, MUTED, CYAN, MAGENTA, VIOLET, LIME, AMBER, WARN, HOT
    global HEAT_STOPS, WAVE_DOWN, WAVE_UP, UNLIT, AXIS, GRID, HEAT_LUT
    if key not in THEMES:
        key = "pulse"
    t = THEMES[key]
    THEME = key
    BG, CARD, CARD_EDGE, TRACK, TEXT, MUTED = t["BG"], t["CARD"], t["CARD_EDGE"], t["TRACK"], t["TEXT"], t["MUTED"]
    CYAN, MAGENTA, VIOLET, LIME, AMBER = t["CYAN"], t["MAGENTA"], t["VIOLET"], t["LIME"], t["AMBER"]
    WARN, HOT = t["WARN"], t["HOT"]
    HEAT_STOPS, WAVE_DOWN, WAVE_UP, UNLIT, AXIS = t["HEAT"], t["WAVE_DOWN"], t["WAVE_UP"], t["UNLIT"], t["AXIS"]
    GRID = blend(CARD_EDGE, CARD, 0.7)
    HEAT_LUT = [heat_color(i / 100) for i in range(101)]  # 0-100 -> colour, precomputed
    return key


apply_theme("pulse")


def ramp(stops, t):
    t = min(max(t, 0.0), 1.0) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    return blend(stops[i + 1], stops[i], t - i)


def load_color(v, base):
    return HOT if v >= 90 else WARN if v >= 75 else base


def fmt_bytes(n, rate=False):
    units = ["B", "KB", "MB", "GB", "TB"]
    n = float(n)
    i = 0
    while n >= 1024 and i < len(units) - 1:
        n /= 1024
        i += 1
    s = f"{n:.0f}" if n >= 100 or i == 0 else f"{n:.1f}"
    return f"{s} {units[i]}" + ("/s" if rate else "")


# ---------------------------------------------------------------- sampling
class NVML:
    """Direct reads from the NVIDIA driver library: microseconds per sample, no child process."""

    class _Util(ctypes.Structure):
        _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]

    class _Mem(ctypes.Structure):
        _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]

    def __init__(self):
        self.lib = ctypes.WinDLL("nvml.dll")
        if self.lib.nvmlInit_v2() != 0:
            raise OSError("nvmlInit failed")
        self.h = ctypes.c_void_p()
        if self.lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self.h)) != 0:
            raise OSError("no NVIDIA device")
        buf = ctypes.create_string_buffer(96)
        self.lib.nvmlDeviceGetName(self.h, buf, 96)
        self.name = buf.value.decode(errors="replace")

    def read(self):
        L, h, ref = self.lib, self.h, ctypes.byref
        u, m = self._Util(), self._Mem()
        t, p, pl, clk = ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint(), ctypes.c_uint()
        fan, mclk, ps = ctypes.c_uint(), ctypes.c_uint(), ctypes.c_int()
        ok = lambda rc: rc == 0  # noqa: E731
        return {
            "fan": float(fan.value) if ok(L.nvmlDeviceGetFanSpeed(h, ref(fan))) else None,  # % of max
            "mem_clock": float(mclk.value) if ok(L.nvmlDeviceGetClockInfo(h, 2, ref(mclk))) else None,
            "pstate": ps.value if ok(L.nvmlDeviceGetPerformanceState(h, ref(ps))) else None,
            "name": self.name,
            "util": float(u.gpu) if ok(L.nvmlDeviceGetUtilizationRates(h, ref(u))) else None,
            "temp": float(t.value) if ok(L.nvmlDeviceGetTemperature(h, 0, ref(t))) else None,
            "mem_used": m.used / 2**20 if ok(L.nvmlDeviceGetMemoryInfo(h, ref(m))) else None,
            "mem_total": m.total / 2**20 or None,
            "power": p.value / 1000 if ok(L.nvmlDeviceGetPowerUsage(h, ref(p))) else None,
            "power_limit": pl.value / 1000 if ok(L.nvmlDeviceGetEnforcedPowerLimit(h, ref(pl))) else None,
            "clock": float(clk.value) if ok(L.nvmlDeviceGetClockInfo(h, 0, ref(clk))) else None,
        }


class CpuClock:
    """Live CPU clock. psutil on Windows only reports the fixed rated speed, so scale it by
    the '% Processor Performance' counter (goes above 100% when boosting)."""

    class _Fmt(ctypes.Structure):
        _fields_ = [("CStatus", ctypes.c_ulong), ("doubleValue", ctypes.c_double)]

    def __init__(self):
        f = psutil.cpu_freq()
        self.base = (f.max or f.current) if f else 0
        self.pdh = None
        try:
            pdh = ctypes.WinDLL("pdh.dll")
            self.q, self.c = ctypes.c_void_p(), ctypes.c_void_p()
            if (pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q)) == 0 and
                    pdh.PdhAddEnglishCounterW(self.q, "\\Processor Information(_Total)\\% Processor Performance",
                                              None, ctypes.byref(self.c)) == 0):
                pdh.PdhCollectQueryData(self.q)
                self.pdh = pdh
        except OSError:
            pass

    def read(self):
        if self.pdh:
            v = self._Fmt()
            if (self.pdh.PdhCollectQueryData(self.q) == 0 and
                    self.pdh.PdhGetFormattedCounterValue(self.c, 0x200, None, ctypes.byref(v)) == 0):
                return self.base * v.doubleValue / 100
        return self.base


class GenericGPU:
    """Any GPU (AMD, Intel, NVIDIA) via Windows' own GPU performance counters, the same source
    Task Manager uses. Gives utilisation and dedicated memory; temperature, power and clock come
    from LibreHardwareMonitor when it is running. Adapters are listed with DXGI."""

    class _Desc(ctypes.Structure):  # DXGI_ADAPTER_DESC1
        _fields_ = [("Description", ctypes.c_wchar * 128), ("VendorId", ctypes.c_uint), ("DeviceId", ctypes.c_uint),
                    ("SubSysId", ctypes.c_uint), ("Revision", ctypes.c_uint), ("DedicatedVideoMemory", ctypes.c_size_t),
                    ("DedicatedSystemMemory", ctypes.c_size_t), ("SharedSystemMemory", ctypes.c_size_t),
                    ("LuidLow", ctypes.c_uint32), ("LuidHigh", ctypes.c_int32), ("Flags", ctypes.c_uint)]

    class _Item(ctypes.Structure):  # PDH_FMT_COUNTERVALUE_ITEM_W (64-bit layout)
        _fields_ = [("name", ctypes.c_wchar_p), ("status", ctypes.c_ulong), ("value", ctypes.c_double)]

    @classmethod
    def adapters(cls):
        """Hardware adapters as (name, luid string, dedicated bytes), biggest dedicated memory first."""
        import uuid
        guid = (ctypes.c_ubyte * 16).from_buffer_copy(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le)
        factory = ctypes.c_void_p()
        if ctypes.WinDLL("dxgi").CreateDXGIFactory1(ctypes.byref(guid), ctypes.byref(factory)) != 0:
            return []

        def vcall(obj, idx, *args, argtypes=()):
            vtbl = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            return ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *argtypes)(vtbl[idx])(obj, *args)
        found, i = [], 0
        while True:
            ad = ctypes.c_void_p()
            if vcall(factory, 12, i, ctypes.byref(ad), argtypes=(ctypes.c_uint, ctypes.c_void_p)) != 0:  # EnumAdapters1
                break
            d = cls._Desc()
            if vcall(ad, 10, ctypes.byref(d), argtypes=(ctypes.c_void_p,)) == 0 and not d.Flags & 2:  # GetDesc1, skip software
                found.append((d.Description, f"luid_0x{d.LuidHigh & 0xFFFFFFFF:08x}_0x{d.LuidLow:08x}",
                              d.DedicatedVideoMemory))
            vcall(ad, 2)  # Release
            i += 1
        vcall(factory, 2)
        return sorted(found, key=lambda a: -a[2])

    def __init__(self):
        ads = self.adapters()
        if not ads:
            raise OSError("no GPU adapters found")
        self.name, self.luid, self.total = ads[0]  # the adapter with the most dedicated memory
        self.pdh = ctypes.WinDLL("pdh.dll")
        self.pdh.PdhGetFormattedCounterArrayW.restype = ctypes.c_long
        self.q = ctypes.c_void_p()
        self.eng, self.mem = ctypes.c_void_p(), ctypes.c_void_p()
        if (self.pdh.PdhOpenQueryW(None, None, ctypes.byref(self.q)) != 0 or
                self.pdh.PdhAddEnglishCounterW(self.q, "\\GPU Engine(*)\\Utilization Percentage", None,
                                               ctypes.byref(self.eng)) != 0 or
                self.pdh.PdhAddEnglishCounterW(self.q, "\\GPU Adapter Memory(*)\\Dedicated Usage", None,
                                               ctypes.byref(self.mem)) != 0):
            raise OSError("GPU performance counters unavailable")
        self.pdh.PdhCollectQueryData(self.q)

    def _array(self, counter):
        size, count = ctypes.c_ulong(0), ctypes.c_ulong(0)
        self.pdh.PdhGetFormattedCounterArrayW(counter, 0x200 | 0x8000, ctypes.byref(size), ctypes.byref(count), None)
        if not size.value:
            return []
        buf = ctypes.create_string_buffer(size.value)
        if self.pdh.PdhGetFormattedCounterArrayW(counter, 0x200 | 0x8000, ctypes.byref(size), ctypes.byref(count),
                                                 buf) != 0:
            return []
        items = ctypes.cast(buf, ctypes.POINTER(self._Item))
        return [(items[i].name or "", items[i].value) for i in range(count.value) if items[i].status in (0, 1)]

    def read(self):
        self.pdh.PdhCollectQueryData(self.q)
        engines = {}  # engine type -> summed utilisation across processes (Task Manager's method)
        for name, v in self._array(self.eng):
            n = name.lower()
            if self.luid in n and "engtype_" in n:
                kind = n.rsplit("engtype_", 1)[1]
                engines[kind] = engines.get(kind, 0.0) + v
        used = next((v for name, v in self._array(self.mem) if self.luid in name.lower()), None)
        return {"name": self.name, "util": min(100.0, max(engines.values(), default=0.0)), "temp": None,
                "mem_used": used / 2**20 if used is not None else None, "mem_total": self.total / 2**20 or None,
                "power": None, "power_limit": None, "clock": None}


class GPUPoller(threading.Thread):
    """Fallback when nvml.dll can't be loaded."""
    QUERY = ("name,utilization.gpu,temperature.gpu,memory.used,memory.total,"
             "power.draw,power.limit,clocks.gr")

    def __init__(self):
        super().__init__(daemon=True)
        self.data = None
        self.flags = 0x08000000 if platform.system() == "Windows" else 0  # CREATE_NO_WINDOW

    @staticmethod
    def _f(s):
        try:
            return float(s)
        except ValueError:
            return None

    def run(self):
        while True:
            try:
                out = subprocess.run(
                    ["nvidia-smi", f"--query-gpu={self.QUERY}", "--format=csv,noheader,nounits"],
                    capture_output=True, text=True, timeout=3, creationflags=self.flags,
                ).stdout.strip().splitlines()[0]
                p = [x.strip() for x in out.split(",")]
                self.data = {
                    "name": p[0], "util": self._f(p[1]), "temp": self._f(p[2]),
                    "mem_used": self._f(p[3]), "mem_total": self._f(p[4]),
                    "power": self._f(p[5]), "power_limit": self._f(p[6]),
                    "clock": self._f(p[7]),
                }
                time.sleep(1)
            except Exception:
                self.data = None
                time.sleep(10)  # no NVIDIA tools: don't spawn a failing process every second


class SlowPoller(threading.Thread):
    """Calls that take milliseconds each (memory, page file, disk capacity, process
    count) run here so they never stall a UI frame. Results are swapped in as whole
    objects, so the UI thread always reads a consistent value."""

    def __init__(self):
        super().__init__(daemon=True)
        self.vm = psutil.virtual_memory()
        self.swap = psutil.swap_memory()
        self.disks = []
        self.nproc = 0

    def _disks(self):
        disks = []
        for p in psutil.disk_partitions(all=False):
            if "cdrom" in p.opts or not p.fstype:
                continue
            try:
                disks.append((p.mountpoint.rstrip("\\"), psutil.disk_usage(p.mountpoint)))
            except OSError:
                pass
        self.disks = disks
        self.nproc = len(psutil.pids())

    def run(self):
        n = 0
        while True:
            try:
                if n % 3 == 0:  # capacity and process count barely change
                    self._disks()
                self.vm = psutil.virtual_memory()
                self.swap = psutil.swap_memory()
            except Exception:
                pass
            n += 1
            time.sleep(1)


class NetPoller(threading.Thread):
    """Network sampling. 1 sample/s normally; 10 samples/s (for the waveform) plus a
    connection scan every 2 s only while the Network tab is open."""

    LOG_MAX = math.log10(1 + 102400)  # log scale tops out at 100 MB/s

    def __init__(self):
        super().__init__(daemon=True)
        self.fast = False
        self.wake = threading.Event()
        self.wave_down = deque([0.0] * WAVE_N, maxlen=WAVE_N)
        self.wave_up = deque([0.0] * WAVE_N, maxlen=WAVE_N)
        self.seq = 0                       # bumps on every waveform sample
        self.down = self.up = 0.0          # 1 s average rates
        self.peak_down = self.peak_up = 0.0
        self.total_recv = self.total_sent = 0
        self.nic_view = []                 # immutable snapshot for the UI
        self._nic_hist = {}
        self._ifstats = {}
        self.established = self.listening = self.udp = self.remote_hosts = 0
        self.conn_top = []
        self.conns_ready = False
        self._names = {}

    def set_fast(self, on):
        if on != self.fast:
            self.fast = on
            self.wake.set()

    @classmethod
    def scaled(cls, rate):
        """Bytes/s -> 0-100 on a log scale (1 KB/s ~ 6, 1 MB/s ~ 60, 100 MB/s = 100)."""
        return min(100.0, 100 * math.log10(1 + rate / 1024) / cls.LOG_MAX)

    def _pname(self, pid):
        if not pid:
            return "System"
        name = self._names.get(pid)
        if name is None:
            try:
                name = psutil.Process(pid).name().removesuffix(".exe")
            except psutil.Error:
                name = f"PID {pid}"
            if len(self._names) > 500:
                self._names.clear()
            self._names[pid] = name
        return name

    def _connections(self):
        conns = psutil.net_connections(kind="inet")
        # loopback connections are programs talking to themselves on this PC, not network traffic
        est = [c for c in conns if c.status == psutil.CONN_ESTABLISHED and c.raddr
               and not (c.raddr.ip.startswith("127.") or c.raddr.ip == "::1")]
        by = {}
        for c in est:
            name = self._pname(c.pid)
            cnt, remote = by.get(name, (0, ""))
            if not remote and c.raddr:
                remote = f"{c.raddr.ip}:{c.raddr.port}"
            by[name] = (cnt + 1, remote)
        self.established = len(est)
        self.listening = sum(1 for c in conns if c.status == psutil.CONN_LISTEN)
        self.udp = sum(1 for c in conns if c.type == socket.SOCK_DGRAM)
        self.remote_hosts = len({c.raddr.ip for c in est if c.raddr})
        self.conn_top = sorted(((n, c, r) for n, (c, r) in by.items()), key=lambda e: -e[1])[:8]
        self.conns_ready = True

    def _second(self, per, ref, dt):
        view = []
        tot_d = tot_u = 0.0
        for name, v in per.items():
            old = ref.get(name)
            if old is None:
                continue
            # clamp: counters can reset when an adapter reconnects
            d = max(0, v.bytes_recv - old.bytes_recv) / dt
            u = max(0, v.bytes_sent - old.bytes_sent) / dt
            tot_d += d
            tot_u += u
            if "loopback" in name.lower():
                continue
            hd, hu = self._nic_hist.setdefault(
                name, (deque([0.0] * HIST, maxlen=HIST), deque([0.0] * HIST, maxlen=HIST)))
            hd.append(self.scaled(d))
            hu.append(self.scaled(u))
            st = self._ifstats.get(name)
            if v.bytes_recv + v.bytes_sent == 0 or (st is not None and not st.isup):
                continue
            view.append((name, d, u, list(hd), list(hu), st.speed if st else 0, v.bytes_recv + v.bytes_sent))
        view.sort(key=lambda e: (-(e[1] + e[2]), -e[6]))
        self.down, self.up = tot_d, tot_u
        self.peak_down = max(self.peak_down, tot_d)
        self.peak_up = max(self.peak_up, tot_u)
        self.nic_view = view

    def run(self):
        per = psutil.net_io_counters(pernic=True)
        t = time.monotonic()
        ref, ref_t = per, t
        last_r = sum(v.bytes_recv for v in per.values())
        last_s = sum(v.bytes_sent for v in per.values())
        last_t = t
        conn_t = stat_t = -1e9
        while True:
            t = time.monotonic()
            try:
                per = psutil.net_io_counters(pernic=True)
                r = sum(v.bytes_recv for v in per.values())
                s = sum(v.bytes_sent for v in per.values())
                self.total_recv, self.total_sent = r, s
                if self.fast:
                    dt = max(t - last_t, 1e-3)
                    self.wave_down.append(max(0, r - last_r) / dt)
                    self.wave_up.append(max(0, s - last_s) / dt)
                    self.seq += 1
                last_r, last_s, last_t = r, s, t
                if t - stat_t >= 5:
                    self._ifstats = psutil.net_if_stats()
                    stat_t = t
                if t - ref_t >= 0.95:
                    self._second(per, ref, t - ref_t)
                    ref, ref_t = per, t
                if self.fast and t - conn_t >= 2:
                    self._connections()
                    conn_t = t
            except Exception:
                pass
            self.wake.wait(max(0.01, (0.1 if self.fast else 1.0) - (time.monotonic() - t)))
            self.wake.clear()


_ntdll = ctypes.WinDLL("ntdll")
_ntdll.NtQuerySystemInformation.restype = ctypes.c_long


def process_snapshot(_buf=[ctypes.create_string_buffer(1 << 20)]):
    """Every process in ONE kernel call (~5 ms). psutil re-snapshots the whole system for
    each attribute of each process, which costs ~2.5 s for 330 processes.
    Returns {(pid, create_time): (name, cpu_time_100ns, private_working_set, threads)}."""
    ret = ctypes.c_ulong()
    while True:
        buf = _buf[0]
        st = _ntdll.NtQuerySystemInformation(5, buf, len(buf), ctypes.byref(ret))  # SystemProcessInformation
        if st == -1073741820:  # STATUS_INFO_LENGTH_MISMATCH: grow and retry
            _buf[0] = ctypes.create_string_buffer(max(ret.value, len(buf)) * 2)
            continue
        if st != 0:
            raise OSError(f"NtQuerySystemInformation failed: 0x{st & 0xFFFFFFFF:08X}")
        break
    raw = buf.raw[:ret.value] if ret.value else buf.raw
    base = ctypes.addressof(buf)
    out, off = {}, 0
    while True:  # SYSTEM_PROCESS_INFORMATION records, 64-bit layout
        nxt, nthreads, priv_ws = struct.unpack_from("<IIq", raw, off)
        create, user, kernel = struct.unpack_from("<qqq", raw, off + 32)
        nlen, _, nptr = struct.unpack_from("<HHxxxxQ", raw, off + 56)
        pid = struct.unpack_from("<Q", raw, off + 80)[0]
        name = raw[nptr - base: nptr - base + nlen].decode("utf-16-le", "replace") if nptr else ""
        out[(pid, create)] = (name, user + kernel, priv_ws, nthreads)
        if not nxt:
            return out
        off += nxt


class ProcPoller(threading.Thread):
    """Per-program CPU and memory (grouped by name, like Task Manager's app groups).
    Scans once a second, only while the Processes tab is open."""

    N = HIST  # 60 samples x 1 s

    def __init__(self):
        super().__init__(daemon=True)
        self.active = False
        self.wake = threading.Event()
        self.rows = []
        self.total_procs = self.total_threads = 0
        self.ready = False
        self._hist = {}
        self._prev = None
        self._prev_t = 0.0

    def set_active(self, on):
        if on != self.active:
            self.active = on
            self.wake.set()

    def _scan(self, ncpu):
        snap, now = process_snapshot(), time.monotonic()
        prev, dt = self._prev, now - self._prev_t
        self._prev, self._prev_t = snap, now
        if prev is None or dt <= 0 or dt > 5:  # need two snapshots close together for CPU %
            return False
        scale = 100 / (dt * 1e7 * ncpu)  # 100 ns units -> % of the whole machine, like Task Manager
        groups = {}
        count = threads = 0
        for key, (name, cpu_t, priv, nt) in snap.items():
            if key[0] == 0:  # "System Idle Process" is idle time, not a process
                continue
            old = prev.get(key)
            cpu = (cpu_t - old[1]) * scale if old else 0.0
            name = name.removesuffix(".exe") or f"PID {key[0]}"
            g = groups.get(name)
            if g is None:
                g = groups[name] = [0.0, 0, 0, 0]
            g[0] += max(0.0, cpu)
            g[1] += priv
            g[2] += 1
            g[3] += nt
            count += 1
            threads += nt
        hist, rows = {}, []
        for name, (cpu, mem, n, nt) in groups.items():
            h = self._hist.get(name) or deque([0.0] * self.N, maxlen=self.N)
            h.append(cpu)
            hist[name] = h
            rows.append((name, cpu, mem, n, nt, list(h)))
        self._hist = hist
        self.rows = rows
        self.total_procs, self.total_threads = count, threads
        return True

    def run(self):
        ncpu = psutil.cpu_count() or 1
        while True:
            if not self.active:
                self.wake.wait()
                self.wake.clear()
                continue
            t = time.monotonic()
            try:
                if self._scan(ncpu):
                    self.ready = True
            except Exception:
                pass
            self.wake.wait(max(0.1, 1.0 - (time.monotonic() - t)))
            self.wake.clear()


class SensorPoller(threading.Thread):
    """CPU temperature from LibreHardwareMonitor's local web server (Options -> Remote
    Web Server -> Run). Windows doesn't expose Ryzen temps to normal programs."""

    CPU_KEYS = ("core (tctl/tdie)", "cpu package", "tctl/tdie", "tdie", "tctl", "package",
                "core max", "core average")

    GROUPS = ("Temperatures", "Fans", "Powers", "Voltages", "Clocks", "Load", "Controls", "Data", "SmallData",
              "Throughput", "Currents", "Energy", "Factors", "Levels", "Frequencies", "Timing")

    def __init__(self, url):
        super().__init__(daemon=True)
        self.url = url
        self.cpu_temp = None
        self.ok = False
        self.tree = []  # [{"name", "kind", "groups": {group: [(sensor, value, unit, min, max)]}}]
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # localhost: no proxy

    @staticmethod
    def _split(v):
        m = re.match(r"\s*(-?[\d.,]+)\s*(.*)", v or "")
        if not m:
            return None, ""
        try:
            return float(m.group(1).replace(",", ".")), m.group(2).strip()
        except ValueError:
            return None, ""

    @classmethod
    def parse_tree(cls, root):
        """Every sensor, grouped by hardware (CPU, motherboard, GPU, drives...) and type."""
        hardware = []

        def walk(node, hw, group, depth):
            text = node.get("Text") or ""
            kids = node.get("Children") or []
            if not kids and node.get("Value") and hw is not None and group:
                v, unit = cls._split(node["Value"])
                if v is not None:
                    hw["groups"].setdefault(group, []).append(
                        (text, v, unit, cls._split(node.get("Min"))[0], cls._split(node.get("Max"))[0]))
                return
            if text in cls.GROUPS:
                group = text
            elif depth >= 2 and kids:  # a hardware item (depth 0 = root, 1 = the computer)
                img = (node.get("ImageURL") or "").lower()
                kind = os.path.splitext(os.path.basename(img))[0] or "chip"
                hw = {"name": text, "kind": kind, "groups": {}}
                hardware.append(hw)
                group = None
            for k in kids:
                walk(k, hw, group, depth + 1)
        walk(root, None, None, 0)
        return [h for h in hardware if h["groups"]]

    def find(self, kinds, group, prefer=()):
        """First sensor value of a type on matching hardware, preferring names containing `prefer` words."""
        for hw in self.tree:
            if hw["kind"] not in kinds:
                continue
            rows = hw["groups"].get(group) or []
            for word in prefer:
                for name, v, *_ in rows:
                    if word in name.lower():
                        return v
            if rows:
                return rows[0][1]
        return None

    @staticmethod
    def _num(v):
        try:
            return float(v.split()[0].replace(",", "."))
        except (ValueError, IndexError):
            return None

    @classmethod
    def parse(cls, root):
        found = {}

        def walk(node, in_cpu):
            cpu = in_cpu or "cpu" in (node.get("ImageURL") or "").lower()
            val = node.get("Value") or ""
            if cpu and "°C" in val:
                found.setdefault((node.get("Text") or "").lower(), cls._num(val))
            for ch in node.get("Children") or []:
                walk(ch, cpu)
        walk(root, False)
        for k in cls.CPU_KEYS:
            if found.get(k) is not None:
                return found[k]
        temps = [v for v in found.values() if v is not None]
        return max(temps) if temps else None

    def run(self):
        while True:
            try:
                with self.opener.open(self.url, timeout=0.8) as r:
                    data = json.load(r)
                self.cpu_temp = self.parse(data)
                self.tree = self.parse_tree(data)
                self.ok = bool(self.tree)
                time.sleep(2)
            except Exception:
                self.ok, self.cpu_temp, self.tree = False, None, []
                time.sleep(10)  # not running: check again occasionally


class History:
    """Longer history for the History tab: every second for the last hour, plus 10-second
    averages for the whole session (up to 24 h). About 1 MB of memory at most."""

    KEYS = ("cpu", "cpu_temp", "gpu", "gpu_temp", "gpu_power", "ram", "down", "up")
    RANGES = {"10m": 600, "1h": 3600, "session": None}
    POINTS = 600  # a chart never draws more than this many points

    def __init__(self, start=None):
        self.start = start or time.time()
        self.fine = deque(maxlen=3600)
        self.coarse = deque(maxlen=8640)
        self._acc = []

    @staticmethod
    def _avg(rows):
        out = []
        for col in zip(*rows):
            vals = [v for v in col if v is not None]
            out.append(sum(vals) / len(vals) if vals else None)
        return tuple(out)

    def add(self, t, vals):
        self.fine.append((t, tuple(vals)))
        self._acc.append(tuple(vals))
        if len(self._acc) >= 10:
            self.coarse.append((t, self._avg(self._acc)))
            self._acc = []

    def series(self, rng):
        """[(time, values)] for a range, averaged down to at most POINTS points."""
        span = self.RANGES[rng]
        if span:
            rows = list(self.fine)[-span:]
        else:  # whole session: 10 s averages, plus the partly filled current bucket
            rows = list(self.coarse)
            if self._acc and self.fine:
                rows.append((self.fine[-1][0], self._avg(self._acc)))
        k = max(1, -(-len(rows) // self.POINTS))
        if k == 1:
            return rows
        return [(rows[min(i + k, len(rows)) - 1][0], self._avg([r[1] for r in rows[i:i + k]]))
                for i in range(0, len(rows), k)]


TEMP_F = False  # display temperatures in Fahrenheit (settings); stored and compared in Celsius


def fmt_temp(c, digits=0):
    if c is None:
        return "N/A"
    return f"{c * 9 / 5 + 32:.{digits}f} °F" if TEMP_F else f"{c:.{digits}f} °C"


class Recorder:
    """Logs one row per second to Documents\\PULSE Logs\\pulse_<date>_<time>.csv."""

    COLS = ("time,cpu_pct,cpu_mhz,cpu_temp_c,ram_pct,ram_used_gb,gpu_pct,gpu_temp_c,gpu_power_w,"
            "vram_used_mb,net_down_Bps,net_up_Bps,disk_read_Bps,disk_write_Bps")

    def __init__(self):
        self.f = None
        self.path = None
        self.t0 = 0.0

    @property
    def active(self):
        return self.f is not None

    @staticmethod
    def folder():
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
            docs = os.path.expandvars(winreg.QueryValueEx(k, "Personal")[0])
        except OSError:
            docs = os.path.expanduser("~/Documents")
        return os.path.join(docs, "PULSE Logs")

    def start(self):
        d = self.folder()
        os.makedirs(d, exist_ok=True)
        self.path = os.path.join(d, time.strftime("pulse_%Y-%m-%d_%H%M%S.csv"))
        self.f = open(self.path, "w", newline="", encoding="utf-8")
        self.f.write(self.COLS + "\n")
        self.t0 = time.monotonic()
        self.rows = 0
        self.acc = {k: [0.0, 0, None] for k in self.SUMMARY_KEYS}  # sum, count, peak
        self.net = [0.0, 0.0]  # bytes received / sent while recording

    SUMMARY_KEYS = ("cpu", "cpu_temp", "gpu", "gpu_temp", "gpu_power", "ram")

    def write(self, s):
        g = s.gpu or {}
        f = lambda v, p=1: "" if v is None else f"{v:.{p}f}"  # noqa: E731
        row = (time.strftime("%Y-%m-%d %H:%M:%S"), f(s.cpu), f(s.freq, 0), f(s.cpu_temp),
               f(s.vm.percent), f(s.vm.used / 2**30, 2), f(g.get("util")), f(g.get("temp")),
               f(g.get("power")), f(g.get("mem_used"), 0), f(s.down, 0), f(s.up, 0),
               f(s.dread, 0), f(s.dwrite, 0))
        self.f.write(",".join(row) + "\n")
        self.f.flush()
        self.rows += 1
        for k, v in zip(self.SUMMARY_KEYS, (s.cpu, s.cpu_temp, g.get("util"), g.get("temp"), g.get("power"),
                                            s.vm.percent)):
            if v is not None:
                a = self.acc[k]
                a[0] += v
                a[1] += 1
                a[2] = v if a[2] is None else max(a[2], v)
        self.net[0] += s.down
        self.net[1] += s.up

    def stop(self):
        """Close the log. Returns a summary of the session (averages and peaks), or None."""
        if not self.f:
            return None
        self.f.close()
        self.f = None
        stats = {k: ((a[0] / a[1]) if a[1] else None, a[2]) for k, a in self.acc.items()}
        return {"duration": time.monotonic() - self.t0, "rows": self.rows, "path": self.path, "stats": stats,
                "down": self.net[0], "up": self.net[1]}


class Tray:
    """Notification-area icon: live readings in the tooltip, a right-click menu, and Windows
    notifications for alerts. Built directly on Shell_NotifyIcon, so no extra packages."""

    WM_TRAY = 0x8001  # WM_APP + 1

    class NID(ctypes.Structure):  # NOTIFYICONDATAW
        _fields_ = [("cbSize", ctypes.c_uint32), ("hWnd", ctypes.c_void_p), ("uID", ctypes.c_uint32),
                    ("uFlags", ctypes.c_uint32), ("uCallbackMessage", ctypes.c_uint32), ("hIcon", ctypes.c_void_p),
                    ("szTip", ctypes.c_wchar * 128), ("dwState", ctypes.c_uint32), ("dwStateMask", ctypes.c_uint32),
                    ("szInfo", ctypes.c_wchar * 256), ("uVersion", ctypes.c_uint32),
                    ("szInfoTitle", ctypes.c_wchar * 64), ("dwInfoFlags", ctypes.c_uint32),
                    ("guidItem", ctypes.c_ubyte * 16), ("hBalloonIcon", ctypes.c_void_p)]

    def __init__(self, icon_path, on_event):
        u32, k32 = ctypes.windll.user32, ctypes.windll.kernel32
        self.u32, self.on_event = u32, on_event
        self.shell = ctypes.windll.shell32
        self.shell.Shell_NotifyIconW.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
        u32.DefWindowProcW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        u32.DefWindowProcW.restype = ctypes.c_ssize_t
        u32.CreateWindowExW.restype = ctypes.c_void_p
        u32.CreateWindowExW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint] + \
            [ctypes.c_int] * 4 + [ctypes.c_void_p] * 4
        u32.LoadImageW.restype = ctypes.c_void_p
        u32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_uint]
        u32.CreatePopupMenu.restype = ctypes.c_void_p
        u32.AppendMenuW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p]
        u32.TrackPopupMenu.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_void_p, ctypes.c_void_p]
        u32.DestroyMenu.argtypes = [ctypes.c_void_p]
        u32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
        u32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
        u32.DestroyWindow.argtypes = [ctypes.c_void_p]
        k32.GetModuleHandleW.restype = ctypes.c_void_p
        WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t,
                                     ctypes.c_ssize_t)

        class WNDCLASS(ctypes.Structure):
            _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                        ("cbWndExtra", ctypes.c_int), ("hInstance", ctypes.c_void_p), ("hIcon", ctypes.c_void_p),
                        ("hCursor", ctypes.c_void_p), ("hbrBackground", ctypes.c_void_p),
                        ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p)]
        self._proc = WNDPROC(self._wndproc)  # keep a reference, or Windows calls freed memory
        hinst = k32.GetModuleHandleW(None)
        cls_name = f"PULSETray{os.getpid()}"
        wc = WNDCLASS(0, self._proc, 0, 0, hinst, None, None, None, None, cls_name)
        u32.RegisterClassW(ctypes.byref(wc))
        # a hidden normal window (not message-only) so it hears "TaskbarCreated" after Explorer restarts
        self.hwnd = u32.CreateWindowExW(0, cls_name, "PULSE tray", 0, 0, 0, 0, 0, None, None, hinst, None)
        if not self.hwnd:
            raise OSError("tray window failed")
        self.taskbar_created = u32.RegisterWindowMessageW("TaskbarCreated")
        size = u32.GetSystemMetrics(49)  # SM_CXSMICON
        self.icon = u32.LoadImageW(None, icon_path, 1, size, size, 0x10) if os.path.exists(icon_path) else None
        self.tip_text = "PULSE"
        if not self._shell(0, 0x1 | 0x2 | 0x4):  # NIM_ADD with MESSAGE | ICON | TIP
            raise OSError("tray icon failed")

    def _nid(self, flags):
        n = self.NID()
        n.cbSize = ctypes.sizeof(self.NID)
        n.hWnd, n.uID, n.uFlags = self.hwnd, 1, flags
        n.uCallbackMessage, n.hIcon = self.WM_TRAY, self.icon
        n.szTip = self.tip_text[:127]
        return n

    def _shell(self, msg, flags, nid=None):
        return bool(self.shell.Shell_NotifyIconW(msg, ctypes.byref(nid or self._nid(flags))))

    def _wndproc(self, hwnd, msg, wparam, lparam):
        try:
            if msg == self.WM_TRAY:
                ev = lparam & 0xFFFF
                if ev == 0x202:  # WM_LBUTTONUP
                    self.on_event("left")
                elif ev in (0x205, 0x7B):  # WM_RBUTTONUP, WM_CONTEXTMENU
                    self.on_event("menu")
                return 0
            if msg == self.taskbar_created:  # Explorer restarted: put the icon back
                self._shell(0, 0x1 | 0x2 | 0x4)
                return 0
        except Exception:
            pass
        return self.u32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def tip(self, text):
        if text != self.tip_text:
            self.tip_text = text
            self._shell(1, 0x4)  # NIM_MODIFY, NIF_TIP

    def notify(self, title, text):
        """Windows notification (shown as a toast on Windows 10/11)."""
        n = self._nid(0x10)  # NIF_INFO
        n.szInfoTitle, n.szInfo = title[:63], text[:255]
        n.dwInfoFlags = 0x2 | 0x80  # NIIF_WARNING | NIIF_RESPECT_QUIET_TIME
        return self._shell(1, 0, n)

    def menu(self, items):
        """items: (id, label, checked) or None for a separator. Returns the chosen id or 0."""
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        m = self.u32.CreatePopupMenu()
        for it in items:
            if it is None:
                self.u32.AppendMenuW(m, 0x800, 0, None)  # MF_SEPARATOR
            else:
                self.u32.AppendMenuW(m, 0x8 if it[2] else 0, it[0], it[1])  # MF_CHECKED
        pt = POINT()
        self.u32.GetCursorPos(ctypes.byref(pt))
        self.u32.SetForegroundWindow(self.hwnd)  # so the menu closes when clicking elsewhere
        cmd = self.u32.TrackPopupMenu(m, 0x100 | 0x2 | 0x20, pt.x, pt.y, 0, self.hwnd, None)  # RETURNCMD
        self.u32.PostMessageW(self.hwnd, 0, 0, 0)
        self.u32.DestroyMenu(m)
        return cmd

    def remove(self):
        self._shell(2, 0)  # NIM_DELETE
        self.u32.DestroyWindow(self.hwnd)


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_command():
    """How Windows should launch PULSE at sign-in (hidden in the tray)."""
    if getattr(sys, "frozen", False):  # PULSE.exe
        return f'"{sys.executable}" --tray'
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    return f'"{pyw if os.path.exists(pyw) else sys.executable}" "{os.path.abspath(__file__)}" --tray'


def get_autostart():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            return bool(winreg.QueryValueEx(k, "PULSE")[0])
    except OSError:
        return False


def set_autostart(on):
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if on:
            winreg.SetValueEx(k, "PULSE", 0, winreg.REG_SZ, autostart_command())
        else:
            try:
                winreg.DeleteValue(k, "PULSE")
            except FileNotFoundError:
                pass


# ---------------------------------------------------------------- settings
SETTINGS_PATH = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "PULSE", "settings.json")
DEFAULTS = {
    "geometry": None, "mini_geometry": None, "maximized": False,
    "tab": "overview", "pinned": False, "mini": False, "proc_sort": "cpu",
    "splash": True,  # startup screen while sensors warm up (or launch with --no-splash)
    "theme": "pulse",  # pulse, synthwave, terminal, nord, ember, glacier, graphite, daylight
    "temp_unit": "C",  # C or F
    "ui_scale": 1.0,  # extra UI size on top of Windows display scaling (0.8 - 2.0)
    "fps": 30,  # animation frame rate: 30 (smooth) or 15 (eco)
    "history_range": "10m",  # 10m, 1h or session
    "tray": True,  # show a tray icon (live readings in its tooltip, menu, alert notifications)
    "minimize_to_tray": False,  # minimising hides PULSE to the tray instead of the taskbar
    "notifications": True,  # Windows notifications for new alerts
    "lhm_url": "http://localhost:8085/data.json",
    # alert limits; an alert fires after 3 consecutive seconds at or above the limit
    "alerts": {"cpu_load": 95, "cpu_temp": 90, "gpu_temp": 83, "ram": 90, "vram": 95, "disk": 95},
}


def load_settings():
    cfg = json.loads(json.dumps(DEFAULTS))  # deep copy
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            saved = json.load(f)
        for k, v in saved.items():
            if k == "alerts" and isinstance(v, dict):
                cfg["alerts"].update({a: b for a, b in v.items() if isinstance(b, (int, float))})
            elif k in cfg:
                cfg[k] = v
    except (OSError, ValueError):
        pass
    return cfg


def save_settings(cfg):
    try:
        os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
        tmp = SETTINGS_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, SETTINGS_PATH)
    except OSError:
        pass


def safe_geometry(geom, default):
    """Saved geometry, nudged back on-screen if a monitor was unplugged since."""
    m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", geom or "")
    if not m:
        return default
    w, h, x, y = map(int, m.groups())
    try:
        gsm = ctypes.windll.user32.GetSystemMetrics
        vx, vy, vw, vh = gsm(76), gsm(77), gsm(78), gsm(79)  # virtual screen (all monitors)
        x = min(max(x, vx - w + 120), vx + vw - 120)
        y = min(max(y, vy), vy + vh - 80)
    except Exception:
        pass
    return f"{w}x{h}+{x}+{y}"


class Layered:
    """Canvas wrapper: items are tagged 's' (static, redrawn per sample) or
    'a' (animated, redrawn every frame). In 'a' mode static draws are skipped."""

    def __init__(self, cv):
        self.cv = cv
        self.cur = "s"
        self.mode = "both"
        self.extra = ()  # extra tags added to every item created (e.g. "overlay")

    def __getattr__(self, name):
        fn = getattr(self.cv, name)
        if not name.startswith("create_"):
            return fn

        def make(*a, **k):
            if self.mode != "both" and self.cur != self.mode:
                return None
            extra = k.pop("tags", ())
            k["tags"] = (self.cur,) + ((extra,) if isinstance(extra, str) else tuple(extra)) + self.extra
            return fn(*a, **k)
        return make


class Stats:
    def __init__(self, lhm_url=DEFAULTS["lhm_url"]):
        self.cpu_name = self._cpu_name()
        self.cpu_temp = None
        self.sensors = SensorPoller(lhm_url)
        self.sensors.start()
        self.procs = ProcPoller()
        self.procs.start()
        self.cpu_hist = deque([0] * HIST, maxlen=HIST)
        self.gpu_hist = deque([0] * HIST, maxlen=HIST)
        self.ram_hist = deque([0] * HIST, maxlen=HIST)
        self.down_hist = deque([0] * HIST, maxlen=HIST)
        self.up_hist = deque([0] * HIST, maxlen=HIST)
        self.cores = []
        self.core_hist = []
        self.gpu_rows = {k: deque([0] * HIST, maxlen=HIST) for k in ("UTIL", "TEMP", "POWER", "VRAM")}
        self.cpu = 0
        self.freq = 0
        self.slow = SlowPoller()
        self.slow.start()
        self.net = NetPoller()
        self.net.start()
        self.vm, self.swap = self.slow.vm, self.slow.swap
        self.disks = []
        self.nproc = 0
        self.down = self.up = 0
        self.dread = self.dwrite = 0
        self._dio = psutil.disk_io_counters()
        self._t = time.monotonic()  # monotonic: immune to system clock changes
        psutil.cpu_percent(percpu=True)
        self.clock = CpuClock()
        self.history = History()
        self.gpu = None
        self.gpu_poller = None
        self.generic = None
        try:  # NVIDIA: full detail from the driver
            self.nvml = NVML()
            self.gpu_source = "nvml"
        except Exception:
            self.nvml = None
            try:  # any GPU: utilisation + memory from Windows' counters
                self.generic = GenericGPU()
                self.gpu_source = "generic"
            except Exception:
                self.gpu_poller = GPUPoller()
                self.gpu_poller.start()
                self.gpu_source = "nvidia-smi"
        self._t -= 1.0  # first frame samples immediately

    @staticmethod
    def _cpu_name():
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                               r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
        except Exception:
            return platform.processor() or "CPU"

    def update(self):
        now = time.monotonic()
        dt = max(now - self._t, 1e-3)
        self._t = now

        self.cores = psutil.cpu_percent(percpu=True)
        self.cpu = sum(self.cores) / len(self.cores)
        if not self.core_hist:
            self.core_hist = [deque([0] * HIST, maxlen=HIST) for _ in self.cores]
        for hist, v in zip(self.core_hist, self.cores):
            hist.append(v)
        self.freq = self.clock.read()
        self.cpu_temp = self.sensors.cpu_temp
        self.cpu_hist.append(self.cpu)

        sp = self.slow
        self.vm, self.swap = sp.vm, sp.swap
        self.ram_hist.append(self.vm.percent)

        self.down, self.up = self.net.down, self.net.up
        self.down_hist.append(self.down)
        self.up_hist.append(self.up)

        dio = psutil.disk_io_counters()
        if dio and self._dio:
            self.dread = max(0, dio.read_bytes - self._dio.read_bytes) / dt
            self.dwrite = max(0, dio.write_bytes - self._dio.write_bytes) / dt
        self._dio = dio

        self.disks = sp.disks
        self.nproc = sp.nproc

        try:
            if self.nvml:
                self.gpu = self.nvml.read()
            elif self.generic:
                self.gpu = self.generic.read()
                if self.sensors.ok:  # fill in what Windows' counters don't have
                    kinds = ("ati", "amd", "intel", "nvidia", "gpu")
                    self.gpu["temp"] = self.sensors.find(kinds, "Temperatures", ("core", "gpu", "edge"))
                    self.gpu["power"] = self.sensors.find(kinds, "Powers", ("package", "total", "gpu"))
                    self.gpu["clock"] = self.sensors.find(kinds, "Clocks", ("core", "gpu"))
            else:
                self.gpu = self.gpu_poller.data
        except Exception:
            self.gpu = None
        g = self.gpu or {}
        self.history.add(time.time(), (self.cpu, self.cpu_temp, g.get("util"), g.get("temp"), g.get("power"),
                                       self.vm.percent, self.down, self.up))
        self.gpu_hist.append(g.get("util") or 0)
        pl = g.get("power_limit") or 1
        mt = g.get("mem_total") or 1
        for key, val in (("UTIL", g.get("util") or 0), ("TEMP", min(max(((g.get("temp") or 30) - 30) / 60 * 100, 0), 100)),
                         ("POWER", (g.get("power") or 0) / pl * 100),
                         ("VRAM", (g.get("mem_used") or 0) / mt * 100)):
            self.gpu_rows[key].append(val)


# ---------------------------------------------------------------- demo mode
# Simulated "gaming PC" with fictional programs and documentation-only IP addresses
# (RFC 5737: 192.0.2.x, 198.51.100.x, 203.0.113.x). Nothing is read from the real machine.
DEMO_HOST = "DEMO-RIG  ·  Windows 11"
DEMO_UPTIME = 3 * 86400 + 7 * 3600 + 42 * 60


def _wave(t, *parts):
    """Smooth pseudo-random signal: sum of sines (amplitude, frequency, phase)."""
    return sum(a * math.sin(t * f + p) for a, f, p in parts)


class DemoNet:
    """Stands in for NetPoller: same attributes, simulated traffic at 10 samples/s."""

    def __init__(self):
        self.fast = False
        self.seq = 0
        self.t = time.monotonic()
        self.wave_down = deque((self._down(self.t - (WAVE_N - i) / 10) for i in range(WAVE_N)), maxlen=WAVE_N)
        self.wave_up = deque((self._up(self.t - (WAVE_N - i) / 10) for i in range(WAVE_N)), maxlen=WAVE_N)
        self.down = self.up = 0.0
        self.peak_down, self.peak_up = 11.8 * 2**20, 1.4 * 2**20
        self.total_recv, self.total_sent = int(148.3 * 2**30), int(21.6 * 2**30)
        self.established, self.listening, self.udp, self.remote_hosts = 38, 24, 31, 17
        self.conns_ready = True
        self.conn_top = [("Cyberforge", 9, "203.0.113.24:27015"), ("chrome", 14, "198.51.100.7:443"),
                         ("StarfallLauncher", 4, "198.51.100.19:443"), ("Spotify", 3, "192.0.2.44:4070"),
                         ("obs64", 2, "203.0.113.80:1935")]
        self.conn_top.sort(key=lambda e: -e[1])
        self._eth = (deque([0.0] * HIST, maxlen=HIST), deque([0.0] * HIST, maxlen=HIST))
        self._wifi = (deque([0.0] * HIST, maxlen=HIST), deque([0.0] * HIST, maxlen=HIST))
        for i in range(HIST):  # history so the heat strips start full
            self._second(self.t - (HIST - i))
        threading.Thread(target=self._run, daemon=True).start()

    @staticmethod
    def _down(t):  # a game download in bursts over steady streaming
        burst = max(0.0, math.sin(t * 0.33)) ** 3 * 7.5 + max(0.0, math.sin(t * 1.9 + 1)) ** 8 * 2.5
        return max(0.0, (1.1 + burst + _wave(t, (0.25, 3.1, 0), (0.15, 7.3, 2))) * 2**20)

    @staticmethod
    def _up(t):
        return max(0.0, (190 + _wave(t, (70, 1.3, 0.5), (40, 4.1, 1), (25, 9.7, 3))) * 1024)

    def _second(self, t):
        self.down, self.up = self._down(t), self._up(t)
        wd, wu = self.down * 0.004 + 18e3 + _wave(t, (9e3, 0.7, 0)), 6e3 + _wave(t, (3e3, 1.1, 1))
        for hist, d, u in ((self._eth, self.down, self.up), (self._wifi, max(0, wd), max(0, wu))):
            hist[0].append(NetPoller.scaled(d))
            hist[1].append(NetPoller.scaled(u))
        self.nic_view = [("Ethernet", self.down, self.up, list(self._eth[0]), list(self._eth[1]), 2500, 1),
                         ("Wi-Fi", max(0, wd), max(0, wu), list(self._wifi[0]), list(self._wifi[1]), 866, 0)]

    def set_fast(self, on):
        self.fast = on

    def _run(self):
        n = 0
        while True:
            time.sleep(0.1)
            t = time.monotonic()
            self.wave_down.append(self._down(t))
            self.wave_up.append(self._up(t))
            self.seq += 1
            n += 1
            if n % 10 == 0:
                self._second(t)


class DemoProcs:
    """Stands in for ProcPoller with fictional programs."""

    # name, typical CPU %, memory (MB), processes, threads
    APPS = [("Cyberforge", 17.5, 6900, 1, 96), ("chrome", 3.1, 2150, 22, 410), ("obs64", 4.2, 620, 1, 48),
            ("StarfallLauncher", 1.2, 410, 4, 58), ("dwm", 1.4, 140, 1, 24), ("Spotify", 0.9, 380, 6, 82),
            ("MsMpEng", 0.7, 260, 1, 52), ("System", 0.6, 0.2, 1, 240), ("audiodg", 0.6, 22, 1, 9),
            ("svchost", 0.5, 520, 74, 980), ("PULSE", 0.5, 46, 1, 14), ("explorer", 0.4, 180, 1, 88),
            ("SearchHost", 0.1, 95, 1, 40), ("csrss", 0.1, 3, 2, 30), ("lsass", 0.1, 11, 1, 12),
            ("RuntimeBroker", 0.05, 24, 5, 40), ("Notepad++", 0.02, 18, 1, 6), ("ctfmon", 0.01, 12, 1, 10),
            ("fontdrvhost", 0.0, 6, 2, 10), ("winlogon", 0.0, 5, 1, 6), ("sihost", 0.0, 27, 1, 14)]

    def __init__(self, t):
        self.ready = True
        self.total_procs, self.total_threads = 284, 3912
        self._hist = {a[0]: deque([0.0] * HIST, maxlen=HIST) for a in self.APPS}
        for i in range(HIST):
            self.step(t - (HIST - i))

    def set_active(self, on):
        pass

    def step(self, t):
        rows = []
        for k, (name, cpu, mem, n, nt) in enumerate(self.APPS):
            v = max(0.0, cpu * (1 + 0.35 * math.sin(t * (0.4 + k * 0.13) + k) + 0.15 * math.sin(t * 2.3 + k * 2)))
            self._hist[name].append(v)
            mem_b = mem * 2**20 * (1 + 0.02 * math.sin(t * 0.05 + k))
            rows.append((name, v, mem_b, n, nt, list(self._hist[name])))
        self.rows = rows


class DemoSensors:
    """Stands in for SensorPoller (LibreHardwareMonitor) with a simulated sensor tree."""

    ok = True
    url = "demo"

    def __init__(self):
        self.tree = []
        self.cpu_temp = None

    def find(self, kinds, group, prefer=()):
        return None

    def step(self, t, L, cpu_t, gpu_t, gpu_p):
        w = lambda a, f, p=0: a * math.sin(t * f + p)  # noqa: E731
        cpu_fan = 780 + 620 * L + w(30, 0.4)
        self.cpu_temp = cpu_t
        self.tree = [
            {"name": "AMD Ryzen 7 7800X3D", "kind": "cpu", "groups": {
                "Temperatures": [("Core (Tctl/Tdie)", cpu_t, "°C", 38.1, 82.4), ("CCD1 (Tdie)", cpu_t - 4 + w(1, 0.7), "°C", 35.0, 78.9)],
                "Powers": [("Package", 38 + 52 * L + w(4, 0.9), "W", 21.4, 98.6), ("Core", 24 + 40 * L + w(3, 1.1), "W", 9.8, 71.2)],
                "Voltages": [("Core (SVI3 TFN)", 1.12 + 0.06 * L + w(0.01, 2.1), "V", 0.92, 1.26)]}},
            {"name": "ASRock B650I Lightning WiFi", "kind": "mainboard", "groups": {
                "Temperatures": [("Motherboard", 34 + 4 * L + w(0.5, 0.05), "°C", 31.0, 39.5),
                                 ("VRM MOS", 41 + 15 * L + w(1, 0.08), "°C", 36.0, 61.0),
                                 ("Chipset", 52 + 6 * L + w(0.6, 0.04), "°C", 47.0, 59.0)],
                "Fans": [("CPU Fan", cpu_fan, "RPM", 610.0, 1590.0), ("Chassis Fan #1", 640 + 540 * L + w(20, 0.3), "RPM", 520.0, 1240.0),
                         ("Chassis Fan #2", 620 + 520 * L + w(25, 0.35, 1), "RPM", 500.0, 1210.0)],
                "Voltages": [("+12V", 12.07 + w(0.02, 1.3), "V", 12.0, 12.14), ("+5V", 5.02 + w(0.01, 1.1), "V", 4.98, 5.05),
                             ("+3.3V", 3.31 + w(0.005, 0.9), "V", 3.29, 3.33)]}},
            {"name": "NVIDIA GeForce RTX 4070 SUPER", "kind": "nvidia", "groups": {
                "Temperatures": [("GPU Core", gpu_t, "°C", 31.0, 69.8), ("GPU Hot Spot", gpu_t + 11 + w(0.8, 0.6), "°C", 41.0, 82.1),
                                 ("GPU Memory Junction", gpu_t + 8, "°C", 38.0, 76.0)],
                "Fans": [("GPU Fan 1", 900 + 900 * L + w(25, 0.25), "RPM", 0.0, 1890.0), ("GPU Fan 2", 920 + 880 * L + w(25, 0.27, 2), "RPM", 0.0, 1870.0)],
                "Powers": [("GPU Package", gpu_p, "W", 12.0, 214.0)]}},
            {"name": "Samsung SSD 990 PRO 2TB", "kind": "hdd", "groups": {
                "Temperatures": [("Composite", 46 + 5 * L + w(0.7, 0.06), "°C", 38.0, 55.0)]}},
            {"name": "WD Black SN850X 4TB", "kind": "hdd", "groups": {
                "Temperatures": [("Composite", 43 + 3 * L + w(0.5, 0.05, 1), "°C", 36.0, 51.0)]}},
        ]


class DemoStats:
    """Stands in for Stats: a simulated mid-game gaming PC."""

    def __init__(self):
        self.cpu_name = "AMD Ryzen 7 7800X3D 8-Core Processor"
        n = 16
        self.cores = [0.0] * n
        self.core_hist = [deque([0.0] * HIST, maxlen=HIST) for _ in range(n)]
        self.cpu_hist, self.gpu_hist, self.ram_hist, self.down_hist, self.up_hist = (
            deque([0.0] * HIST, maxlen=HIST) for _ in range(5))
        self.gpu_rows = {k: deque([0.0] * HIST, maxlen=HIST) for k in ("UTIL", "TEMP", "POWER", "VRAM")}
        self.nproc = 284
        self.gpu_source = "nvml"
        t, wall = time.monotonic(), time.time()
        self.net = DemoNet()
        self.procs = DemoProcs(t)
        self.sensors = DemoSensors()
        self.history = History(start=wall - 7200)
        for i in range(7200):  # a 2-hour session so far: fills the History tab and the 60 s graphs
            self._sample(t - (7200 - i))
            g = self.gpu
            self.history.add(wall - (7200 - i), (self.cpu, self.cpu_temp, g["util"], g["temp"], g["power"],
                                                 self.vm.percent, self.down, self.up))
        self._t = time.monotonic() - 1.0

    @staticmethod
    def _load(t):
        """Session shape: playing, with a few minutes in menus every half hour."""
        x = t % 1800
        return 0.3 + 0.7 * min(1.0, max(0.0, abs(x - 75) / 30 - 2)) if x < 210 else 1.0

    def _sample(self, t):
        c = []
        L = self._load(t)
        bases = (64, 38, 58, 21, 49, 17, 41, 13, 26, 11, 19, 9, 15, 8, 12, 7)  # a few busy game threads
        for i, base in enumerate(bases):
            base *= L
            v = base + _wave(t, (base * 0.22, 0.6 + i * 0.07, i), (base * 0.1 + 2, 2.7 + i * 0.11, i * 2))
            c.append(min(100.0, max(1.0, v)))
        self.cores = c
        self.cpu = sum(c) / len(c)
        for hist, v in zip(self.core_hist, c):
            hist.append(v)
        self.cpu_hist.append(self.cpu)
        self.freq = 4850 + _wave(t, (45, 0.9, 0), (20, 3.3, 1))
        self.cpu_temp = 48 + 21 * L + _wave(t, (2.5, 0.21, 0), (0.8, 1.7, 1), (1.5, 0.003, 2))
        total = 32 * 2**30
        used = total * (0.56 + 0.02 * math.sin(t * 0.05))
        self.vm = SimpleNamespace(total=total, used=used, available=total - used, percent=used / total * 100)
        self.swap = SimpleNamespace(total=8 * 2**30, used=1.1 * 2**30, percent=13.75)
        self.ram_hist.append(self.vm.percent)
        self.down, self.up = self.net._down(t), self.net._up(t)
        self.down_hist.append(self.down)
        self.up_hist.append(self.up)
        self.dread = max(0.0, (14 + _wave(t, (12, 0.8, 0), (6, 3.9, 2))) * 2**20)
        self.dwrite = max(0.0, (3 + _wave(t, (2.5, 1.2, 1))) * 2**20)
        tb = 2**40
        self.disks = [("C:", SimpleNamespace(total=1.82 * tb, used=0.76 * tb, percent=41.8)),
                      ("D:", SimpleNamespace(total=3.64 * tb, used=2.47 * tb, percent=67.9))]
        util = 66 * L + _wave(t, (6, 0.5, 0), (3, 2.9, 1))
        temp = 42 + 22 * L + _wave(t, (1.6, 0.17, 0), (0.6, 1.3, 2), (1.2, 0.002, 1))
        power = 38 + 113 * L + _wave(t, (9, 0.6, 1), (4, 3.1, 0))
        mem_used = 8120 + _wave(t, (120, 0.09, 0))
        self.gpu = {"name": "NVIDIA GeForce RTX 4070 SUPER", "util": util, "temp": temp, "mem_used": mem_used,
                    "mem_total": 12282.0, "power": power, "power_limit": 220.0,
                    "clock": 2715 + _wave(t, (35, 0.8, 1)), "fan": 30 + 26 * L + _wave(t, (2, 0.3, 0)),
                    "mem_clock": 10501.0, "pstate": 0 if L > 0.6 else 2}
        self.sensors.step(t, L, self.cpu_temp, temp, power)
        self.gpu_hist.append(util)
        for key, val in (("UTIL", util), ("TEMP", (temp - 30) / 60 * 100), ("POWER", power / 220 * 100),
                         ("VRAM", mem_used / 12282 * 100)):
            self.gpu_rows[key].append(val)

    def update(self):
        self._t = time.monotonic()
        self._sample(self._t)
        self.procs.step(self._t)
        g = self.gpu
        self.history.add(time.time(), (self.cpu, self.cpu_temp, g["util"], g["temp"], g["power"],
                                       self.vm.percent, self.down, self.up))


# ---------------------------------------------------------------- drawing
def animated(fn):
    """Primitives that move between samples. During a full redraw the call is recorded,
    so in-between frames replay just these instead of re-running the whole layout."""
    def wrapper(self, *a, **k):
        if self.c.mode == "both":
            self.anim_calls.append((fn, a, k))
        return fn(self, *a, **k)
    return wrapper


class Splash:
    """Borderless startup card: logo, name, progress bar and status line.
    Shown while the main window loads invisibly behind it, then crossfaded away."""

    KEY = "#010203"  # colour made transparent, so the card can have rounded corners
    W, H = 460, 330

    def __init__(self, root, cx, cy, scale=1.0):
        self.S = S = scale  # drawn in design units, then scaled to real pixels
        self.top = top = tk.Toplevel(root)
        top.overrideredirect(True)
        top.attributes("-topmost", True)
        try:
            top.attributes("-transparentcolor", self.KEY)
        except tk.TclError:
            pass
        top.configure(bg=self.KEY)
        w, h = int(self.W * S), int(self.H * S)
        top.geometry(f"{w}x{h}+{int(cx - w / 2)}+{int(cy - h / 2)}")
        self.cv = tk.Canvas(top, width=w, height=h, bg=self.KEY, highlightthickness=0)
        self.cv.pack()
        self.progress = self.shown = 0.0
        self.alive = True
        self.logo = None
        self._draw()
        if S != 1:
            self.cv.scale("all", 0, 0, S, S)
        self._tick()

    @staticmethod
    def _rr(x, y, w, h, r):
        return [x + r, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + h - r, x + w, y + h,
                x + w - r, y + h, x + r, y + h, x, y + h, x, y + h - r, x, y + r, x, y]

    def _draw(self):
        cv, W = self.cv, self.W
        cv.create_polygon(self._rr(0, 0, W, self.H, 26), smooth=True, fill=BG, outline=CARD_EDGE)
        lx, ly = W / 2, 116
        for i in range(10):  # soft violet glow behind the logo
            r = 104 - i * 5
            cv.create_oval(lx - r, ly - r, lx + r, ly + r, outline="", fill=blend(VIOLET, BG, 0.015 + i * 0.011))
        try:
            self.logo = tk.PhotoImage(file=LOGO_PATH)
            if self.S >= 1.2:  # enlarge the 128 px logo by the nearest simple fraction (e.g. 3/2)
                from fractions import Fraction
                fr = Fraction(self.S).limit_denominator(4)
                self.logo = self.logo.zoom(fr.numerator).subsample(fr.denominator)
            cv.create_image(lx, ly, image=self.logo)
        except tk.TclError:  # logo file missing: draw the crescent with two discs
            cv.create_oval(lx - 46, ly - 46, lx + 46, ly + 46, fill=VIOLET, outline="")
            cv.create_oval(lx - 22, ly - 62, lx + 62, ly + 22, fill=BG, outline="")
        cv.create_text(lx, 214, text="PULSE", fill=TEXT, font=(NUM, 26, "bold"))
        cv.create_text(lx, 243, text="HARDWARE MONITOR", fill=MUTED, font=(UI, 8, "bold"))
        self.bx, self.by, self.bw = (W - 260) / 2, 272, 260
        cv.create_rectangle(self.bx, self.by, self.bx + self.bw, self.by + 4, fill=TRACK, outline="")
        self.status = cv.create_text(lx, 296, text="Starting…", fill=MUTED, font=(UI, 9))

    def _tick(self):
        if not self.alive:
            return
        self.shown += (self.progress - self.shown) * 0.2
        cv, n = self.cv, 52
        cv.delete("bar")
        fw = self.bw * self.shown
        seg = self.bw / n
        for i in range(n):  # gradient fill: cyan -> violet -> magenta
            x0 = self.bx + i * seg
            if x0 >= self.bx + fw:
                break
            cv.create_rectangle(x0, self.by, min(x0 + seg + 0.5, self.bx + fw), self.by + 4,
                                fill=ramp([CYAN, VIOLET, MAGENTA], i / (n - 1)), outline="", tags="bar")
        if fw > 2:
            hx = self.bx + fw
            cv.create_oval(hx - 3, self.by - 1, hx + 3, self.by + 5, fill=TEXT, outline="", tags="bar")
        if self.S != 1:
            cv.scale("bar", 0, 0, self.S, self.S)
        self.top.after(16, self._tick)

    def set(self, status, progress):
        self.cv.itemconfigure(self.status, text=status)
        self.progress = max(self.progress, progress)

    def error(self, msg, on_click):
        self.cv.itemconfigure(self.status, text=msg + "   ·   click to close", fill=HOT)
        self.cv.bind("<Button-1>", lambda e: on_click())

    def set_alpha(self, a):
        self.top.attributes("-alpha", a)

    def destroy(self):
        self.alive = False
        self.top.destroy()


class App:
    MIN_FULL = (1140, 720)
    # accent is the palette name, looked up at draw time so it follows the theme
    TABS = (("overview", "Overview", "CYAN"), ("network", "Network", "AMBER"), ("processes", "Processes", "VIOLET"),
            ("history", "History", "LIME"), ("sensors", "Sensors", "MAGENTA"))

    def __init__(self):
        global TEMP_F
        self.cfg = load_settings()
        self.cfg["theme"] = apply_theme(self.cfg["theme"])  # before anything is drawn (incl. the splash)
        TEMP_F = self.cfg["temp_unit"] == "F"
        self.frame_ms = 1000 // (15 if self.cfg["fps"] == 15 else 30)
        self.hidden_start = "--tray" in sys.argv and self.cfg["tray"]  # Start with Windows: wait in the tray
        try:  # own taskbar identity, so Windows shows PULSE's icon instead of grouping it under Python
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("PULSE.HardwareMonitor")
        except Exception:
            pass
        try:  # sharp on high-DPI screens: draw at the real resolution instead of being stretched by Windows
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        self.root = tk.Tk()
        self.root.withdraw()  # stays hidden until loaded; the startup screen shows meanwhile
        self.root.title("PULSE  -  Hardware Monitor")
        if os.path.exists(ICON_PATH):
            try:
                self.root.iconbitmap(default=ICON_PATH)  # window corner, taskbar and Alt+Tab
            except tk.TclError:
                pass
        self.dpi = self.root.winfo_fpixels("1i") / 96  # Windows display scaling (1.0 = 100 %)
        self.tk_scaling = float(self.root.tk.call("tk", "scaling"))
        self._fonts = {}
        self._moons = {}
        self.S = 1.0
        self.apply_scale()
        geom = safe_geometry(self.cfg["geometry"], f"{int(1240 * self.S)}x{int(800 * self.S)}")
        self.root.geometry(geom)
        self.root.configure(bg=BG)
        self.hwnd = None
        self.cv = tk.Canvas(self.root, bg=BG, highlightthickness=0)
        self.cv.pack(fill="both", expand=True)
        self.c = Layered(self.cv)
        self.dot_cv = tk.Canvas(self.root, width=28, height=28, bg=CARD, highlightthickness=0, bd=0)
        self._dot_on = False
        self.s = None  # created by the loader
        self.boot = time.time() - DEMO_UPTIME if DEMO else psutil.boot_time()
        self.host = DEMO_HOST if DEMO else f"{platform.node()}  ·  {platform.system()} {platform.release()}"
        self.eased = {}
        self._slider_static = False
        self.imgs = []
        self.anim_calls = []
        self.dt = 0.033
        self.frac = 0.0
        self._size = None
        self._last_frame = time.monotonic()
        # tabs (launch with --network / --processes to open on that tab)
        names = [t[0] for t in self.TABS]
        self.tab = self.cfg["tab"] if self.cfg["tab"] in names else "overview"
        for n in names:
            if f"--{n}" in sys.argv:
                self.tab = n
        self.hits = []  # clickable regions: (x0, y0, x1, y1, action)
        self.cv.bind("<Button-1>", self.on_click)
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<Leave>", self.on_leave)
        for i, n in enumerate(names):
            self.root.bind(str(i + 1), lambda e, n=n: self.set_tab(n))
        self.root.bind("<Control-Tab>", lambda e: self.cycle_tab())
        for key, fn in (("t", self.toggle_pin), ("m", self.toggle_mini), ("l", self.toggle_rec),
                        ("p", self.toggle_picker), ("s", self.toggle_settings)):
            self.root.bind(key, lambda e, fn=fn: fn())
            self.root.bind(key.upper(), lambda e, fn=fn: fn())
        self.root.bind("<Escape>", lambda e: self.close_overlays())
        self.picker_open = False
        self.settings_open = False
        self.summary = None  # session summary card after a recording stops
        self.hover_x = None  # mouse position over the History charts
        self.hist_charts = []
        self.tray = None
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        # modes
        self.pinned = False
        self.mini = False
        self.full_geom = None
        self.recorder = Recorder()
        self.rec_error = ""
        self.procs_sort = self.cfg["proc_sort"] if self.cfg["proc_sort"] in ("cpu", "mem") else "cpu"
        # alerts
        self.alerts = []
        self._alert_count = {}
        self._alerted = set()
        # waveform
        self.wave_geom = None
        self.wave_imgs = ()
        self._wave_seq = -1
        self._wave_pal = {}
        self._dismissed = set()
        # startup: splash screen + step-by-step loader (keeps the splash animating)
        self.splash = None
        if self.cfg["splash"] and "--no-splash" not in sys.argv and not self.hidden_start:
            try:
                self.splash = Splash(self.root, *self._splash_center(geom), self.S)
            except tk.TclError:
                self.splash = None
        self._t_start = time.monotonic()
        self._loader = self._load_steps()
        self._run_loader()

    # ---- startup
    def _splash_center(self, geom):
        """Centre the startup screen where the main window will appear."""
        if self.cfg["mini"] or "--mini" in sys.argv:
            geom = safe_geometry(self.cfg["mini_geometry"], "")
        m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", geom or "")
        if m and not self.cfg["maximized"]:
            w, h, x, y = map(int, m.groups())
            return x + w / 2, y + h / 2
        return self.root.winfo_screenwidth() / 2, self.root.winfo_screenheight() / 2

    def _run_loader(self):
        try:
            step = next(self._loader)
        except StopIteration:
            return
        except Exception as e:  # don't leave a frozen splash behind
            import traceback
            traceback.print_exc()
            if self.splash:
                self.splash.error(f"Couldn't start: {e}", self.root.destroy)
                return
            raise
        if step and self.splash:
            self.splash.set(*step)
        self.root.after(15, self._run_loader)

    def _show_main(self, alpha):
        if self.cfg["tray"]:
            self.set_tray(True)
        if self.hidden_start and self.tray:  # started with Windows: keep sampling, stay in the tray
            self.root.attributes("-alpha", 1.0)
            self.set_pin(self.cfg["pinned"])
            self.frame()
            return
        self.root.attributes("-alpha", alpha)
        self.root.deiconify()
        if self.cfg["maximized"]:
            self.root.state("zoomed")
        self._dark_titlebar()
        self.set_pin(self.cfg["pinned"])
        if self.cfg["mini"] or "--mini" in sys.argv:
            self.toggle_mini()
        self.frame()

    # ---- scaling (Windows display scaling x the UI size setting)
    def apply_scale(self):
        """Everything is laid out in 'design' units and scaled to real pixels when drawn."""
        u = min(2.0, max(0.8, float(self.cfg["ui_scale"])))
        self.S = self.dpi * u
        self.root.tk.call("tk", "scaling", self.tk_scaling * u)  # fonts follow
        self._fonts = {}
        self.root.minsize(int(self.MIN_FULL[0] * self.S), int(self.MIN_FULL[1] * self.S))

    def px(self, v):
        """A line width in real pixels."""
        return max(1, round(v * self.S))

    # ---- tray
    def set_tray(self, on):
        self.cfg["tray"] = on
        if on and not self.tray:
            try:
                self.tray = Tray(ICON_PATH, lambda ev: self.root.after(0, self.on_tray, ev))
            except Exception:
                self.tray = None
        elif not on and self.tray:
            self.tray.remove()
            self.tray = None
            if self.root.state() == "withdrawn":
                self.show_window()

    def window_hidden(self):
        return self.root.state() in ("withdrawn", "iconic")

    def show_window(self):
        self.root.deiconify()
        if self.root.state() == "iconic":
            self.root.state("normal")
        self.root.lift()
        try:
            self.root.focus_force()
        except tk.TclError:
            pass
        self._size = None
        self.root.after(60, self._refresh_frame)

    def hide_to_tray(self):
        if self.tray:
            self.root.withdraw()

    def on_tray(self, ev):
        if ev == "left":
            self.show_window()
            return
        hidden = self.window_hidden()
        auto = get_autostart()
        items = [(1, "Show PULSE" if hidden else "Hide to tray", False),
                 (2, "Mini overlay", self.mini), None,
                 (3, "Start with Windows", auto),
                 (4, "Minimise to tray", self.cfg["minimize_to_tray"]),
                 (5, "Alert notifications", self.cfg["notifications"]), None,
                 (6, "Settings…", False), (9, "Exit PULSE", False)]
        cmd = self.tray.menu(items) if self.tray else 0
        if cmd == 1:
            self.show_window() if hidden else self.hide_to_tray()
        elif cmd == 2:
            if hidden:
                self.show_window()
            self.toggle_mini()
        elif cmd == 3:
            self.set_autostart(not auto)
        elif cmd == 4:
            self.set_cfg("minimize_to_tray", not self.cfg["minimize_to_tray"])
        elif cmd == 5:
            self.set_cfg("notifications", not self.cfg["notifications"])
        elif cmd == 6:
            self.show_window()
            if self.mini:
                self.toggle_mini()
            self.settings_open = True
        elif cmd == 9:
            self.on_close()

    def set_autostart(self, on):
        try:
            set_autostart(on)
        except OSError as e:
            self.rec_error = f"Couldn't change Start with Windows: {e.strerror or e}"
        self._size = None

    def set_cfg(self, key, value):
        self.cfg[key] = value
        save_settings(self.cfg)
        self._size = None

    def tray_tip(self):
        s, g = self.s, self.s.gpu or {}
        parts = [f"CPU {s.cpu:.0f}%" + (f" {fmt_temp(s.cpu_temp)}" if s.cpu_temp is not None else "")]
        if g:
            parts.append(f"GPU {g.get('util') or 0:.0f}%" + (f" {fmt_temp(g['temp'])}" if g.get("temp") is not None else ""))
        parts.append(f"RAM {s.vm.percent:.0f}%")
        return "PULSE\n" + "  ·  ".join(parts) + (f"\n⚠ {len(self.alerts)} alert(s)" if self.alerts else "")

    def _load_steps(self):
        """Generator: each yield hands control back to Tk (status, progress) so the splash keeps moving."""
        if not self.splash:  # no startup screen: open straight away
            self.s = DemoStats() if DEMO else Stats(self.cfg["lhm_url"])
            self._show_main(0.0)
            if self.hidden_start and self.tray:
                return
            yield None
            self._refresh_frame()  # appear one frame later, with the title bar styled
            return
        yield "Connecting to sensors", 0.12
        self.s = DemoStats() if DEMO else Stats(self.cfg["lhm_url"])
        # CPU % is measured over an interval: wait ~1 s so the dashboard opens with real numbers
        ready = time.monotonic() + 1.0
        while time.monotonic() < ready:
            yield "Taking first readings", 0.3 + 0.45 * (1 - (ready - time.monotonic()))
        self.s.update()
        self.after_sample()
        yield "Preparing dashboard", 0.85
        self._show_main(0.0)  # built and drawn, but invisible until the fade
        yield "Ready", 1.0
        end = max(time.monotonic() + 0.3, self._t_start + 1.6)  # let the bar finish
        while time.monotonic() < end:
            yield None
        t0 = time.monotonic()
        while True:  # crossfade: dashboard in, startup screen out
            k = min(1.0, (time.monotonic() - t0) / 0.45)
            e = k * k * (3 - 2 * k)
            self.root.attributes("-alpha", e)
            self.splash.set_alpha(1 - e)
            if k >= 1:
                break
            yield None
        self.splash.destroy()
        self.splash = None
        self.root.attributes("-alpha", 1.0)
        try:
            self.root.focus_force()
        except tk.TclError:
            pass

    # ---- interaction
    def add_hit(self, x0, y0, x1, y1, action):
        self.hits.append((x0, y0, x1, y1, action))

    def _hit_at(self, x, y):
        for x0, y0, x1, y1, action in reversed(self.hits):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return action
        return None

    def on_click(self, e):
        action = self._hit_at(e.x / self.S, e.y / self.S)  # hit regions are in unscaled layout units
        if action:
            action()

    def on_motion(self, e):
        x, y = e.x / self.S, e.y / self.S
        want = "hand2" if self._hit_at(x, y) else ""
        if self.cv.cget("cursor") != want:
            self.cv.configure(cursor=want)
        if self.tab == "history":
            self.hover_x = (x, y)
            self.draw_hover()

    def close_overlays(self):
        if self.picker_open or self.settings_open or self.summary:
            self.picker_open = self.settings_open = False
            self.summary = None
            self._size = None

    def set_tab(self, name):
        if name != self.tab:
            self.tab = name
            self._size = None  # forces a full redraw next frame

    def cycle_tab(self):
        names = [t[0] for t in self.TABS]
        self.set_tab(names[(names.index(self.tab) + 1) % len(names)])

    def set_sort(self, key):
        self.procs_sort = key
        self._size = None

    def set_pin(self, on):
        self.pinned = on
        self.root.attributes("-topmost", self.pinned or self.mini)
        self.root.after_idle(self._dark_titlebar)  # after Tk applies pending geometry
        self._size = None

    def toggle_pin(self):
        self.set_pin(not self.pinned)

    def _refresh_frame(self):
        """Re-style the title bar and make Windows actually repaint it. Windows 10 only redraws a
        dark/light title bar change reliably when the window's opacity changes, so nudge it."""
        self._dark_titlebar()
        self.root.attributes("-alpha", 0.99)
        self.root.after(30, lambda: self.root.attributes("-alpha", 1.0))

    # ---- themes
    def set_theme(self, key):
        light_dark_changed = THEMES[THEME]["dark"] != THEMES.get(key, THEMES["pulse"])["dark"]
        self.cfg["theme"] = apply_theme(key)
        self.root.configure(bg=BG)
        self.cv.configure(bg=BG)
        self._wave_pal = {}  # cached waveform colours belong to the old theme
        if light_dark_changed:
            self.root.after_idle(self._refresh_frame)  # title bar switches between light and dark
        else:
            self.root.after_idle(self._dark_titlebar)  # caption colour (Windows 11)
        self._size = None

    def toggle_picker(self):
        if self.mini:  # no room for the picker: cycle to the next theme instead
            i = THEME_ORDER.index(THEME)
            self.set_theme(THEME_ORDER[(i + 1) % len(THEME_ORDER)])
            return
        self.picker_open = not self.picker_open
        self._size = None

    def close_picker(self):
        if self.picker_open:
            self.picker_open = False
            self._size = None

    def draw_picker(self, W, H):
        self.c.extra = ("overlay",)  # stays above the animated layer
        self.c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50", outline="")  # dim the dashboard
        self.add_hit(0, 0, W, H, self.close_picker)  # click outside the panel closes it
        cols, pad, gap, ch = 4, 24, 14, 104
        rows = (len(THEME_ORDER) + cols - 1) // cols
        pw = min(W - 100, 860)
        cw = (pw - 2 * pad - (cols - 1) * gap) / cols
        ph = 64 + rows * ch + (rows - 1) * gap + 24
        px, py = (W - pw) / 2, (H - ph) / 2
        self.rrect(px, py, pw, ph, 18, CARD, CARD_EDGE)
        self.add_hit(px, py, px + pw, py + ph, lambda: None)  # clicks on the panel itself don't close it
        self.text(px + pad, py + 31, "COLOUR THEME", 10, TEXT, True)
        self.text(px + pad + 124, py + 31, "click a theme to apply  ·  P or Esc to close", 8, MUTED)
        self.pill(px + pw - pad - 64, py + 18, 64, 26, "DONE", True, TEXT, self.close_picker)
        for i, key in enumerate(THEME_ORDER):
            t = THEMES[key]
            r, c = divmod(i, cols)
            cx, cy = px + pad + c * (cw + gap), py + 60 + r * (ch + gap)
            sel = key == THEME
            if sel:  # selection ring
                self.rrect(cx - 4, cy - 4, cw + 8, ch + 8, 15, "", CYAN)
                self.rrect(cx - 3, cy - 3, cw + 6, ch + 6, 14, "", CYAN)
            self.rrect(cx, cy, cw, ch, 12, t["BG"], t["CARD_EDGE"])
            self.rrect(cx + 8, cy + 8, cw - 16, ch - 16, 9, t["CARD"], t["CARD_EDGE"])
            self.c.create_text(cx + 20, cy + 27, text=t["name"], anchor="w", fill=t["TEXT"], font=(UI, 10, "bold"))
            if sel:
                self.c.create_text(cx + cw - 20, cy + 27, text="✓", anchor="e", fill=t["CYAN"], font=(UI, 11, "bold"))
            for j, col in enumerate((t["CYAN"], t["MAGENTA"], t["VIOLET"], t["LIME"], t["AMBER"])):
                dx = cx + 25 + j * 18
                self.c.create_oval(dx - 5, cy + 47, dx + 5, cy + 57, fill=col, outline="")
            n, x0, x1 = 24, cx + 20, cx + cw - 20
            for j in range(n):  # the theme's heat-map gradient
                self.c.create_rectangle(x0 + (x1 - x0) * j / n, cy + 68, x0 + (x1 - x0) * (j + 1) / n + 0.5, cy + 80,
                                        fill=ramp(t["HEAT"], j / (n - 1)), outline="")
            self.add_hit(cx, cy, cx + cw, cy + ch, lambda k=key: self.set_theme(k))
        self.c.extra = ()

    def toggle_mini(self):
        if not self.mini:
            if self.root.state() == "zoomed":
                self.root.state("normal")
            self.full_geom = self.root.geometry()
            self.mini = True
            self.root.minsize(int(300 * self.S), int(190 * self.S))
            self.root.geometry(safe_geometry(self.cfg["mini_geometry"], f"{int(380 * self.S)}x{int(236 * self.S)}"))
        else:
            self.cfg["mini_geometry"] = self.root.geometry()
            self.mini = False
            self.root.minsize(int(self.MIN_FULL[0] * self.S), int(self.MIN_FULL[1] * self.S))
            self.root.geometry(self.full_geom or "1100x760")
        self.root.attributes("-topmost", self.pinned or self.mini)  # mini floats on top
        self.root.after_idle(self._dark_titlebar)  # after Tk applies the new geometry
        self._size = None

    def toggle_rec(self):
        if self.recorder.active:
            summary = self.recorder.stop()
            if summary and summary["rows"]:
                self.summary = summary  # session summary card
        else:
            try:
                self.recorder.start()
                self.rec_error = ""
            except OSError as e:
                self.rec_error = f"Can't start log: {e.strerror or e}"
        self._size = None

    def on_close(self):
        cfg = self.cfg
        zoomed = self.root.state() == "zoomed"
        cfg.update(tab=self.tab, pinned=self.pinned, mini=self.mini, proc_sort=self.procs_sort, theme=THEME,
                   maximized=zoomed and not self.mini)
        if self.mini:
            cfg["mini_geometry"] = self.root.geometry()
            if self.full_geom:
                cfg["geometry"] = self.full_geom
        elif not zoomed:
            cfg["geometry"] = self.root.geometry()
        save_settings(cfg)
        self.recorder.stop()
        if self.tray:
            self.tray.remove()
            self.tray = None
        self.root.destroy()

    def flash_taskbar(self):
        """Blink the taskbar button until the window is brought forward."""
        class FLASHWINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("hwnd", ctypes.c_void_p), ("dwFlags", ctypes.c_uint),
                        ("uCount", ctypes.c_uint), ("dwTimeout", ctypes.c_uint)]
        try:
            fi = FLASHWINFO(ctypes.sizeof(FLASHWINFO), self.hwnd, 0x2 | 0xC, 0, 0)  # TRAY | TIMERNOFG
            ctypes.windll.user32.FlashWindowEx(ctypes.byref(fi))
        except Exception:
            pass

    # ---- per-sample work (alerts, logging)
    def after_sample(self):
        s, lim = self.s, self.cfg["alerts"]
        checks = [("cpu_load", "cpu_load", f"CPU load {s.cpu:.0f}%", s.cpu),
                  ("ram", "ram", f"RAM {s.vm.percent:.0f}% used", s.vm.percent)]
        if s.cpu_temp is not None:
            checks.append(("cpu_temp", "cpu_temp", f"CPU temp {fmt_temp(s.cpu_temp)}", s.cpu_temp))
        g = s.gpu
        if g:
            if g.get("temp") is not None:
                checks.append(("gpu_temp", "gpu_temp", f"GPU temp {fmt_temp(g['temp'])}", g["temp"]))
            if g.get("mem_used") is not None and g.get("mem_total"):
                v = g["mem_used"] / g["mem_total"] * 100
                checks.append(("vram", "vram", f"VRAM {v:.0f}% used", v))
        for name, u in s.disks:
            checks.append((f"disk {name}", "disk", f"Drive {name} {u.percent:.0f}% full", u.percent))
        active, keys = [], set()
        for key, kind, text, val in checks:
            limit = lim.get(kind)
            if limit is None or val < limit:
                self._alert_count.pop(key, None)
                continue
            n = self._alert_count[key] = self._alert_count.get(key, 0) + 1
            if n >= 3:  # sustained, not a one-second spike
                active.append(f"{text}   ·   limit {limit:g}")
                keys.add(key)
        new = keys - self._alerted
        unseen = self.window_hidden() or self.root.focus_displayof() is None
        if new and unseen:
            self.flash_taskbar()
            if self.tray and self.cfg["notifications"]:  # Windows notification
                self.tray.notify(f"PULSE  ·  {len(new)} new alert{'s' if len(new) != 1 else ''}",
                                 "\n".join(t.replace("   ·   ", " · ") for t in active[:3]))
        if self.tray:
            self.tray.tip(self.tray_tip())
        self._alerted = keys
        self._dismissed &= keys  # a cleared alert can pop up again next time
        self.alerts = active
        if self.recorder.active:
            try:
                self.recorder.write(s)
            except (OSError, ValueError):
                self.recorder.stop()
                self.rec_error = "Logging stopped: couldn't write the file"

    # ---- header
    def measure(self, s, size, bold=False, family=UI):
        """Pixel width of text, so the header can be laid out without anything overlapping."""
        key = (family, size, bold)
        f = self._fonts.get(key)
        if f is None:
            f = self._fonts[key] = tkfont.Font(root=self.root, family=family, size=size,
                                               weight="bold" if bold else "normal")
        return f.measure(s) / self.S  # in design units, like the rest of the layout

    def moon_image(self, size):
        """The crescent logo in the current theme's colours, on the header's card colour."""
        size = max(8, round(size * self.S))  # rendered at real pixel size
        key = (size, THEME)
        img = self._moons.get(key)
        if img is None:
            rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))  # noqa: E731
            bg, ss, rows = rgb(CARD), 4, []
            for y in range(size):
                row = []
                for x in range(size):
                    r = g = b = n = 0
                    for sy in range(ss):
                        for sx in range(ss):
                            u, v = (x + (sx + .5) / ss) / size, (y + (sy + .5) / ss) / size
                            if (u - .46) ** 2 + (v - .54) ** 2 <= .44 ** 2 and (u - .64) ** 2 + (v - .37) ** 2 > .37 ** 2:
                                c = rgb(ramp([CYAN, VIOLET, MAGENTA], min(1, max(0, (u * .45 + v * .55 - .2) / .65))))
                                r += c[0]; g += c[1]; b += c[2]; n += 1
                    k = n / (ss * ss)
                    px = [round((r / n if n else 0) * k + bg[0] * (1 - k)), round((g / n if n else 0) * k + bg[1] * (1 - k)),
                          round((b / n if n else 0) * k + bg[2] * (1 - k))]
                    row.append("#%02x%02x%02x" % tuple(px))
                rows.append("{" + " ".join(row) + "}")
            img = self._moons[key] = tk.PhotoImage(width=size, height=size)
            img.put(" ".join(rows))
        return img

    def place_dot(self, x, y):
        """The heartbeat dot lives on its own tiny canvas: Tk repaints one rectangle covering
        everything that changed, so animating it on the main canvas would stretch that
        rectangle over the whole window every frame."""
        self.dot_cv.configure(bg=CARD)
        d = round(28 * self.S)
        self.dot_cv.configure(width=d, height=d)
        self.dot_cv.place(x=(x - 14) * self.S, y=(y - 14) * self.S)
        self._dot_on = True

    def tick_dot(self):
        """Heartbeat: a ring that expands and fades every 1.4 s."""
        ph = (time.monotonic() % 1.4) / 1.4
        r = 3.5 + 7 * ph
        d = self.dot_cv
        d.delete("all")
        S = self.S
        d.create_oval((14 - r) * S, (14 - r) * S, (14 + r) * S, (14 + r) * S, outline=blend(CYAN, CARD, 1 - ph),
                      width=self.px(2))
        d.create_oval(10.5 * S, 10.5 * S, 17.5 * S, 17.5 * S, fill=CYAN, outline="")

    @animated
    def tab_slider(self, x, y, w, h, color):
        """Active-tab highlight that glides to the selected tab. It is only animated while
        moving; once settled it becomes a static item, so it costs nothing per frame."""
        ex, ew = self.ease("tab_x", x), self.ease("tab_w", w)
        moving = abs(ex - x) > 0.4 or abs(ew - w) > 0.4
        if not moving:
            ex, ew = self.eased["tab_x"], self.eased["tab_w"] = x, w
        if self.c.mode == "both":  # full redraw
            self._slider_static = not moving
            layer = "s" if not moving else "a"
        else:  # in-between frame
            if self._slider_static:
                return
            layer = "a"
            if not moving:
                self._size = None  # just settled: next frame redraws it as a static item
        self.c.cur, self.c.extra = layer, ("slider",)
        self.rrect(ex, y, ew, h, h / 2, TRACK, blend(color, TRACK, 0.55))
        self.c.create_rectangle(ex + ew / 2 - 11, y + h - 3, ex + ew / 2 + 11, y + h - 1, fill=color, outline="")
        self.c.cur, self.c.extra = "s", ()

    def draw_header(self, W):
        pad, y0, hh = 22, 8, 48
        cy = y0 + hh / 2
        self.rrect(pad, y0, W - 2 * pad, hh, 16, CARD, CARD_EDGE)
        n, x0, x1 = 90, pad + 18, W - pad - 18
        for i in range(n):  # accent line glowing along the bottom edge, fading out at both ends
            t = i / (n - 1)
            col = blend(ramp([CYAN, VIOLET, MAGENTA], t), CARD, min(1.0, min(t, 1 - t) * 5))
            self.c.create_rectangle(x0 + (x1 - x0) * i / n, y0 + hh - 2, x0 + (x1 - x0) * (i + 1) / n + 0.5,
                                    y0 + hh, fill=col, outline="")
        # brand
        self.c.create_image(pad + 15, cy, image=self.moon_image(26), anchor="w")
        self.c.create_text(pad + 49, cy, text="PULSE", anchor="w", fill=TEXT, font=(NUM, 17, "bold"))
        left_end = pad + 49 + self.measure("PULSE", 17, True, NUM)
        # right: clock with a live heartbeat dot
        up = int(time.time() - self.boot)
        d, rem = divmod(up, 86400)
        hrs, rem = divmod(rem, 3600)
        tstr, ustr = time.strftime("%H:%M:%S"), f"UP {d}d {hrs:02d}h {rem // 60:02d}m"
        clock_r = W - pad - 16
        clock_w = max(self.measure(tstr, 11, False, NUM), self.measure(ustr, 7, True))
        self.text(clock_r, cy - 7, tstr, 11, TEXT, False, "e", NUM)
        self.text(clock_r, cy + 10, ustr, 7, MUTED, True, "e")
        dot_x = clock_r - clock_w - 14
        self.place_dot(dot_x, cy)
        # toolbar: one segmented group
        rec = self.recorder.active
        el = int(time.monotonic() - self.recorder.t0) if rec else 0
        segs = [("◐  THEME", self.picker_open, VIOLET, self.toggle_picker),
                (f"●  {el // 60}:{el % 60:02d}" if rec else "●  REC", rec, HOT, self.toggle_rec),
                ("PIN", self.pinned, CYAN, self.toggle_pin),
                ("MINI", False, TEXT, self.toggle_mini),
                ("⚙", self.settings_open, TEXT, self.toggle_settings)]
        widths = [self.measure(s[0], 8, True) + 26 for s in segs]
        bh = 30
        tb_w = sum(widths) + 4
        tb_x = dot_x - 18 - tb_w
        self.rrect(tb_x, cy - bh / 2 - 2, tb_w, bh + 4, (bh + 4) / 2, BG, CARD_EDGE)
        x = tb_x + 2
        for i, ((label, active, color, action), w) in enumerate(zip(segs, widths)):
            if active:
                self.rrect(x + 1, cy - bh / 2 + 1, w - 2, bh - 2, (bh - 2) / 2, TRACK, blend(color, TRACK, 0.5))
            self.text(x + w / 2, cy, label, 8, color if active else MUTED, True, "center")
            self.add_hit(x, cy - bh / 2, x + w, cy + bh / 2, action)
            if i < len(segs) - 1 and not active and not segs[i + 1][1]:
                self.c.create_line(x + w, cy - 7, x + w, cy + 7, fill=CARD_EDGE)
            x += w
        # tabs: segmented control placed in the free space between brand and toolbar
        tabs = [(name, title.upper(), globals()[acc], self.measure(title.upper(), 9, True) + 44)
                for name, title, acc in self.TABS]
        total = sum(t[3] for t in tabs) + 4
        host_x = left_end + 16
        lo, hi = host_x + self.measure(self.host, 9) + 20, tb_x - 20
        show_host = hi - lo >= total
        if not show_host:  # not enough room: drop the PC name rather than overlap
            lo = left_end + 20
        else:
            self.text(host_x, cy, self.host, 9, MUTED)
        tx = max(lo, min((W - total) / 2, hi - total))  # centred when possible
        th = 38
        self.rrect(tx, cy - th / 2, total, th, th / 2, BG, CARD_EDGE)
        x = tx + 2
        spots = []
        for i, (name, title, acc, w) in enumerate(tabs):
            spots.append((x, name, title, acc, w, i))
            x += w
        for x, name, title, acc, w, i in spots:
            if name == self.tab:
                self.tab_slider(x + 1, cy - th / 2 + 3, w - 2, th - 6, acc)
        self.c.extra = ("tabtext",)  # the sliding highlight is kept just beneath these
        for x, name, title, acc, w, i in spots:
            active = name == self.tab
            self.c.create_oval(x + 11, cy - 3, x + 17, cy + 3, fill=acc if active else MUTED, outline="")
            self.text(x + 23, cy, title, 9, TEXT if active else MUTED, True)
            self.text(x + w - 10, cy, str(i + 1), 7, MUTED, False, "e")
            self.add_hit(x, cy - th / 2, x + w, cy + th / 2, lambda n=name: self.set_tab(n))
        self.c.extra = ()

    def pill(self, x, y, w, h, label, active, color, action, outline=None):
        self.rrect(x, y, w, h, h / 2, TRACK if active else CARD, outline or CARD_EDGE)
        self.text(x + w / 2, y + h / 2, label, 8, color if active else MUTED, True, "center")
        self.add_hit(x, y, x + w, y + h, action)

    def ease(self, key, target):
        cur = self.eased.get(key, target)
        cur += (target - cur) * (1 - math.exp(-self.dt * 10))
        self.eased[key] = cur
        return cur

    def _dark_titlebar(self):
        try:
            if not self.hwnd:
                self.root.update()  # window must exist before its handle can be read
                self.hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id()) or None
                if not self.hwnd:  # not shown yet (e.g. started in the tray): style it later
                    return
            hwnd = self.hwnd
            dwm = ctypes.windll.dwmapi.DwmSetWindowAttribute
            dark = ctypes.byref(ctypes.c_int(1 if THEMES[THEME]["dark"] else 0))  # light theme -> light title bar
            if dwm(hwnd, 20, dark, 4) != 0:                            # dark mode
                dwm(hwnd, 19, dark, 4)                                 # pre-20H1 builds
            r, g, b = (int(BG[i:i + 2], 16) for i in (1, 3, 5))
            dwm(hwnd, 35, ctypes.byref(ctypes.c_int(r | g << 8 | b << 16)), 4)  # caption colour = theme (Win11)
            # make Windows repaint the title bar now, not on the next activation
            # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
            ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)
            # RDW_INVALIDATE | RDW_UPDATENOW | RDW_FRAME
            ctypes.windll.user32.RedrawWindow(hwnd, None, None, 0x0001 | 0x0100 | 0x0400)
        except Exception:
            pass

    # ---- primitives
    # colour defaults are None (resolved at draw time) so they follow the active theme
    def text(self, x, y, s, size=10, color=None, bold=False, anchor="w", font=UI):
        self.c.create_text(x, y, text=s, fill=color or TEXT, anchor=anchor,
                           font=(font, size, "bold" if bold else "normal"))

    def label(self, x, y, s, color=None, anchor="w"):
        self.text(x, y, s.upper(), 8, color or MUTED, True, anchor)

    def card(self, x, y, w, h, accent, title, sub=""):
        self.rrect(x, y, w, h, 16, CARD, CARD_EDGE)
        self.c.create_oval(x + 22, y + 24, x + 30, y + 32, fill=accent, outline="")
        self.text(x + 40, y + 28, title.upper(), 10, TEXT, True)
        if sub:
            self.text(x + w - 22, y + 28, sub, 9, MUTED, anchor="e")

    def rrect(self, x, y, w, h, r, fill, outline=""):
        pts = [x + r, y, x + w - r, y, x + w, y, x + w, y + r, x + w, y + h - r, x + w, y + h,
               x + w - r, y + h, x + r, y + h, x, y + h, x, y + h - r, x, y + r, x, y]
        self.c.create_polygon(pts, smooth=True, fill=fill, outline=outline)

    @animated
    def ring(self, key, cx, cy, r, val, color, big, small=""):
        w = self.px(max(8, r // 6))  # line widths aren't changed by canvas scaling, so scale them here
        self.c.cur = "a"
        val = self.ease(key, val)
        self.c.create_arc(cx - r, cy - r, cx + r, cy + r, start=0, extent=359.9,
                          style="arc", outline=TRACK, width=w)
        if val > 0.3:
            self.c.create_arc(cx - r, cy - r, cx + r, cy + r, start=90, extent=-min(val, 100) * 3.599,
                              style="arc", outline=color, width=w)
        self.c.cur = "s"
        self.text(cx, cy - 4, big, int(r / 2.6), TEXT, False, "center", NUM)
        if small:
            self.text(cx, cy + r * 0.42, small, 9, MUTED, False, "center")

    @animated
    def bar(self, key, x, y, w, h, val, color, bg=None):
        bg = bg or TRACK
        self.c.cur = "a"
        val = self.ease(key, val)
        self.rrect(x, y, w, h, h / 2, bg)
        fw = max(h, w * min(val, 100) / 100)
        if val > 0.3:
            self.rrect(x, y, fw, h, h / 2, color)
        self.c.cur = "s"

    @animated
    def spark(self, x, y, w, h, data, color, maxv=100, bg=None):
        bg = bg or CARD
        for i in range(1, 4):  # faint grid: static layer, never changes between samples
            gy = y + h * i / 4
            self.c.create_line(x, gy, x + w, gy, fill=GRID)
        self.c.cur = "a"
        data = list(data)
        n = len(data)
        step = w / (n - 1)
        # points glide left between samples; the newest one enters at the right edge
        pts = [(x + step * (i + 1 - self.frac), y + h - h * min(v / maxv, 1)) for i, v in enumerate(data)]
        out = []
        for k, (px, py) in enumerate(pts):
            if px > x + w:
                ppx, ppy = pts[k - 1]
                out.append((x + w, ppy + (py - ppy) * (x + w - ppx) / (px - ppx)))
                break
            out.append((px, py))
        if out[0][0] > x or len(out) < 2:
            out.insert(0, (x, out[0][1]))
        flat = [c for p in out for c in p]
        self.c.create_polygon([x, y + h] + flat + [out[-1][0], y + h],
                              fill=blend(color, bg, 0.18), outline="")
        self.c.create_line(flat, fill=color, width=self.px(2), smooth=True, splinesteps=2)
        ex, ey = out[-1]
        self.c.create_oval(ex - 3, ey - 3, ex + 3, ey + 3, fill=color, outline="")
        self.c.cur = "s"

    def heat(self, x, y, w, h, rows, labels=None, gutter=0):
        """Heat map: one row per series, one column per sample (0-100 scale)."""
        nr = len(rows)
        if not nr or self.c.mode == "a":  # static layer: only built when a new sample arrives
            return
        S = self.S  # the image is built at real pixel size; its position is in design units
        gw = max(HIST, int((w - gutter) * S))
        zy = max(1, int(h * S // nr))
        # build the image at its final width (column px -> sample), then stretch rows vertically
        ns = len(rows[0])  # samples per row
        cols = [px * ns // gw for px in range(gw)]
        lut = HEAT_LUT
        img = tk.PhotoImage(width=gw, height=nr)
        rowstr = []
        for data in rows:
            c = [lut[min(100, max(0, int(v)))] for v in data]
            rowstr.append("{" + " ".join([c[i] for i in cols]) + "}")
        img.put(" ".join(rowstr))
        big = img.zoom(1, zy)
        self.imgs += [img, big]  # keep references alive
        self.c.create_image(x + w - gw / S, y, image=big, anchor="nw")
        if labels:
            for r, name in enumerate(labels):
                self.text(x, y + (r * zy + zy / 2) / S, name, 7, MUTED, True)

    def heat_legend(self, right, y):
        n, w = 20, 70
        for i in range(n):
            self.c.create_rectangle(right - w + i * w / n, y - 3, right - w + (i + 1) * w / n, y + 3,
                                    fill=heat_color(i / (n - 1)), outline="")

    def stat(self, x, y, name, value, color=None):
        self.label(x, y, name)
        self.text(x, y + 20, value, 15, color or TEXT, False, "w", NUM)

    # ---- panels
    def draw_cpu(self, x, y, w, h):
        s = self.s
        col = load_color(s.cpu, CYAN)
        self.card(x, y, w, h, CYAN, "CPU", s.cpu_name.replace("Processor", "").replace("  ", " ").strip())
        r = min(66, (h - 100) // 2)
        cx, cy = x + 28 + r, y + 62 + (h - 62) // 2 - 6
        self.ring("cpu", cx, cy, r, s.cpu, col, f"{s.cpu:.0f}%", "TOTAL LOAD")
        rx = cx + r + 34
        rw = x + w - 24 - rx
        self.stat(rx, y + 56, "CLOCK", f"{s.freq / 1000:.2f} GHz")
        t = s.cpu_temp
        if t is None:  # needs LibreHardwareMonitor's web server
            self.stat(rx + rw * 0.36, y + 56, "TEMP", "N/A", MUTED)
        else:
            self.stat(rx + rw * 0.36, y + 56, "TEMP", fmt_temp(t), HOT if t >= 90 else WARN if t >= 80 else TEXT)
        self.stat(rx + rw * 0.68, y + 56, "THREADS", str(len(s.cores)))
        body = h - 108 - 22 - 24
        sh = max(30, int(body * 0.36))
        self.spark(rx, y + 108, rw, sh, s.cpu_hist, col)
        # per-thread heat map (rows = threads, columns = last 60 s)
        by = y + 108 + sh + 22
        bh = y + h - 24 - by
        self.label(rx, by - 10, "PER-THREAD HEAT  ·  60 S")
        self.heat(rx, by, rw, bh, s.core_hist)
        self.heat_legend(rx + rw, by - 10)

    def draw_gpu(self, x, y, w, h):
        g = self.s.gpu
        name = g["name"].replace("NVIDIA ", "") if g else "No GPU detected"
        self.card(x, y, w, h, MAGENTA, "GPU", name)
        if not g:
            self.text(x + w / 2, y + h / 2, "GPU readings unavailable", 11, MUTED, anchor="center")
            return
        util = g["util"] or 0
        col = load_color(util, MAGENTA)
        r = min(66, (h - 100) // 2)
        cx, cy = x + 28 + r, y + 62 + (h - 62) // 2 - 6
        self.ring("gpu", cx, cy, r, util, col, f"{util:.0f}%", "UTILISATION")
        rx = cx + r + 34
        rw = x + w - 24 - rx
        t = g["temp"]  # None on AMD/Intel without LibreHardwareMonitor
        tcol = MUTED if t is None else HOT if t >= 83 else WARN if t >= 75 else TEXT
        self.stat(rx, y + 56, "TEMP", fmt_temp(t), tcol)
        p, clk = g.get("power"), g.get("clock")
        self.stat(rx + rw * 0.36, y + 56, "POWER", "N/A" if p is None else f"{p:.0f} W", MUTED if p is None else TEXT)
        self.stat(rx + rw * 0.68, y + 56, "CLOCK", "N/A" if clk is None else f"{clk:.0f} MHz",
                  MUTED if clk is None else TEXT)
        sh = max(40, h - 108 - 24 - 62 - 24)
        lo, hi = (30, 90) if not TEMP_F else (86, 194)
        self.label(rx, y + 102, f"GPU HEAT  ·  60 S  ·  TEMP {lo}-{hi} °{'F' if TEMP_F else 'C'}")
        self.heat_legend(rx + rw, y + 102)
        avail = {"UTIL": True, "TEMP": t is not None, "POWER": p is not None and bool(g.get("power_limit")),
                 "VRAM": g.get("mem_used") is not None}
        keys = [k for k in self.s.gpu_rows if avail[k]]  # only rows this GPU actually reports
        self.heat(rx, y + 114, rw, sh - 6, [self.s.gpu_rows[k] for k in keys], labels=keys, gutter=44)
        # VRAM
        by = y + 108 + sh + 24
        used, tot = g["mem_used"] or 0, g["mem_total"] or 1
        self.label(rx, by, "VRAM")
        self.text(rx + rw, by, f"{used / 1024:.1f} / {tot / 1024:.1f} GB", 9, MUTED, anchor="e")
        self.bar("vram", rx, by + 14, rw, 10, used / tot * 100, load_color(used / tot * 100, MAGENTA))
        if g["power_limit"]:
            power = g["power"] or 0
            pw = power / g["power_limit"] * 100
            self.label(rx, by + 38, "POWER DRAW")
            self.text(rx + rw, by + 38, f"{power:.0f} / {g['power_limit']:.0f} W", 9, MUTED, anchor="e")
            self.bar("gpu_power", rx, by + 52, rw, 10, pw, load_color(pw, MAGENTA))

    def draw_mem(self, x, y, w, h):
        s = self.s
        vm = s.vm
        col = load_color(vm.percent, VIOLET)
        self.card(x, y, w, h, VIOLET, "Memory", f"{vm.total / 2**30:.0f} GB")
        r = 46
        cx, cy = x + 28 + r, y + 56 + r + 6
        self.ring("mem", cx, cy, r, vm.percent, col, f"{vm.percent:.0f}%")
        tx = cx + r + 26
        self.stat(tx, y + 58, "IN USE", f"{vm.used / 2**30:.1f} GB")
        self.stat(tx, y + 104, "AVAILABLE", f"{vm.available / 2**30:.1f} GB")
        sy = cy + r + 22
        sh = max(30, y + h - 24 - 50 - sy)
        self.spark(x + 24, sy, w - 48, sh, s.ram_hist, col)
        sw = s.swap
        by = y + h - 40
        self.label(x + 24, by, "PAGE FILE")
        self.text(x + w - 24, by, f"{sw.used / 2**30:.1f} / {sw.total / 2**30:.1f} GB", 9, MUTED, anchor="e")
        self.bar("swap", x + 24, by + 14, w - 48, 8, sw.percent, VIOLET)

    def draw_disk(self, x, y, w, h):
        s = self.s
        self.card(x, y, w, h, LIME, "Storage")
        self.label(x + 24, y + 56, "READ")
        self.text(x + 24, y + 74, fmt_bytes(s.dread, True), 13, TEXT, False, "w", NUM)
        self.label(x + w / 2, y + 56, "WRITE")
        self.text(x + w / 2, y + 74, fmt_bytes(s.dwrite, True), 13, TEXT, False, "w", NUM)
        row = y + 112
        avail = y + h - 16 - row
        step = min(52, avail // max(1, min(len(s.disks), 5)))
        for name, u in s.disks[:5]:
            self.text(x + 24, row, name, 11, TEXT, True)
            self.text(x + w - 24, row, f"{fmt_bytes(u.used)} / {fmt_bytes(u.total)}", 9, MUTED, anchor="e")
            self.bar("disk " + name, x + 24, row + 14, w - 48, 8, u.percent, load_color(u.percent, LIME))
            row += step

    def draw_net(self, x, y, w, h):
        s = self.s
        self.card(x, y, w, h, AMBER, "Network")
        peak = max(max(s.down_hist), max(s.up_hist), 256 * 1024)
        half = (h - 56 - 16) / 2
        for i, (name, rate, hist, glyph) in enumerate(
                (("DOWNLOAD", s.down, s.down_hist, "▼"), ("UPLOAD", s.up, s.up_hist, "▲"))):
            top = y + 52 + i * half
            colr = AMBER if i == 0 else CYAN
            self.text(x + 24, top + 8, f"{glyph}  {name}", 8, MUTED, True)
            self.text(x + w - 24, top + 8, fmt_bytes(rate, True), 14, TEXT, False, "e", NUM)
            self.spark(x + 24, top + 26, w - 48, half - 40, hist, colr, peak)

    # ---- network tab
    def tile(self, x, y, w, h, label, value, sub, accent):
        self.rrect(x, y, w, h, 14, CARD, CARD_EDGE)
        self.c.create_oval(x + 18, y + 19, x + 24, y + 25, fill=accent, outline="")
        self.label(x + 32, y + 22, label)
        self.text(x + 18, y + 50, value, 17, TEXT, False, "w", NUM)
        self.text(x + 18, y + 72, sub, 8, MUTED)

    def draw_network(self, W, H):
        n = self.s.net
        pad, gap, top = 22, 16, 64
        th = 88
        tiles = (
            ("Download", fmt_bytes(n.down, True), "current, 1 s average", AMBER),
            ("Upload", fmt_bytes(n.up, True), "current, 1 s average", CYAN),
            ("Session peak", fmt_bytes(n.peak_down, True), f"▲ {fmt_bytes(n.peak_up, True)} up", MAGENTA),
            ("Since boot", fmt_bytes(n.total_recv), f"▲ {fmt_bytes(n.total_sent)} sent", VIOLET),
            ("Connections", str(n.established) if n.conns_ready else "…",
             f"{n.listening} listening  ·  {n.udp} UDP", LIME),
        )
        tw = (W - 2 * pad - 4 * gap) / 5
        for i, (lab, val, sub, col) in enumerate(tiles):
            self.tile(pad + i * (tw + gap), top, tw, th, lab, val, sub, col)
        y = top + th + gap
        avail = H - y - pad
        wh = int((avail - gap) * 0.56)
        self.draw_wave_card(pad, y, W - 2 * pad, wh)
        y2 = y + wh + gap
        h2 = H - pad - y2
        half = (W - 2 * pad - gap) / 2
        self.draw_adapters(pad, y2, half, h2)
        self.draw_conns(pad + half + gap, y2, half, h2)

    def draw_wave_card(self, x, y, w, h):
        self.card(x, y, w, h, AMBER, "Traffic waveform")
        zp = max(4, round(8 * self.S))           # one "pixel" = 8x8 screen px at 100 % (6 lit + 2 gap)
        z = zp / self.S                          # the same cell in design units
        ix, iw = x + 24, w - 48
        iy, ih = y + 52, h - 52 - 34
        cols = min(int(iw // z), WAVE_N)
        R = max(2, (int(ih // z) - 1) // 2)      # cells per half; +1 row for the centre axis
        gw, gh = cols * z, (2 * R + 1) * z
        ox, oy = round(ix + (iw - gw) / 2), round(iy + (ih - gh) / 2)
        self.wave_geom = (ox, oy, cols, R, zp, x + w - 24, y + 28)
        self.draw_wave()
        # grid gaps drawn over the image give the LED-matrix look (static, above the image)
        lw = self.px(2)
        for c in range(1, cols):
            gx = ox + c * z
            self.c.create_line(gx, oy, gx, oy + gh, fill=CARD, width=lw, tags="wgrid")
        for r in range(1, 2 * R + 1):
            gy = oy + r * z
            self.c.create_line(ox, gy, ox + gw, gy, fill=CARD, width=lw, tags="wgrid")
        ly = oy + gh + 18
        self.text(ox, ly, f"−{cols / 10:.0f} S", 8, MUTED, True)
        self.text(ox + gw, ly, "NOW", 8, MUTED, True, "e")
        self.text(ox + gw / 2 - 12, ly, "▲ DOWNLOAD", 8, AMBER, True, "e")
        self.text(ox + gw / 2 + 12, ly, "▼ UPLOAD", 8, CYAN, True, "w")

    def _wave_palette(self, R):
        """Colours per (height level, age bucket): brighter with height, fading with age."""
        pal = self._wave_pal.get(R)
        if pal is None:
            pal = []
            for stops in (WAVE_DOWN, WAVE_UP):
                levels = [None]
                for k in range(1, R + 1):
                    lit = ramp(stops, k / R)
                    levels.append([blend(lit, UNLIT, 0.3 + 0.7 * b / 7) for b in range(8)])
                pal.append(levels)
            self._wave_pal[R] = pal
        return pal

    def draw_wave(self):
        ox, oy, cols, R, z, sx, sy = self.wave_geom
        n = self.s.net
        d = list(n.wave_down)[-cols:]
        u = list(n.wave_up)[-cols:]
        scale = max(max(d), max(u), 64 * 1024)
        rs = math.sqrt(scale)

        def heights(vals):  # square-root scale; any traffic at all lights at least one cell
            return [min(R, math.ceil(R * math.sqrt(v) / rs)) if v > 0 else 0 for v in vals]
        hd, hu = heights(d), heights(u)
        pd, pu = self._wave_palette(R)
        ages = [i * 8 // cols for i in range(cols)]
        rng = range(cols)
        rows = []
        for k in range(R, 0, -1):               # download half, top row = tallest level
            lv = pd[k]
            rows.append("{" + " ".join([lv[ages[i]] if hd[i] >= k else UNLIT for i in rng]) + "}")
        rows.append("{" + " ".join([AXIS] * cols) + "}")
        for k in range(1, R + 1):               # upload half, mirrored below the axis
            lv = pu[k]
            rows.append("{" + " ".join([lv[ages[i]] if hu[i] >= k else UNLIT for i in rng]) + "}")
        img = tk.PhotoImage(width=cols, height=2 * R + 1)
        img.put(" ".join(rows))
        big = img.zoom(z, z)
        self.wave_imgs = (img, big)
        self.c.cur = "w"
        self.c.create_image(ox, oy, image=big, anchor="nw")
        self.text(sx, sy, f"AUTO SCALE  ·  TOP {fmt_bytes(scale, True)}  ·  10 SAMPLES/S", 8, MUTED, True, "e")
        self.c.cur = "s"
        self._wave_seq = n.seq

    def draw_adapters(self, x, y, w, h):
        nics = self.s.net.nic_view
        self.card(x, y, w, h, CYAN, "Adapters", f"{len(nics)} active")
        avail = h - 58 - 10
        rows = max(1, int(avail // 52))
        shown = nics[:rows]
        rh = min(130, avail / max(1, len(shown)))   # fewer adapters -> taller heat strips
        row = y + 58
        if not nics:
            self.text(x + w / 2, y + h / 2, "Waiting for adapter data…", 10, MUTED, anchor="center")
        for name, down, up, hd, hu, speed, _ in shown:
            self.text(x + 24, row, name if len(name) <= 30 else name[:29] + "…", 10, TEXT, True)
            sp = f"   ·   {speed / 1000:g} Gb/s" if speed >= 1000 else (f"   ·   {speed} Mb/s" if speed else "")
            self.text(x + w - 24, row, f"▼ {fmt_bytes(down, True)}    ▲ {fmt_bytes(up, True)}{sp}",
                      9, MUTED, anchor="e")
            self.heat(x + 24, row + 14, w - 48, rh - 30, [hd, hu], labels=["▼", "▲"], gutter=18)
            row += rh

    def draw_conns(self, x, y, w, h):
        n = self.s.net
        self.card(x, y, w, h, MAGENTA, "Connections by process",
                  f"{n.remote_hosts} remote hosts" if n.conns_ready else "")
        if not n.conns_ready:
            self.text(x + w / 2, y + h / 2, "Scanning connections…", 10, MUTED, anchor="center")
            return
        top = n.conn_top
        row, rh = y + 58, 40
        rows = max(1, int((h - 58 - 6) // rh))
        mx = max((c for _, c, _ in top), default=1)
        for name, count, remote in top[:rows]:
            self.text(x + 24, row, name if len(name) <= 24 else name[:23] + "…", 10, TEXT, True)
            self.text(x + w - 24, row, str(count), 12, TEXT, False, "e", NUM)
            self.text(x + w - 56, row, remote, 8, MUTED, anchor="e")
            self.bar("conn " + name, x + 24, row + 14, w - 48, 6, count / mx * 100, MAGENTA)
            row += rh
        if not top:
            self.text(x + w / 2, y + h / 2, "No established connections", 10, MUTED, anchor="center")

    # ---- processes tab
    def draw_processes(self, W, H):
        s, pp = self.s, self.s.procs
        pad, gap, top, th = 22, 16, 64, 88
        tiles = (
            ("Processes", str(pp.total_procs or s.nproc), f"{len(pp.rows)} unique programs", VIOLET),
            ("Threads", f"{pp.total_threads:,}" if pp.total_threads else "…", "across all processes", CYAN),
            ("CPU load", f"{s.cpu:.0f}%", f"{s.freq / 1000:.2f} GHz", CYAN),
            ("Memory in use", f"{s.vm.used / 2**30:.1f} GB", f"of {s.vm.total / 2**30:.0f} GB", MAGENTA),
        )
        tw = (W - 2 * pad - 3 * gap) / 4
        for i, (lab, val, sub, col) in enumerate(tiles):
            self.tile(pad + i * (tw + gap), top, tw, th, lab, val, sub, col)
        x, y = pad, top + th + gap
        w, h = W - 2 * pad, H - pad - (top + th + gap)
        self.card(x, y, w, h, VIOLET, "Processes",
                  "grouped by program  ·  memory = private working set  ·  click CPU or MEMORY to sort")
        if not pp.ready:
            self.text(x + w / 2, y + h / 2, "Measuring process activity…", 10, MUTED, anchor="center")
            return
        key = 1 if self.procs_sort == "cpu" else 2
        rows = sorted(pp.rows, key=lambda r: -r[key])
        name_x = x + 24
        heat_x, heat_w = x + int(w * 0.27), int(w * 0.38)
        cpu_r = heat_x + heat_w + 110
        mem_r = cpu_r + 130
        cnt_r = x + w - 24
        hy = y + 62
        self.label(name_x, hy, "Program")
        rh = 26
        ry0 = hy + 16
        n = max(0, int((y + h - 14 - ry0) // rh))
        rows = rows[:n]
        # auto scale: the busiest program in view sets the top colour (at least 2%)
        top = max([2.0] + [v for r in rows for v in r[5]])
        self.label(heat_x, hy, f"CPU  ·  last 60 s  ·  scale 0-{top:.0f}%")
        self.heat_legend(heat_x + heat_w, hy)
        for k, label, right in (("cpu", "CPU", cpu_r), ("mem", "Memory", mem_r)):
            on = self.procs_sort == k
            self.text(right, hy, label.upper() + ("  ▼" if on else ""), 8, TEXT if on else MUTED, True, "e")
            self.add_hit(right - 90, hy - 10, right + 4, hy + 10, lambda k=k: self.set_sort(k))
        self.label(cnt_r, hy, "Procs", anchor="e")
        if not rows:
            return
        self.heat(heat_x, ry0, heat_w, len(rows) * rh, [[min(100.0, v * 100 / top) for v in r[5]] for r in rows])
        for i, (name, cpu, mem, count, _, _) in enumerate(rows):
            cy = ry0 + i * rh + rh / 2
            if i:  # row gaps over the heat strip
                self.c.create_line(heat_x, ry0 + i * rh, heat_x + heat_w, ry0 + i * rh, fill=CARD, width=self.px(4))
            self.text(name_x, cy, name if len(name) <= 30 else name[:29] + "…", 10, TEXT, True)
            self.text(cpu_r, cy, f"{cpu:.1f}%", 11, load_color(cpu, TEXT if cpu >= 1 else MUTED), False, "e", NUM)
            self.text(mem_r, cy, fmt_bytes(mem), 11, TEXT, False, "e", NUM)
            self.text(cnt_r, cy, str(count), 10, MUTED, False, "e", NUM)

    # ---- history tab
    HIST_CHARTS = (("CPU load", "cpu", "%", "CYAN"), ("GPU load", "gpu", "%", "MAGENTA"),
                   ("CPU temperature", "cpu_temp", "temp", "CYAN"), ("GPU temperature", "gpu_temp", "temp", "MAGENTA"),
                   ("Memory used", "ram", "%", "VIOLET"), ("Network", "net", "rate", "AMBER"))

    def set_range(self, rng):
        self.cfg["history_range"] = rng
        self._size = None

    def _hist_value(self, kind, v):
        if v is None:
            return None
        return v * 9 / 5 + 32 if kind == "temp" and TEMP_F else v

    def _hist_fmt(self, kind, v):
        if v is None:
            return "N/A"
        if kind == "temp":
            return f"{v:.0f}°{'F' if TEMP_F else 'C'}"
        return fmt_bytes(v, True) if kind == "rate" else f"{v:.0f}%"

    def draw_history(self, W, H):
        s, pad, gap, top = self.s, 22, 16, 64
        hist = s.history
        rng = self.cfg["history_range"] if self.cfg["history_range"] in History.RANGES else "10m"
        rows = hist.series(rng)
        now = time.time()
        span = History.RANGES[rng]
        t0 = now - span if span else hist.start
        t1 = max(now, t0 + 1)
        # top strip: session info + range selector
        self.rrect(pad, top, W - 2 * pad, 46, 14, CARD, CARD_EDGE)
        self.c.create_oval(pad + 20, top + 20, pad + 26, top + 26, fill=LIME, outline="")
        self.text(pad + 36, top + 23, "HISTORY", 10, TEXT, True)
        dur = int(now - hist.start)
        self.text(pad + 116, top + 23, f"session started {time.strftime('%H:%M', time.localtime(hist.start))}  ·  "
                                       f"{dur // 3600} h {dur % 3600 // 60:02d} min  ·  hover a chart for exact values",
                  8, MUTED)
        x = W - pad - 14
        for key, label in (("session", "SESSION"), ("1h", "1 HOUR"), ("10m", "10 MIN")):
            w = self.measure(label, 8, True) + 26
            x -= w
            self.pill(x, top + 10, w, 26, label, key == rng, LIME, lambda k=key: self.set_range(k))
            x -= 6
        # 2 x 3 chart grid
        y0 = top + 46 + gap
        cw, ch = (W - 2 * pad - gap) / 2, (H - pad - y0 - 2 * gap) / 3
        self.hist_charts = []
        for i, (title, key, kind, acc) in enumerate(self.HIST_CHARTS):
            cx, cy = pad + (i % 2) * (cw + gap), y0 + (i // 2) * (ch + gap)
            self._chart(cx, cy, cw, ch, title, key, kind, globals()[acc], rows, t0, t1, rng)

    def _chart(self, x, y, w, h, title, key, kind, color, rows, t0, t1, rng):
        self.rrect(x, y, w, h, 14, CARD, CARD_EDGE)
        self.c.create_oval(x + 18, y + 19, x + 24, y + 25, fill=color, outline="")
        self.text(x + 32, y + 22, title.upper(), 9, TEXT, True)
        keys = ("down", "up") if key == "net" else (key,)
        cols = [History.KEYS.index(k) for k in keys]
        series = [[(t, self._hist_value(kind, v[c])) for t, v in rows] for c in cols]
        vals = [v for ser in series for _, v in ser if v is not None]
        px0, py0 = x + 58, y + 40
        pw, ph = w - 58 - 18, h - 40 - 26
        if not vals:
            msg = "No data  ·  needs LibreHardwareMonitor (see Sensors tab)" if kind == "temp" else "No data yet"
            self.text(x + w / 2, y + h / 2 + 8, msg, 9, MUTED, anchor="center")
            self.hist_charts.append(None)
            return
        cur = [ser[-1][1] for ser in series]
        main = [v for _, v in series[0] if v is not None]
        stats = (f"now {self._hist_fmt(kind, cur[0])}   ·   avg {self._hist_fmt(kind, sum(main) / len(main))}"
                 f"   ·   peak {self._hist_fmt(kind, max(main))}") if main else ""
        if key == "net":
            stats = f"▼ {fmt_bytes(cur[0] or 0, True)}   ▲ {fmt_bytes(cur[1] or 0, True)}   ·   peak ▼ {fmt_bytes(max(main), True)}"
        self.text(x + w - 18, y + 22, stats, 8, MUTED, anchor="e")
        if kind == "%":
            lo, hi = 0.0, 100.0
        elif kind == "temp":
            lo, hi = math.floor((min(vals) - 4) / 10) * 10, math.ceil((max(vals) + 4) / 10) * 10
        else:
            lo, hi = 0.0, max(max(vals) * 1.15, 64 * 1024)
        for j in range(5):  # grid + y labels
            gy = py0 + ph * j / 4
            self.c.create_line(px0, gy, px0 + pw, gy, fill=GRID)
            v = hi - (hi - lo) * j / 4
            lab = fmt_bytes(v, True) if kind == "rate" else f"{v:.0f}"
            self.text(px0 - 8, gy, lab, 7, MUTED, anchor="e")
        span = t1 - t0
        for j, frac in enumerate((0, 0.5, 1)):  # x labels
            tx = px0 + pw * frac
            if j == 2:
                lab = "now"
            elif rng == "session":
                lab = time.strftime("%H:%M", time.localtime(t0 + span * frac))
            else:
                lab = f"−{(span * (1 - frac)) / 60:.0f} min"
            self.text(tx, py0 + ph + 13, lab, 7, MUTED, anchor="w" if j == 0 else "e" if j == 2 else "center")
        tx = lambda t: px0 + pw * min(1, max(0, (t - t0) / span))  # noqa: E731
        ty = lambda v: py0 + ph - ph * min(1, max(0, (v - lo) / (hi - lo)))  # noqa: E731
        palette = (color, CYAN if color != CYAN else MAGENTA)
        for k, ser in enumerate(series):
            seg = []
            for t, v in ser + [(None, None)]:
                if v is None:  # gaps (sensor missing) break the line
                    if len(seg) >= 4:
                        if k == 0:
                            self.c.create_polygon([seg[0], py0 + ph] + seg + [seg[-2], py0 + ph],
                                                  fill=blend(palette[k], CARD, 0.16), outline="")
                        self.c.create_line(seg, fill=palette[k], width=self.px(2))
                    seg = []
                else:
                    seg += [tx(t), ty(v)]
        self.hist_charts.append((px0, py0, pw, ph, series, kind, t0, span, lo, hi, palette))

    def on_leave(self, e):
        self.hover_x = None
        self.cv.delete("hover")

    def draw_hover(self):
        """Crosshair synced across all history charts at the mouse's time position."""
        self.cv.delete("hover")
        if self.tab != "history" or self.hover_x is None or self.mini or self.picker_open or self.settings_open:
            return
        hx, hy = self.hover_x
        target = next((c for c in self.hist_charts if c and c[0] <= hx <= c[0] + c[2] and c[1] <= hy <= c[1] + c[3]),
                      None)
        if not target:
            return
        frac = (hx - target[0]) / target[2]
        cur, self.c.cur, self.c.mode = (self.c.cur, self.c.mode), "hover", "both"
        for chart in self.hist_charts:
            if not chart:
                continue
            px0, py0, pw, ph, series, kind, t0, span, lo, hi, palette = chart
            t = t0 + span * frac
            lx = px0 + pw * frac
            self.c.create_line(lx, py0, lx, py0 + ph, fill=MUTED, dash=(2, 3))
            labels = []
            for k, ser in enumerate(series):
                pts = [(abs(tt - t), v) for tt, v in ser if v is not None]
                if not pts:
                    continue
                d, v = min(pts)
                if d > span / 40 + 2:  # nothing recorded at that moment
                    continue
                vy = py0 + ph - ph * min(1, max(0, (v - lo) / (hi - lo)))
                self.c.create_oval(lx - 4, vy - 4, lx + 4, vy + 4, fill=palette[k], outline=CARD, width=2)
                labels.append((("▼ " if k == 0 else "▲ ") if len(series) > 1 else "") + self._hist_fmt(kind, v))
            if labels:
                txt = "   ".join(labels) + "   ·   " + time.strftime("%H:%M:%S", time.localtime(t))
                tw = self.measure(txt, 8, True) + 20
                bx = min(max(lx - tw / 2, px0), px0 + pw - tw)
                self.rrect(bx, py0 + 4, tw, 22, 11, TRACK, blend(palette[0], TRACK, 0.5))
                self.text(bx + tw / 2, py0 + 15, txt, 8, TEXT, True, "center")
        self.c.cur, self.c.mode = cur
        if self.S != 1:
            self.cv.scale("hover", 0, 0, self.S, self.S)

    # ---- sensors tab
    KIND_COLORS = {"cpu": "CYAN", "mainboard": "LIME", "chip": "LIME", "nvidia": "MAGENTA", "ati": "MAGENTA",
                   "amd": "MAGENTA", "intel": "MAGENTA", "hdd": "AMBER", "ram": "VIOLET", "nic": "AMBER"}
    SENSOR_GROUPS = (("Temperatures", "Temperatures"), ("Fans", "Fans"), ("Powers", "Power"),
                     ("Voltages", "Voltages"), ("Controls", "Fan control"))

    def _sensor_val(self, group, v, unit):
        if group == "Temperatures":
            return fmt_temp(v)
        if group == "Fans":
            return f"{v:,.0f} RPM"
        if group == "Powers":
            return f"{v:.1f} W"
        if group == "Voltages":
            return f"{v:.3f} V"
        return f"{v:.0f} {unit}".strip()

    def draw_sensors(self, W, H):
        s, pad, gap, top = self.s, 22, 16, 64
        sp = s.sensors
        cards = []  # (title, accent, rows [(section) | (name, value text, bar 0-100 or None, bar colour, extra)])
        if sp.ok:
            for hw in sp.tree:
                rows = []
                for group, label in self.SENSOR_GROUPS:
                    items = hw["groups"].get(group)
                    if not items:
                        continue
                    rows.append((label,))
                    top_rpm = max([mx or v for _, v, _, _, mx in items] + [1]) if group == "Fans" else 1
                    for name, v, unit, mn, mx in items:
                        bar = col = None
                        if group == "Temperatures":
                            bar, col = min(100, max(0, v)), heat_color(min(1, max(0, (v - 25) / 70)))
                        elif group == "Fans":
                            bar, col = v / top_rpm * 100, LIME
                        elif group == "Controls":
                            bar, col = v, LIME
                        extra = f"max {self._sensor_val(group, mx, unit)}" if mx is not None else ""
                        rows.append((name, self._sensor_val(group, v, unit), bar, col, extra))
                cards.append((hw["name"], globals()[self.KIND_COLORS.get(hw["kind"], "MUTED")], rows))
        g = s.gpu or {}
        if s.gpu_source == "nvml" and g and not DEMO:  # NVIDIA driver details (always available)
            rows = [("NVIDIA driver",)]
            for name, val in (("Temperature", fmt_temp(g.get("temp"))),
                              ("Fan", "N/A" if g.get("fan") is None else f"{g['fan']:.0f} %"),
                              ("Core clock", "N/A" if g.get("clock") is None else f"{g['clock']:.0f} MHz"),
                              ("Memory clock", "N/A" if g.get("mem_clock") is None else f"{g['mem_clock']:.0f} MHz"),
                              ("Power", "N/A" if g.get("power") is None else
                               f"{g['power']:.0f} of {g.get('power_limit') or 0:.0f} W"),
                              ("Performance state", "N/A" if g.get("pstate") is None else f"P{g['pstate']}")):
                bar = g["fan"] if name == "Fan" and g.get("fan") is not None else None
                rows.append((name, val, bar, LIME, ""))
            cards.insert(0, (g.get("name", "GPU"), MAGENTA, rows))
        y = top
        if not sp.ok:  # setup instructions
            h = 150
            self.rrect(pad, y, W - 2 * pad, h, 16, CARD, CARD_EDGE)
            self.c.create_oval(pad + 20, y + 20, pad + 26, y + 26, fill=AMBER, outline="")
            self.text(pad + 36, y + 23, "MORE SENSORS WITH LIBREHARDWAREMONITOR", 10, TEXT, True)
            self.text(W - pad - 20, y + 23, f"looking for it at {sp.url}  ·  checks every 10 s", 8, MUTED, anchor="e")
            for i, line in enumerate((
                    "Windows doesn't share CPU temperatures, fan speeds, voltages or motherboard sensors with normal programs.",
                    "1.  Download and run LibreHardwareMonitor (free, open source) as administrator.",
                    "2.  In LibreHardwareMonitor: Options  →  Remote Web Server  →  Run   (default port 8085).",
                    "3.  PULSE connects automatically: this tab fills with every sensor, and CPU temperature appears everywhere.")):
                self.text(pad + 36, y + 56 + i * 22, line, 9, TEXT if i else MUTED)
            y += h + gap
        if not cards:
            return
        ncol = 3 if W >= 1250 else 2
        colw = (W - 2 * pad - (ncol - 1) * gap) / ncol
        heights = [y] * ncol
        bottom = H - pad
        for title, acc, rows in cards:
            c = heights.index(min(heights))
            cx, cy = pad + c * (colw + gap), heights[c]
            fit = max(0, int((bottom - cy - 60) // 22))
            shown = rows[:fit]
            if len(rows) > fit and fit:
                shown = rows[:fit - 1]
            ch = 52 + len(shown) * 22 + (22 if len(shown) < len(rows) else 0) + 6
            if fit < 2:
                continue
            self.rrect(cx, cy, colw, ch, 14, CARD, CARD_EDGE)
            self.c.create_oval(cx + 18, cy + 19, cx + 24, cy + 25, fill=acc, outline="")
            self.text(cx + 32, cy + 22, title if len(title) <= 34 else title[:33] + "…", 10, TEXT, True)
            ry = cy + 52
            for row in shown:
                if len(row) == 1:
                    self.label(cx + 20, ry, row[0])
                else:
                    name, val, bar, col, extra = row
                    self.text(cx + 30, ry, name if len(name) <= 22 else name[:21] + "…", 9, TEXT)
                    self.text(cx + colw - 20, ry, val, 10, TEXT, False, "e", NUM)
                    if extra:
                        self.text(cx + colw - 100, ry, extra, 7, MUTED, anchor="e")
                    if bar is not None:
                        bx, bw = cx + colw * 0.42, colw * 0.13
                        self.rrect(bx, ry - 3, bw, 6, 3, TRACK)
                        if bar > 0.5:
                            self.rrect(bx, ry - 3, max(6, bw * min(bar, 100) / 100), 6, 3, col)
                ry += 22
            if len(shown) < len(rows):
                self.text(cx + 30, ry, f"+ {len(rows) - len(shown)} more", 8, MUTED)
            heights[c] = cy + ch + gap

    # ---- mini mode
    def layout_mini(self, W, H):
        s, pad = self.s, 14
        self.c.create_text(pad, 20, text="PULSE", anchor="w", fill=TEXT, font=(NUM, 12, "bold"))
        if self.alerts:
            self.text(pad + 62, 20, f"⚠ {len(self.alerts)}", 9, HOT, True)
        elif self.recorder.active:
            self.text(pad + 62, 20, "● REC", 8, HOT, True)
        self.pill(W - pad - 50, 8, 50, 22, "FULL", False, TEXT, self.toggle_mini)
        self.pill(W - pad - 50 - 6 - 44, 8, 44, 22, "PIN", self.pinned, CYAN, self.toggle_pin)
        g = s.gpu
        cpu_d = f"{s.freq / 1000:.2f} GHz" + (f"  ·  {fmt_temp(s.cpu_temp)}" if s.cpu_temp is not None else "")
        rows = [("CPU", CYAN, f"{s.cpu:.0f}%", cpu_d, s.cpu)]
        if g:
            u = g["util"] or 0
            detail = "  ·  ".join(x for x in (fmt_temp(g["temp"]) if g.get("temp") is not None else "",
                                              f"{g['power']:.0f} W" if g.get("power") is not None else "") if x)
            rows.append(("GPU", MAGENTA, f"{u:.0f}%", detail, u))
        rows.append(("RAM", VIOLET, f"{s.vm.percent:.0f}%",
                     f"{s.vm.used / 2**30:.1f} / {s.vm.total / 2**30:.0f} GB", s.vm.percent))
        rows.append(("NET", AMBER, f"▼ {fmt_bytes(s.down, True)}", f"▲ {fmt_bytes(s.up, True)}", None))
        y0 = 40
        rh = (H - y0 - 8) / len(rows)
        for i, (label, col, val, detail, pct) in enumerate(rows):
            ry = y0 + i * rh
            self.c.create_oval(pad, ry + 7, pad + 6, ry + 13, fill=col, outline="")
            self.text(pad + 12, ry + 10, label, 8, MUTED, True)
            self.text(pad + 48, ry + 10, val, 12, TEXT, False, "w", NUM)
            self.text(W - pad, ry + 10, detail, 8, MUTED, False, "e")
            if pct is None:
                peak = max(max(s.down_hist), 256 * 1024)
                self.spark(pad, ry + 21, W - 2 * pad, max(8, rh - 26), s.down_hist, col, peak)
            else:
                self.bar("mini " + label, pad, ry + 22, W - 2 * pad, 5, pct, load_color(pct, col))

    # ---- alerts / status overlay
    def dismiss_alerts(self):
        self._dismissed = set(self._alerted)
        self.rec_error = ""
        self._size = None

    def draw_alerts(self, W, H):
        show = bool(self._alerted - self._dismissed)
        lines = list(self.alerts[:4]) if show else []
        if self.rec_error:
            lines.append(self.rec_error)
        if not lines:
            return
        w = 330
        h = 40 + len(lines) * 19
        x, y = W - 22 - w - 14, H - 22 - h - 14
        self.c.extra = ("overlay",)  # raised above the animated layer every frame
        self.rrect(x, y, w, h, 12, blend(HOT, CARD, 0.14), HOT)
        n = len(self.alerts) if show else 0
        self.text(x + 16, y + 19, f"⚠  {n} ALERT{'S' if n != 1 else ''}" if n else "⚠  NOTICE", 9, HOT, True)
        self.text(x + w - 16, y + 19, "click to dismiss", 8, MUTED, False, "e")
        for i, line in enumerate(lines):
            self.text(x + 16, y + 40 + i * 19, line, 9, TEXT)
        self.c.extra = ()
        self.add_hit(x, y, x + w, y + h, self.dismiss_alerts)

    # ---- settings screen
    LIMITS = (("cpu_load", "CPU load", "%"), ("cpu_temp", "CPU temperature", "temp"),
              ("gpu_temp", "GPU temperature", "temp"), ("ram", "RAM used", "%"),
              ("vram", "VRAM used", "%"), ("disk", "Drive full", "%"))

    def toggle_settings(self):
        if self.mini:
            return
        self.settings_open = not self.settings_open
        self.picker_open = False
        self._size = None

    def adjust_limit(self, key, kind, step):
        lim = self.cfg["alerts"]
        if kind == "temp":
            shown = lim[key] * 9 / 5 + 32 if TEMP_F else lim[key]
            shown = round(shown) + step
            c = (shown - 32) * 5 / 9 if TEMP_F else shown
            lim[key] = round(min(110.0, max(40.0, c)), 2)
        else:
            lim[key] = min(100, max(10, round(lim[key] / 5) * 5 + step * 5))
        self.set_cfg("alerts", lim)

    def set_unit(self, unit):
        global TEMP_F
        TEMP_F = unit == "F"
        self.set_cfg("temp_unit", unit)

    def set_ui_scale(self, step):
        self.cfg["ui_scale"] = round(min(2.0, max(0.8, self.cfg["ui_scale"] + step)), 2)
        save_settings(self.cfg)
        self.apply_scale()
        self._moons = {}
        self._size = None

    def set_fps(self, fps):
        self.frame_ms = 1000 // fps
        self.set_cfg("fps", fps)

    def reset_limits(self):
        self.set_cfg("alerts", dict(DEFAULTS["alerts"]))

    def toggle_switch(self, x, y, on, action):
        """A small on/off switch."""
        self.rrect(x, y, 40, 20, 10, blend(CYAN, TRACK, 0.55) if on else TRACK, CYAN if on else CARD_EDGE)
        kx = x + 30 if on else x + 10
        self.c.create_oval(kx - 7, y + 3, kx + 7, y + 17, fill=TEXT if on else MUTED, outline="")
        self.add_hit(x - 4, y - 4, x + 44, y + 24, action)

    def segmented(self, x, y, options, current, accent):
        """Row of pill buttons; options = [(value, label, action)]."""
        for value, label, action in options:
            w = self.measure(label, 8, True) + 24
            self.pill(x, y, w, 24, label, value == current, accent, action)
            x += w + 6
        return x

    def draw_settings(self, W, H):
        self.c.extra = ("overlay",)
        self.c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50", outline="")
        self.add_hit(0, 0, W, H, self.toggle_settings)  # click outside closes
        pw, ph = min(W - 80, 900), 520
        px, py = (W - pw) / 2, max(70, (H - ph) / 2)
        self.rrect(px, py, pw, ph, 18, CARD, CARD_EDGE)
        self.add_hit(px, py, px + pw, py + ph, lambda: None)
        self.text(px + 26, py + 32, "SETTINGS", 11, TEXT, True)
        self.text(px + 116, py + 32, "changes apply and save immediately  ·  S or Esc to close", 8, MUTED)
        self.pill(px + pw - 26 - 64, py + 19, 64, 26, "DONE", True, TEXT, self.toggle_settings)
        # left column: alert limits
        lx, ly = px + 26, py + 74
        self.label(lx, ly, "Alert limits  ·  alert after 3 s at or above")
        for i, (key, name, kind) in enumerate(self.LIMITS):
            ry = ly + 34 + i * 40
            v = self.cfg["alerts"][key]
            shown = (f"{v * 9 / 5 + 32:.0f} °F" if TEMP_F else f"{v:.0f} °C") if kind == "temp" else f"{v:.0f} %"
            self.text(lx, ry, name, 10, TEXT)
            self.pill(lx + 200, ry - 13, 28, 26, "−", False, TEXT, lambda k=key, t=kind: self.adjust_limit(k, t, -1))
            self.text(lx + 268, ry, shown, 11, TEXT, False, "center", NUM)
            self.pill(lx + 308, ry - 13, 28, 26, "+", False, TEXT, lambda k=key, t=kind: self.adjust_limit(k, t, 1))
        self.pill(lx, ly + 34 + 6 * 40 - 4, 150, 26, "RESET ALERT LIMITS", False, TEXT, self.reset_limits)
        # right column: display, tray & startup, sensors
        rx = px + pw / 2 + 10
        ry = py + 74
        self.label(rx, ry, "Display")
        rows = [("Temperature unit", lambda x, y: self.segmented(
                    x, y - 12, [("C", "°C", lambda: self.set_unit("C")), ("F", "°F", lambda: self.set_unit("F"))],
                    "F" if TEMP_F else "C", CYAN)),
                ("UI size", lambda x, y: (self.pill(x, y - 12, 28, 24, "−", False, TEXT, lambda: self.set_ui_scale(-0.1)),
                                          self.text(x + 64, y, f"{self.cfg['ui_scale'] * 100:.0f} %", 10, TEXT, False,
                                                    "center", NUM),
                                          self.pill(x + 100, y - 12, 28, 24, "+", False, TEXT,
                                                    lambda: self.set_ui_scale(0.1)))),
                ("Animation", lambda x, y: self.segmented(
                    x, y - 12, [(30, "SMOOTH 30 FPS", lambda: self.set_fps(30)), (15, "ECO 15 FPS", lambda: self.set_fps(15))],
                    1000 // self.frame_ms, CYAN)),
                ("Colour theme", lambda x, y: self.pill(x, y - 12, 130, 24, f"◐  {THEMES[THEME]['name'].upper()}", True,
                                                        VIOLET, lambda: (setattr(self, "settings_open", False),
                                                                         self.toggle_picker())))]
        for i, (name, widget) in enumerate(rows):
            y = ry + 34 + i * 38
            self.text(rx, y, name, 10, TEXT)
            widget(rx + 170, y)
        ry += 34 + len(rows) * 38 + 8
        self.label(rx, ry, "Tray & startup")
        toggles = [("Startup screen", self.cfg["splash"], lambda: self.set_cfg("splash", not self.cfg["splash"])),
                   ("Tray icon", bool(self.tray), lambda: (self.set_tray(not self.tray), save_settings(self.cfg),
                                                           setattr(self, "_size", None))),
                   ("Minimise to tray", self.cfg["minimize_to_tray"],
                    lambda: self.set_cfg("minimize_to_tray", not self.cfg["minimize_to_tray"])),
                   ("Alert notifications", self.cfg["notifications"],
                    lambda: self.set_cfg("notifications", not self.cfg["notifications"])),
                   ("Start with Windows", get_autostart(), lambda: self.set_autostart(not get_autostart()))]
        for i, (name, on, action) in enumerate(toggles):
            y = ry + 30 + i * 32
            self.text(rx, y, name, 10, TEXT)
            self.toggle_switch(rx + 170, y - 10, on, action)
        y = ry + 30 + len(toggles) * 32 + 8
        sp = self.s.sensors
        self.label(rx, y, "Sensors")
        self.c.create_oval(rx, y + 21, rx + 8, y + 29, fill=LIME if sp.ok else MUTED, outline="")
        self.text(rx + 16, y + 25, "LibreHardwareMonitor connected" if sp.ok else
                  f"LibreHardwareMonitor not found  ·  {sp.url}", 9, TEXT if sp.ok else MUTED)
        self.text(px + 26, py + ph - 24, f"PULSE {VERSION}  ·  settings file: {SETTINGS_PATH if not DEMO else '%APPDATA%'}",
                  7, MUTED)
        self.c.extra = ()

    # ---- session summary (after a recording stops)
    def open_log_folder(self):
        try:
            os.startfile(os.path.dirname(self.summary["path"]))
        except (OSError, TypeError, KeyError):
            pass

    def draw_summary(self, W, H):
        sm = self.summary
        self.c.extra = ("overlay",)
        self.c.create_rectangle(0, 0, W, H, fill=BG, stipple="gray50", outline="")
        self.add_hit(0, 0, W, H, self.close_overlays)
        pw, ph = 560, 400
        px, py = (W - pw) / 2, (H - ph) / 2
        self.rrect(px, py, pw, ph, 18, CARD, HOT)
        self.add_hit(px, py, px + pw, py + ph, lambda: None)
        self.c.create_oval(px + 26, py + 27, px + 34, py + 35, fill=HOT, outline="")
        self.text(px + 44, py + 31, "RECORDING SAVED", 11, TEXT, True)
        d = int(sm["duration"])
        self.text(px + pw - 26, py + 31, f"{d // 3600}:{d % 3600 // 60:02d}:{d % 60:02d}  ·  {sm['rows']:,} samples",
                  9, MUTED, anchor="e")
        self.text(px + 26, py + 56, os.path.basename(sm["path"]), 9, MUTED)
        self.label(px + 300, py + 92, "Average", anchor="e")
        self.label(px + 420, py + 92, "Peak", anchor="e")
        names = (("cpu", "CPU load", "%"), ("cpu_temp", "CPU temperature", "temp"), ("gpu", "GPU load", "%"),
                 ("gpu_temp", "GPU temperature", "temp"), ("gpu_power", "GPU power", "W"), ("ram", "RAM used", "%"))
        for i, (k, name, kind) in enumerate(names):
            y = py + 120 + i * 30
            avg, peak = sm["stats"][k]
            f = (lambda v: fmt_temp(v)) if kind == "temp" else (lambda v, u=kind: "N/A" if v is None else
                                                                 f"{v:.0f} %" if u == "%" else f"{v:.0f} W")
            self.text(px + 26, y, name, 10, TEXT)
            self.text(px + 300, y, f(avg), 11, TEXT if avg is not None else MUTED, False, "e", NUM)
            self.text(px + 420, y, f(peak), 11, HOT if kind == "temp" and peak and peak >= 85 else TEXT, False, "e", NUM)
        y = py + 120 + len(names) * 30
        self.text(px + 26, y, "Network", 10, TEXT)
        self.text(px + 420, y, f"▼ {fmt_bytes(sm['down'])}   ▲ {fmt_bytes(sm['up'])}", 10, TEXT, False, "e", NUM)
        self.pill(px + pw - 26 - 80, py + ph - 46, 80, 28, "CLOSE", True, TEXT, self.close_overlays)
        self.pill(px + pw - 26 - 80 - 10 - 130, py + ph - 46, 130, 28, "OPEN FOLDER", False, TEXT,
                  self.open_log_folder)
        self.c.extra = ()

    # ---- frame
    def frame(self):
        t0 = time.perf_counter()
        now = time.monotonic()
        self.dt = min(now - self._last_frame, 0.1)
        self._last_frame = now
        state = self.root.state()
        if state == "iconic" and self.cfg["minimize_to_tray"] and self.tray:
            self.root.withdraw()            # minimise to tray instead of the taskbar
            state = "withdrawn"
        iconic = state in ("iconic", "withdrawn")
        visible = not iconic and not self.mini
        self.s.net.set_fast(self.tab == "network" and visible)      # 10 Hz only while on screen
        self.s.procs.set_active(self.tab == "processes" and visible)
        if iconic:                          # minimised / in the tray: keep sampling, alerts and logging; skip drawing
            if now - self.s._t >= 1.0:
                self.s.update()
                self.after_sample()
            self._size = None               # full redraw on restore
            self.root.after(250, self.frame)
            return
        if self.cv.winfo_width() < 280 or self.cv.winfo_height() < 170:  # not laid out yet
            self.root.after(30, self.frame)
            return
        full = False
        if now - self.s._t >= 1.0:          # new sample -> redraw everything
            self.s.update()
            self.after_sample()
            full = True
        S = self.S
        PW, PH = self.cv.winfo_width(), self.cv.winfo_height()
        if (PW, PH, S) != self._size:
            self._size = (PW, PH, S)
            full = True
        W, H = PW / S, PH / S  # layout happens in design units; scaled to real pixels below
        self.frac = min((now - self.s._t) / 1.0, 1.0)
        self.c.mode = "both" if full else "a"
        self.cv.delete("all" if full else "a")
        if full:
            self.imgs = []
            self.anim_calls = []
            self.wave_geom = None
            self.layout(W, H)
            if S != 1:
                self.cv.scale("all", 0, 0, S, S)
            if not self._dot_on or self.picker_open or self.settings_open or self.summary:
                self._dot_on = False  # mini mode / overlay open: hide the heartbeat
                self.dot_cv.place_forget()
            if self.tab == "history":
                self.draw_hover()
        else:
            for fn, a, k in self.anim_calls:
                fn(self, *a, **k)
            if S != 1:
                self.cv.scale("a", 0, 0, S, S)
            if self.cv.find_withtag("slider&&a"):  # only while gliding
                self.cv.tag_lower("slider&&a", "tabtext")  # highlight stays under the tab labels
            # waveform has its own layer, refreshed whenever a new 10 Hz sample lands
            if self.wave_geom and self.s.net.seq != self._wave_seq:
                self.c.mode = "w"
                self.cv.delete("w")
                self.draw_wave()
                if S != 1:
                    self.cv.scale("w", 0, 0, S, S)
                self.cv.tag_lower("w", "wgrid")  # keep the grid gaps on top
            self.cv.tag_raise("overlay")  # alert panel stays above redrawn graphs/bars
            self.cv.tag_raise("hover")
        if self._dot_on:
            self.tick_dot()
        self.root.after(max(1, int(self.frame_ms - (time.perf_counter() - t0) * 1000)), self.frame)

    def layout(self, W, H):
        self.hits = []
        self._dot_on = False  # draw_header turns it back on
        if self.mini:
            self.layout_mini(W, H)
            return
        self.draw_header(W)
        if self.tab == "network":
            self.draw_network(W, H)
        elif self.tab == "processes":
            self.draw_processes(W, H)
        elif self.tab == "history":
            self.draw_history(W, H)
        elif self.tab == "sensors":
            self.draw_sensors(W, H)
        else:
            self.draw_overview(W, H)
        self.draw_alerts(W, H)
        if self.summary:
            self.draw_summary(W, H)
        if self.settings_open:
            self.draw_settings(W, H)
        if self.picker_open:
            self.draw_picker(W, H)

    def draw_overview(self, W, H):
        pad, gap = 22, 16
        top = 64
        avail = H - top - pad - gap
        h1 = int(avail * 0.52)
        h2 = avail - h1
        half = (W - 2 * pad - gap) / 2
        self.draw_cpu(pad, top, half, h1)
        self.draw_gpu(pad + half + gap, top, half, h1)
        third = (W - 2 * pad - 2 * gap) / 3
        y2 = top + h1 + gap
        self.draw_mem(pad, y2, third, h2)
        self.draw_disk(pad + third + gap, y2, third, h2)
        self.draw_net(pad + 2 * (third + gap), y2, third, h2)


if __name__ == "__main__":
    App().root.mainloop()
