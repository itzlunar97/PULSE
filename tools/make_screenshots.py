"""
Regenerates the README screenshots in docs/screenshots/ using demo mode (simulated data),
so no information from the machine running it ends up in the images.

    python tools/make_screenshots.py

Only PULSE's own window contents are captured (Win32 PrintWindow, client area), never the screen,
and settings go to a throwaway folder so your real PULSE settings are untouched.
"""
import ctypes
import os
import struct
import sys
import tempfile
import time
import zlib

os.environ["APPDATA"] = tempfile.mkdtemp(prefix="pulse_shots_")  # isolated settings
sys.argv.append("--demo")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "screenshots")
sys.path.insert(0, ROOT)
import hwmonitor as hm  # noqa: E402

u32, g32 = ctypes.windll.user32, ctypes.windll.gdi32


class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


class BIH(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("w", ctypes.c_int32), ("h", ctypes.c_int32), ("planes", ctypes.c_uint16),
                ("bits", ctypes.c_uint16), ("comp", ctypes.c_uint32), ("rest", ctypes.c_uint32 * 5)]


def save_png(path, w, h, rgb_rows):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\0" + r for r in rgb_rows)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def capture(hwnd, name, crop=None):
    """Render one window's client area (not the screen) into docs/screenshots/<name>."""
    rc = RECT()
    u32.GetClientRect(hwnd, ctypes.byref(rc))
    w, h = rc.r, rc.b
    hdc = u32.GetDC(0)
    mdc = g32.CreateCompatibleDC(hdc)
    bmp = g32.CreateCompatibleBitmap(hdc, w, h)
    g32.SelectObject(mdc, bmp)
    u32.PrintWindow(hwnd, mdc, 1 | 2)  # PW_CLIENTONLY | PW_RENDERFULLCONTENT
    bi = BIH(40, w, -h, 1, 32, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    g32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    g32.DeleteObject(bmp)
    g32.DeleteDC(mdc)
    u32.ReleaseDC(0, hdc)
    x0, y0, cw, ch = crop or (0, 0, w, h)
    rows = []
    for y in range(y0, y0 + ch):
        line = buf.raw[(y * w + x0) * 4:(y * w + x0 + cw) * 4]
        px = bytearray(cw * 3)
        px[0::3], px[1::3], px[2::3] = line[2::4], line[1::4], line[0::4]  # BGRA -> RGB
        rows.append(bytes(px))
    save_png(os.path.join(OUT, name), cw, ch, rows)
    print("  saved", name, f"{cw}x{ch}")


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.join(os.environ["APPDATA"], "PULSE"), exist_ok=True)
    with open(hm.SETTINGS_PATH, "w") as f:
        f.write('{"geometry": "1280x800+40+40", "theme": "pulse"}')
    hm.get_autostart = lambda: False  # never read or show the real Start-with-Windows setting
    app = hm.App()
    if app.tray:  # the alert shot must not pop real Windows notifications
        app.tray.notify = lambda *a: True

    def run(s):
        end = time.monotonic() + s
        while time.monotonic() < end:
            app.root.update()
            time.sleep(0.005)

    # startup screen, caught mid-load
    while app.splash and app.splash.progress < 0.55:
        run(0.02)
    run(0.25)
    if app.splash:
        capture(u32.GetAncestor(app.splash.top.winfo_id(), 2), "splash.png")
    while app.splash:
        run(0.05)
    run(2.5)
    hwnd = app.hwnd

    def shot(name, tab=None, theme=None, settle=2.5, crop=None):
        if theme:
            app.set_theme(theme)
        if tab:
            app.set_tab(tab)
        run(settle)
        capture(hwnd, name, crop)

    shot("overview.png", "overview")
    shot("network.png", "network", settle=3)
    shot("processes.png", "processes")
    app.set_range("session")
    app.set_tab("history")
    run(2)
    chart = next(c for c in app.hist_charts if c)  # hover the crosshair over the middle of the charts
    app.hover_x = (chart[0] + chart[2] * 0.62, chart[1] + 30)
    app.draw_hover()
    run(0.3)
    capture(hwnd, "history.png")
    app.hover_x = None
    shot("sensors.png", "sensors")
    app.set_tab("overview")
    app.toggle_settings()
    run(1.5)
    capture(hwnd, "settings.png")
    app.close_overlays()
    hm.Recorder.folder = staticmethod(lambda: os.path.join(os.environ["APPDATA"], "logs"))
    app.toggle_rec()
    run(6)
    app.toggle_rec()
    run(1.5)
    capture(hwnd, "summary.png", crop=(1280 // 2 - 300, 800 // 2 - 220, 600, 440))
    app.close_overlays()
    app.set_tab("overview")
    app.toggle_picker()
    run(1.5)
    capture(hwnd, "themes.png")
    app.close_picker()
    shot("theme-synthwave.png", "overview", "synthwave")
    shot("theme-daylight.png", "overview", "daylight")
    shot("theme-terminal.png", "network", "terminal", settle=3)
    # alerts: lower the GPU temperature limit so the demo's ~64 °C trips it (needs 3 s above the limit)
    app.set_theme("pulse")
    app.set_tab("overview")
    app.cfg["alerts"]["gpu_temp"] = 60
    run(5)
    if not app.alerts:
        print("  warning: no alert fired for alerts.png")
    capture(hwnd, "alerts.png", crop=(1280 - 620, 800 - 260, 620, 260))
    app.cfg["alerts"]["gpu_temp"] = 83
    app.dismiss_alerts()
    # mini overlay
    app.toggle_mini()
    run(2.5)
    if app.window_hidden():
        app.show_window()
        run(1.5)
    print("  mini window:", app.root.state(), app.root.geometry())
    capture(hwnd, "mini.png")
    app.root.destroy()
    print("done ->", OUT)


if __name__ == "__main__":
    main()
