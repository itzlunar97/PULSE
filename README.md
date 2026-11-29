# PULSE — Hardware Monitor for Windows

[![CI](https://github.com/itzlunar97/PULSE/actions/workflows/ci.yml/badge.svg)](https://github.com/itzlunar97/PULSE/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/itzlunar97/PULSE?label=download)](https://github.com/itzlunar97/PULSE/releases/latest)

**PULSE** is a sleek, real-time hardware monitor for Windows. It shows CPU, GPU, memory, storage, network, sensors and per-program activity in one window, using heat maps, smooth animated gauges and a pixelated network waveform. It also includes:

- **History charts** going back over your whole session
- **Threshold alerts** with Windows notifications
- **CSV logging** with session summaries
- A **tray icon** and an option to start with Windows
- A compact **always-on-top overlay**
- **Eight colour themes**
- An **in-app settings screen**

**New in 1.0:** History and Sensors tabs, AMD and Intel GPU support, a tray icon with Start with Windows and alert notifications, a settings screen, recording summaries, and sharp rendering on high-DPI screens. See the [changelog](CHANGELOG.md).

It is a single Python file with one dependency (`psutil`), or a ready-to-run `PULSE.exe` from [Releases](https://github.com/itzlunar97/PULSE/releases/latest). It's built to stay light while it runs: about 15–20% of one CPU core at a smooth 30 fps, and about 1% while minimised or in the tray.

![PULSE Overview tab: CPU with per-thread heat map, GPU with utilisation, temperature, power and VRAM heat map, memory, storage and network panels](docs/screenshots/overview.png)

<sub>All screenshots use PULSE's [demo mode](#demo-mode), so the PC, hardware, programs and network addresses shown are simulated.</sub>

---

## Why PULSE exists

Windows has a lot of monitoring tools, but each falls short somewhere:

- **Task Manager** is always available, but it's dense, it hides history, and it doesn't show GPU power, VRAM pressure or live clocks clearly.
- **Vendor utilities** (GPU control panels, motherboard suites) each cover one component, are often heavy, and run their own background services.
- **Enthusiast sensor tools** are powerful but show hundreds of raw numbers in plain tables, which is hard to read at a glance.

PULSE sits in between. It's a **single, good-looking dashboard** that shows what matters at a glance and also keeps **history**, so you can see *trends*, not just the current value. Typical uses:

- **Gaming and benchmarking:** keep the mini overlay on top to watch CPU and GPU load, temperatures and power while you play or stress-test.
- **Thermal and cooling testing:** log a session, read the summary, and compare runs after changing fans, airflow, undervolts or power limits.
- **Troubleshooting slowdowns:** find which program is eating CPU or memory, which drive is filling up, or what is using your network.
- **A desk dashboard:** leave it open on a second monitor, or keep it in the tray and get a notification when something runs hot.

---

## Download

**[Download the latest PULSE.exe](https://github.com/itzlunar97/PULSE/releases/latest)**. Extract the zip, keep the `PULSE` folder together, and run `PULSE.exe`. You don't need to install Python.

The build isn't code-signed, so Windows SmartScreen may ask for confirmation the first time (**More info → Run anyway**). To run from source instead, see [Run from source](#run-from-source).

---

## Features

### Overview tab
| Panel | What it shows |
|---|---|
| **CPU** | Total load ring, **live** clock speed (including boost, not just the rated speed), temperature*, thread count, a load graph, and a **per-thread heat map** of the last 60 s |
| **GPU** | Utilisation ring, temperature, power draw, core clock, VRAM and power-limit bars, and a **heat map** of utilisation, temperature, power and VRAM over 60 s. Works with **NVIDIA, AMD and Intel** GPUs (see [GPU support](#gpu-support)). |
| **Memory** | RAM usage ring, in use and available, a usage graph, and page file usage |
| **Storage** | Live read and write throughput, plus capacity bars for every drive |
| **Network** | Live download and upload rates with auto-scaling graphs |

\*CPU temperature needs LibreHardwareMonitor. See [More sensors](#more-sensors-cpu-temperature-fans-voltages).

### Network tab
- **Pixelated traffic waveform:** an LED-matrix display sampled **10 times a second**. Download rises above the centre line (violet → magenta → amber → white-hot), and upload falls below it (teal → cyan). Older columns fade, and the scale adjusts automatically.
- **Summary tiles:** current down and up rates, session peak, total data since boot, and connection counts (established, listening, UDP).
- **Adapters:** each active network adapter with live rates, link speed and a 60-second heat strip.
- **Connections by process:** which programs have the most open internet connections, with an example remote address for each. Loopback connections are excluded.

![Network tab: summary tiles, pixelated traffic waveform with download above and upload below the centre line, adapter heat strips and connections by process](docs/screenshots/network.png)

### Processes tab
- Programs **grouped by name**, like Task Manager's app groups, with CPU %, memory (private working set, the same figure Task Manager shows) and process count.
- A **60-second CPU heat strip** for each program, on an automatic scale.
- Click **CPU** or **MEMORY** to sort.

![Processes tab: programs grouped by name with a 60-second CPU heat strip, CPU %, memory and process count](docs/screenshots/processes.png)

### History tab
PULSE keeps a longer record in memory: every second for the last hour, and 10-second averages for the whole session (up to 24 hours, about 1 MB).

- **Ranges:** **10 MIN**, **1 HOUR** or **SESSION**.
- **Six charts:** CPU and GPU load, CPU and GPU temperature, memory, and network (download and upload). Each shows its current, average and peak values.
- **Synced crosshair:** hover any chart to read exact values on all six at the same moment.
- **Gaps stay gaps:** a sensor that wasn't available shows a gap in the line, not a misleading zero.

![History tab: six charts over the session with a synced hover crosshair showing values at the same moment on every chart](docs/screenshots/history.png)

### Sensors tab
With [LibreHardwareMonitor](#more-sensors-cpu-temperature-fans-voltages) running, the Sensors tab shows every **temperature, fan speed, power and voltage** sensor, grouped by component: CPU, motherboard, GPU, drives and more. Temperatures and fans get small bars, and each reading shows its session maximum.

On NVIDIA GPUs the tab always shows the driver's own readings: temperature, fan %, core and memory clock, power and performance state. Without LibreHardwareMonitor, the tab explains how to set it up.

![Sensors tab: cards per component listing temperatures, fans, power and voltages with bars and session maximums](docs/screenshots/sensors.png)

### Alerts and notifications
A red panel appears when a reading stays at or above its limit for **3 consecutive seconds**, so one-second spikes don't trigger it. Click the panel to dismiss it. It comes back if a new alert starts.

If PULSE is in the background or in the tray, you also get a **Windows notification**, and the taskbar button flashes.

<img src="docs/screenshots/alerts.png" width="620" alt="Alert panel reading '1 ALERT: GPU temp 63 °C, limit 60' with 'click to dismiss'">

| Alert | Default limit |
|---|---|
| CPU load | 95 % |
| CPU temperature* | 90 °C |
| GPU temperature | 83 °C |
| RAM used | 90 % |
| VRAM used | 95 % |
| Any drive full | 95 % |

Limits can be changed in [Settings](#settings).

### CSV logging and session summary
Click **● REC** (or press `L`) to record one row per second to `Documents\PULSE Logs\pulse_<date>_<time>.csv`. The button shows the elapsed time while recording.

When you stop, a **summary card** shows the average and peak CPU and GPU load, temperature, GPU power and RAM, plus how much data the network moved. It also has a button to open the log folder. This is ideal for comparing before and after a cooling change.

<img src="docs/screenshots/summary.png" width="600" alt="Recording summary card with averages and peaks for CPU load, CPU temperature, GPU load, GPU temperature, GPU power and RAM, plus network totals">

CSV columns:

```
time, cpu_pct, cpu_mhz, cpu_temp_c, ram_pct, ram_used_gb, gpu_pct, gpu_temp_c, gpu_power_w,
vram_used_mb, net_down_Bps, net_up_Bps, disk_read_Bps, disk_write_Bps
```

### Tray icon and Start with Windows
- **Tray icon:** PULSE adds an icon to the notification area. Hover it for live readings (CPU, GPU, RAM and active alerts), left-click to bring PULSE back, or right-click for a menu:
  - Show or hide PULSE
  - Mini overlay
  - Start with Windows
  - Minimise to tray
  - Alert notifications
  - Settings
  - Exit
- **Minimise to tray** (optional): minimising hides PULSE from the taskbar, and it keeps sampling, alerting and logging in the background.
- **Start with Windows** (optional): PULSE starts at sign-in, hidden in the tray. It's a normal per-user startup entry, so no administrator rights are needed, and you can turn it off from the tray menu, Settings, or Task Manager's **Startup apps**.

### Mini mode and pin
- **MINI** (or `M`) shrinks PULSE to a small **always-on-top overlay** with CPU, GPU, RAM and network. **FULL** returns to the full window.
- **PIN** (or `T`) keeps the full window on top of other windows.

<img src="docs/screenshots/mini.png" width="380" alt="Mini overlay showing CPU, GPU, RAM and network at a glance">

### Settings
Click **⚙** (or press `S`). Changes apply and save immediately.

- **Alert limits:** adjust each limit with − / +, or reset them all.
- **Display:**
  - temperature unit: **°C or °F**, everywhere including alerts and charts
  - **UI size** from 80% to 200%
  - animation: **Smooth 30 fps** or **Eco 15 fps**
  - colour theme
- **Tray & startup:** startup screen, tray icon, minimise to tray, alert notifications, and Start with Windows.
- **Sensors:** whether LibreHardwareMonitor is connected.

![Settings screen with alert limits, display options, tray and startup switches and sensor status](docs/screenshots/settings.png)

### Colour themes
Click **◐ THEME** (or press `P`) to open the theme picker. Each card previews that theme's background, accent colours and heat-map gradient, and clicking one applies it instantly. Everything follows the theme: cards, gauges, graphs, heat maps, the network waveform, the startup screen, and the window's title bar (light for Daylight, dark for the rest).

| Theme | Look |
|---|---|
| **Pulse** (default) | Neon cyan, magenta and violet on near-black |
| **Synthwave** | Hot pink, electric cyan and sunset orange on deep purple |
| **Terminal** | Green-phosphor console look with amber highlights |
| **Nord** | Calm, frosty arctic blues on slate |
| **Ember** | Fiery reds, oranges and gold on warm charcoal |
| **Glacier** | Icy blues and aqua on midnight navy |
| **Graphite** | Monochrome greys. Alerts keep their colour so they still stand out. |
| **Daylight** | Light theme with saturated accents, for bright rooms |

In mini mode, `P` cycles to the next theme.

![Theme picker with eight theme cards, each previewing its colours and heat-map gradient](docs/screenshots/themes.png)

<table>
  <tr>
    <td><img src="docs/screenshots/theme-synthwave.png" alt="Overview in the Synthwave theme"></td>
    <td><img src="docs/screenshots/theme-daylight.png" alt="Overview in the Daylight light theme"></td>
    <td><img src="docs/screenshots/theme-terminal.png" alt="Network tab in the Terminal theme"></td>
  </tr>
  <tr>
    <td align="center"><b>Synthwave</b></td>
    <td align="center"><b>Daylight</b></td>
    <td align="center"><b>Terminal</b></td>
  </tr>
</table>

### Sharp on every screen
PULSE tells Windows it handles display scaling itself, so on laptops and 4K monitors set to 125–200% it's drawn at full resolution instead of being stretched and blurred. The **UI size** setting adds your own enlargement on top.

### Startup screen
When PULSE opens, a startup screen with the crescent-moon logo and a progress bar shows while it connects to the sensors and takes a first full reading. CPU usage has to be measured over about a second, so this lets the dashboard open with **real numbers instead of zeros**. Once everything is ready, the startup screen **crossfades** into the dashboard. The whole sequence takes about 2 seconds, and it can be turned off in Settings or with `--no-splash`.

<img src="docs/screenshots/splash.png" width="460" alt="Startup screen: crescent-moon logo, PULSE wordmark and a gradient progress bar reading 'Taking first readings'">

### Demo mode
Launch with `--demo` to run PULSE on **simulated data**: a made-up gaming PC partway through a 2-hour session, with fictional programs, sensors and network traffic, using only IP addresses reserved for documentation. Nothing is read from your computer. It's handy for presentations, trying out themes, and taking screenshots without showing anything private. All screenshots in this README are made this way by `python tools/make_screenshots.py`, which captures only PULSE's own window.

### Remembers your setup
Window size and position (including maximised state), last tab and history range, sort order, theme, pin and mini mode are saved when you close PULSE and restored the next time you open it. If a saved position belongs to a monitor that's no longer connected, the window is moved back on screen.

---

## GPU support

| GPU | What PULSE shows |
|---|---|
| **NVIDIA** | Everything, straight from the driver (`nvml.dll`): load, temperature, power and limit, clocks, VRAM, fan and performance state |
| **AMD and Intel** | Load and dedicated memory from Windows' own GPU counters (the same source Task Manager uses), plus temperature, power and clock when [LibreHardwareMonitor](#more-sensors-cpu-temperature-fans-voltages) is running |

On PCs with more than one GPU (for example integrated graphics plus a graphics card), PULSE uses the one with the most dedicated memory.

## More sensors (CPU temperature, fans, voltages)

Windows doesn't let normal programs read CPU temperatures (especially on AMD Ryzen), fan speeds or motherboard sensors. PULSE gets them from **LibreHardwareMonitor**, a free, open-source sensor tool:

1. Download and run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases). It needs administrator rights to read sensors.
2. In LibreHardwareMonitor, enable **Options → Remote Web Server → Run**. The default port is `8085`.
3. PULSE detects it within about 10 seconds. CPU temperature appears everywhere, the Sensors tab fills in, and AMD and Intel GPUs gain temperature and power readings.

Until then, those readings show **N/A**. Everything else works without it. If you use a different port, change `lhm_url` in the settings file.

---

## Run from source

Requirements:

- **Windows 10 or 11** (64-bit). PULSE uses Windows-only system APIs.
- **Python 3.9 or newer** (developed and tested on Python 3.13). Tkinter is included with the standard Python installer.
- **[psutil](https://pypi.org/project/psutil/)**

```bash
git clone https://github.com/itzlunar97/PULSE.git
cd PULSE
pip install -r requirements.txt
python hwmonitor.py
```

### Running without a console window

`python hwmonitor.py` also opens a console window behind PULSE. To open only the PULSE window:

- **Double-click `PULSE.pyw`.** Windows opens `.pyw` files with `pythonw`, Python's windowless launcher.
- **Or run it with `pythonw`** from a terminal or the Run box (`Win` + `R`):
  ```bash
  pythonw hwmonitor.py
  ```
- **Desktop shortcut:** right-click `PULSE.pyw` → **Show more options** → **Send to** → **Desktop (create shortcut)**. On Windows 10, **Send to** is directly in the right-click menu. To give the shortcut PULSE's crescent-moon icon, right-click it → **Properties** → **Change Icon…** → **Browse…** and pick `pulse.ico` from the PULSE folder.

PULSE's window uses `pulse.ico` automatically, and so does its taskbar button, except on Microsoft Store Python (see the next section). The startup screen uses `pulse.png`. Both are generated by `tools/make_icon.py` (no extra packages needed).

Closing the PULSE window fully exits the program. To keep it running in the background, use **Minimise to tray**. Without a console, any error messages are hidden. If PULSE won't start, run `python hwmonitor.py` once to see them.

### Build PULSE.exe yourself

```bash
pip install pyinstaller
python tools/build_exe.py
```

This creates `dist\PULSE\PULSE.exe`, the same build that [Releases](https://github.com/itzlunar97/PULSE/releases) provide. Keep the whole `dist\PULSE` folder together.

**Why use the .exe:** if your Python came from the **Microsoft Store**, Windows runs every Python script under the Store package's identity, so the taskbar always shows the **Python logo** whatever icon the program sets. `PULSE.exe` is its own program, so the taskbar shows the PULSE moon. With Python from [python.org](https://www.python.org/downloads/) this limitation doesn't apply.

PyInstaller-built programs are sometimes wrongly flagged by antivirus software. If that happens, you can allow it or keep running `PULSE.pyw` instead.

### Command-line options

| Option | Effect |
|---|---|
| `--overview`, `--network`, `--processes`, `--history`, `--sensors` | Open on that tab |
| `--mini` | Start in mini overlay mode |
| `--tray` | Start hidden in the tray (used by Start with Windows) |
| `--no-splash` | Skip the startup screen and open immediately |
| `--demo` | Show simulated data instead of your PC's (see [Demo mode](#demo-mode)) |

Without an option, PULSE opens the way you left it. The options also work with `pythonw`, `PULSE.pyw` and `PULSE.exe`.

---

## Keyboard shortcuts

| Key | Action |
|---|---|
| `1` – `5` | Overview / Network / Processes / History / Sensors tab |
| `Ctrl` + `Tab` | Next tab |
| `S` | Open or close Settings |
| `P` | Open or close the theme picker (in mini mode, cycle themes) |
| `M` | Toggle mini overlay |
| `T` | Toggle always-on-top (pin) |
| `L` | Start or stop CSV logging |
| `Esc` | Close Settings, the theme picker or the summary card |

All of these are also clickable buttons in the header.

---

## Settings file

Everything in the Settings screen is stored in `%APPDATA%\PULSE\settings.json`, together with the window layout. You rarely need to edit it by hand. Close PULSE first if you do:

```json
{
  "theme": "pulse",
  "temp_unit": "C",
  "ui_scale": 1.0,
  "fps": 30,
  "splash": true,
  "tray": true,
  "minimize_to_tray": false,
  "notifications": true,
  "history_range": "10m",
  "lhm_url": "http://localhost:8085/data.json",
  "alerts": {
    "cpu_load": 95,
    "cpu_temp": 90,
    "gpu_temp": 83,
    "ram": 90,
    "vram": 95,
    "disk": 95
  }
}
```

Alert limits are always stored in °C. Start with Windows isn't stored here: it's the `PULSE` entry under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`. Delete the file to reset everything to defaults.

---

## How it works

PULSE is designed to stay out of the way of what you're actually doing.

- **Data sources (fast, with no extra processes):**
  - **NVIDIA GPUs:** read directly from the driver library (`nvml.dll`) in a few microseconds.
  - **Other GPUs:** found through DXGI, with load and memory read from Windows' `GPU Engine` and `GPU Adapter Memory` counters (under 1 ms).
  - **Live CPU clock:** Windows' `% Processor Performance` counter (PDH) scaled by the rated clock, because `psutil` on Windows only reports the fixed rated speed.
  - **Processes:** every process is read in **one** `NtQuerySystemInformation` call (about 5 ms). The usual per-process approach takes about 2.5 s for 300+ processes.
  - **Sensors:** LibreHardwareMonitor's local JSON feed, every 2 seconds.
  - **Network, memory and disks:** `psutil`.
- **Threads:** slow calls run on background threads, so the window never stutters. The detailed network (10 samples a second) and process sampling only run while their tab is visible.
- **Rendering:** a layered Tkinter canvas. Static content (text, cards, heat maps, charts) is redrawn once per sample, and only the moving parts (rings, bars and scrolling graphs) are redrawn every frame. Heat maps and the waveform are drawn as images, not thousands of shapes. Everything is laid out in design units and scaled to real pixels, which is how UI size and high-DPI screens work. While minimised or in the tray, PULSE keeps sampling (so alerts, notifications and logging still work) but stops drawing.
- **Tray and notifications:** Windows' own `Shell_NotifyIcon` via `ctypes`, with no extra packages.

## Development

- **Tests:** `python tests/smoke_test.py` drives the app in demo mode through every tab, theme, overlay and setting, including 150% UI size, and unit-checks the sensor parser and history store. GitHub Actions runs it on every push ([CI](.github/workflows/ci.yml)).
- **Releases:** to make one:
  1. Bump `VERSION` in `hwmonitor.py`.
  2. Move the `[Unreleased]` notes in [CHANGELOG.md](CHANGELOG.md) under the new version.
  3. Push a tag such as `v1.1.0`.

  The [release workflow](.github/workflows/release.yml) then runs the tests, builds `PULSE.exe`, and publishes it with that version's changelog section as the release notes.
- **Screenshots:** `python tools/make_screenshots.py` regenerates every image in this README from demo mode.

## Limitations

- **Windows only.**
- **AMD and Intel GPUs:** temperature, power and clock need LibreHardwareMonitor. Without it, they show load and memory.
- **CPU temperature, fans and motherboard sensors:** need LibreHardwareMonitor.
- **Network by program:** the Network tab counts connections per program, not bandwidth per program.
- **Unsigned build:** Windows SmartScreen may ask for confirmation the first time `PULSE.exe` runs.

## Roadmap ideas

- Click-through gaming overlay with FPS, frame times and 1% lows (via PresentMon)
- Open and chart past CSV logs in the History tab
- Bandwidth per program
- Several GPUs side by side
- Code-signed releases

## License

PULSE is released under the [MIT License](LICENSE). You're free to use, modify and share it, including in your own projects, as long as the copyright notice is kept.
