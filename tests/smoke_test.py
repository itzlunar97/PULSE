"""
End-to-end smoke test: drives PULSE in demo mode through every tab, theme, overlay and setting and
fails if anything raises. Also unit-checks the sensor parser and the history store.

    python tests/smoke_test.py

Uses a throwaway settings/log folder and never touches the Start-with-Windows registry entry.
"""
import os
import sys
import tempfile
import time
import traceback

SANDBOX = tempfile.mkdtemp(prefix="pulse_test_")
os.environ["APPDATA"] = SANDBOX
sys.argv += ["--demo", "--no-splash"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import hwmonitor as hm  # noqa: E402

FAILS = []


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def unit_tests():
    print("unit tests")
    sample = {"Text": "Sensor", "Children": [{"Text": "PC", "ImageURL": "images_icon/computer.png", "Children": [
        {"Text": "Test CPU", "ImageURL": "images_icon/cpu.png", "Children": [
            {"Text": "Temperatures", "Children": [{"Text": "Core (Tctl/Tdie)", "Value": "61,5 °C", "Min": "40 °C",
                                                   "Max": "80 °C", "Children": []}]},
            {"Text": "Powers", "Children": [{"Text": "Package", "Value": "45.2 W", "Children": []}]}]},
        {"Text": "Test Board", "ImageURL": "images_icon/mainboard.png", "Children": [
            {"Text": "Fans", "Children": [{"Text": "CPU Fan", "Value": "1200 RPM", "Children": []}]}]}]}]}
    check(hm.SensorPoller.parse(sample) == 61.5, "CPU temperature parsed from LibreHardwareMonitor JSON")
    tree = hm.SensorPoller.parse_tree(sample)
    check([h["name"] for h in tree] == ["Test CPU", "Test Board"], "sensor tree lists hardware")
    check(tree[1]["groups"]["Fans"][0][:3] == ("CPU Fan", 1200.0, "RPM"), "fan speed parsed with unit")
    h = hm.History(start=0)
    for i in range(5000):
        h.add(i, (i % 100, None, 50, 60, 100, 40, 1e6, 1e5))
    check(len(h.series("10m")) == 600, "10-minute history has 600 points")
    check(len(h.series("1h")) <= 600 and len(h.series("session")) <= 600, "long ranges are thinned to <= 600 points")
    check(h.series("10m")[-1][1][1] is None, "missing sensors stay missing (not zero)")
    hm.TEMP_F = True
    check(hm.fmt_temp(100) == "212 °F", "Fahrenheit conversion")
    hm.TEMP_F = False


def app_tests():
    print("app tests (demo mode)")
    autostart = {"on": False}  # in-memory stand-in for the registry
    hm.get_autostart = lambda: autostart["on"]
    hm.set_autostart = lambda on: autostart.__setitem__("on", on)
    hm.Recorder.folder = staticmethod(lambda: os.path.join(SANDBOX, "logs"))
    errors = []
    app = hm.App()
    app.root.report_callback_exception = lambda *a: errors.append("".join(traceback.format_exception(*a)))
    if app.tray:  # keep test runs quiet
        app.tray.notify = lambda *a: True

    def run(s):
        end = time.monotonic() + s
        while time.monotonic() < end:
            app.root.update()
            time.sleep(0.005)

    def header_gap():
        tabs = [h for h in app.hits if getattr(h[4], "__defaults__", None) and h[4].__defaults__[0] in
                [t[0] for t in app.TABS]]
        tools = [h for h in app.hits if getattr(h[4], "__name__", "") in
                 ("toggle_picker", "toggle_rec", "toggle_pin", "toggle_mini", "toggle_settings")]
        return min(h[0] for h in tools) - max(h[2] for h in tabs)

    run(2)
    check(app.s is not None and app.root.state() == "normal", "window opens")
    for name, *_ in app.TABS:
        app.set_tab(name)
        run(1.3)
    check(not errors, "all 5 tabs draw")
    app.set_tab("history")
    for rng in ("10m", "1h", "session"):
        app.set_range(rng)
        run(1.2)
    chart = next(c for c in app.hist_charts if c)
    app.cv.event_generate("<Motion>", x=int((chart[0] + chart[2] / 2) * app.S), y=int((chart[1] + 20) * app.S))
    run(0.3)
    check(bool(app.cv.find_withtag("hover")), "history hover crosshair appears")
    for key in hm.THEME_ORDER:
        app.set_theme(key)
        run(0.5)
    app.set_theme("pulse")
    check(not errors, "all 8 themes draw")
    app.toggle_picker()
    run(1.2)
    app.close_overlays()
    app.toggle_settings()
    run(1.2)
    check(app.settings_open and not errors, "settings screen draws")
    app.set_unit("F")
    app.adjust_limit("gpu_temp", "temp", 1)
    app.set_fps(15)
    run(1.2)
    check(hm.TEMP_F and app.frame_ms == 66, "°F and eco frame rate apply")
    app.set_unit("C")
    app.set_fps(30)
    app.reset_limits()
    app.close_overlays()
    w = int(app.MIN_FULL[0] * app.S)
    app.root.geometry(f"{w}x{int(760 * app.S)}")
    run(1.5)
    check(header_gap() >= 10, f"header: tabs and toolbar don't touch at minimum width ({header_gap():.0f} px gap)")
    app.set_ui_scale(0.5)  # 150 % UI size: same code path as a high-DPI screen
    app.root.geometry(f"{int(app.MIN_FULL[0] * app.S)}x{int(760 * app.S)}")
    run(1.5)
    check(abs(app.S - 1.5 * app.dpi) < 0.01 and not errors, "150 % UI size draws")
    check(header_gap() >= 10, f"header at 150 %: {header_gap():.0f} px gap")
    for name, *_ in app.TABS:
        app.set_tab(name)
        run(1.1)
    check(not errors, "all tabs draw at 150 %")
    app.set_ui_scale(-0.5)
    app.set_tab("overview")
    app.toggle_mini()
    run(1.5)
    check(app.mini and not errors, "mini overlay")
    app.toggle_mini()
    run(1)
    app.toggle_rec()
    run(3.5)
    app.toggle_rec()
    run(1.2)
    check(bool(app.summary) and app.summary["rows"] >= 2 and not errors, "recording summary card")
    app.close_overlays()
    run(0.5)
    app.on_close()
    if errors:
        print("\n".join(errors))
    check(not errors, "no errors raised while drawing")


if __name__ == "__main__":
    unit_tests()
    app_tests()
    print(f"\n{'FAILED: ' + str(len(FAILS)) if FAILS else 'ALL PASSED'}")
    sys.exit(1 if FAILS else 0)
