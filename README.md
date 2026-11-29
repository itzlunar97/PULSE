# PULSE — Hardware Monitor for Windows

**PULSE** is a sleek, real-time hardware monitor for Windows. It shows CPU, GPU, memory, storage, network and per-program activity in one window, using heat maps, smooth animated gauges and a pixelated network waveform. Threshold alerts, CSV logging, a compact always-on-top overlay and eight colour themes are built in.

It is a single Python file with one dependency (`psutil`). It's built to stay light while it runs: about 15–20% of one CPU core at a smooth 30 fps, and about 1% while minimised.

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
- **Thermal and cooling testing:** log every second to CSV, then compare runs after changing fans, airflow, undervolts or power limits.
- **Troubleshooting slowdowns:** find which program is eating CPU or memory, which drive is filling up, or what is using your network.
- **A desk dashboard:** leave it open on a second monitor as an always-on status display.

---

## Features

### Overview tab
| Panel | What it shows |
|---|---|
| **CPU** | Total load ring, **live** clock speed (including boost, not just the rated speed), temperature*, thread count, a load graph, and a **per-thread heat map** of the last 60 s |
| **GPU** (NVIDIA) | Utilisation ring, temperature, power draw, core clock, VRAM and power-limit bars, and a **heat map** of utilisation, temperature, power and VRAM over 60 s |
| **Memory** | RAM usage ring, in use and available, a usage graph, and page file usage |
| **Storage** | Live read and write throughput, plus capacity bars for every drive |
| **Network** | Live download and upload rates with auto-scaling graphs |

\*CPU temperature needs LibreHardwareMonitor. See [CPU temperature](#cpu-temperature-optional).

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

### Alerts
A red panel appears when a reading stays at or above its limit for **3 consecutive seconds**, so one-second spikes don't trigger it. If PULSE is in the background, its taskbar button flashes. Click the panel to dismiss it. It comes back if a new alert starts.

<img src="docs/screenshots/alerts.png" width="620" alt="Alert panel reading '1 ALERT: GPU temp 63 °C, limit 60' with 'click to dismiss'">

| Alert | Default limit |
|---|---|
| CPU load | 95 % |
| CPU temperature* | 90 °C |
| GPU temperature | 83 °C |
| RAM used | 90 % |
| VRAM used | 95 % |
| Any drive full | 95 % |

The limits can be changed in the [settings file](#settings).

### CSV logging
Click **● REC** (or press `L`) to record one row per second to `Documents\PULSE Logs\pulse_<date>_<time>.csv`. The button shows the elapsed time while recording. Columns:

```
time, cpu_pct, cpu_mhz, cpu_temp_c, ram_pct, ram_used_gb, gpu_pct, gpu_temp_c, gpu_power_w,
vram_used_mb, net_down_Bps, net_up_Bps, disk_read_Bps, disk_write_Bps
```

The files open directly in Excel, Google Sheets, or any plotting tool.

### Mini mode and pin
- **MINI** (or `M`) shrinks PULSE to a small **always-on-top overlay** with CPU, GPU, RAM and network. **FULL** returns to the full window.
- **PIN** (or `T`) keeps the full window on top of other windows.

<img src="docs/screenshots/mini.png" width="380" alt="Mini overlay showing CPU, GPU, RAM and network at a glance">

### Colour themes
Click **◐ THEME** (or press `P`) to open the theme picker. Each card previews that theme's background, accent colours and heat-map gradient, and clicking one applies it instantly. Everything follows the theme: cards, gauges, graphs, heat maps, the network waveform, the startup screen, and the window's title bar (light for Daylight, dark for the rest). Your choice is remembered.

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

### Startup screen
When PULSE opens, a startup screen with the crescent-moon logo and a progress bar shows while it connects to the sensors and takes a first full reading. CPU usage has to be measured over about a second, so this lets the dashboard open with **real numbers instead of zeros**. Once everything is ready, the startup screen **crossfades** into the dashboard. The whole sequence takes about 2 seconds. To skip it, launch with `--no-splash` or set `"splash": false` in the [settings file](#settings).

<img src="docs/screenshots/splash.png" width="460" alt="Startup screen: crescent-moon logo, PULSE wordmark and a gradient progress bar reading 'Taking first readings'">

### Demo mode
Launch with `--demo` to run PULSE on **simulated data**: a made-up gaming PC with fictional programs and network traffic, using only IP addresses reserved for documentation. Nothing is read from your computer. It's handy for presentations, trying out themes, and taking screenshots without showing anything private. All screenshots in this README are made this way by `python tools/make_screenshots.py`, which captures only PULSE's own window.

### Remembers your setup
Window size and position (including maximised state), last tab, sort order, pin and mini mode are saved when you close PULSE and restored the next time you open it. If a saved position belongs to a monitor that's no longer connected, the window is moved back on screen.

---

## Requirements

- **Windows 10 or 11** (64-bit). PULSE uses Windows-only system APIs.
- **Python 3.9 or newer** (developed and tested on Python 3.13). Tkinter is included with the standard Python installer.
- **[psutil](https://pypi.org/project/psutil/)**
- **Optional:** an **NVIDIA GPU** with drivers installed, for the GPU panel. AMD and Intel GPUs aren't supported yet.
- **Optional:** **[LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor)**, for CPU temperature.

## Installation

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

PULSE's window uses `pulse.ico` automatically, and so does its taskbar button, except on Microsoft Store Python (see [Standalone PULSE.exe](#standalone-pulseexe-recommended-for-everyday-use)). The startup screen uses `pulse.png`. Both are generated by `tools/make_icon.py` (no extra packages needed), so the design can be tweaked and rebuilt with `python tools/make_icon.py`.

Closing the PULSE window fully exits the program; nothing keeps running in the background. Without a console, any error messages are hidden. If PULSE won't start, run `python hwmonitor.py` once to see them.

### Standalone PULSE.exe (recommended for everyday use)

You can build PULSE into a normal Windows program, `PULSE.exe`, with the crescent-moon icon built in:

```bash
pip install pyinstaller
python tools/build_exe.py
```

This creates `dist\PULSE\PULSE.exe`. Keep the whole `dist\PULSE` folder together, then pin `PULSE.exe` to the taskbar or Start menu, or make a desktop shortcut to it. It opens without a console window, and Task Manager lists it as "PULSE Hardware Monitor". Rebuild it after updating `hwmonitor.py`.

**Why it helps:** if your Python came from the **Microsoft Store**, Windows runs every Python script under the Store package's identity, so the taskbar always shows the **Python logo** whatever icon the program sets. `PULSE.exe` is its own program, so the taskbar shows the PULSE moon. With Python from [python.org](https://www.python.org/downloads/) this limitation doesn't apply, so running the script directly should show the moon as well.

PyInstaller-built programs are sometimes wrongly flagged by antivirus software. If that happens, you can allow it or keep running `PULSE.pyw` instead.

### Command-line options

| Option | Effect |
|---|---|
| `--overview` | Open on the Overview tab |
| `--network` | Open on the Network tab |
| `--processes` | Open on the Processes tab |
| `--mini` | Start in mini overlay mode |
| `--no-splash` | Skip the startup screen and open immediately |
| `--demo` | Show simulated data instead of your PC's (see [Demo mode](#demo-mode)) |

Without an option, PULSE opens the way you left it. The options also work with `pythonw` and `PULSE.pyw`, e.g. `pythonw hwmonitor.py --mini`.

---

## Keyboard shortcuts

| Key | Action |
|---|---|
| `1` / `2` / `3` | Overview / Network / Processes tab |
| `Ctrl` + `Tab` | Next tab |
| `M` | Toggle mini overlay |
| `T` | Toggle always-on-top (pin) |
| `L` | Start or stop CSV logging |
| `P` | Open or close the theme picker (in mini mode, cycle themes) |
| `Esc` | Close the theme picker |

All of these are also clickable buttons in the header.

---

## CPU temperature (optional)

Windows doesn't let normal programs read CPU temperature sensors, which is especially true of AMD Ryzen. PULSE gets it from **LibreHardwareMonitor**, a free, open-source sensor tool:

1. Download and run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor/releases). It needs administrator rights to read sensors.
2. In LibreHardwareMonitor, enable **Options → Remote Web Server → Run**. The default port is `8085`.
3. PULSE detects it within about 10 seconds. The CPU temperature appears in the CPU card and mini mode, and the CPU temperature alert turns on.

Until then, the temperature reads **N/A**. Everything else works without it. If you use a different port, change `lhm_url` in the settings file.

---

## Settings

Settings are stored in `%APPDATA%\PULSE\settings.json`. The file is created the first time you close PULSE. To change alert limits, the LibreHardwareMonitor address or the startup screen, edit it while PULSE is closed:

```json
{
  "theme": "pulse",
  "splash": true,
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

`theme` can be `pulse`, `synthwave`, `terminal`, `nord`, `ember`, `glacier`, `graphite` or `daylight`. The picker sets it for you. Delete the file to reset everything to defaults.

---

## How it works

PULSE is designed to stay out of the way of what you're actually doing.

- **Data sources (fast, with no extra processes):**
  - **GPU:** read directly from NVIDIA's driver library (`nvml.dll`) in a few microseconds. If that library can't be loaded, PULSE falls back to `nvidia-smi`.
  - **Live CPU clock:** Windows' `% Processor Performance` counter (PDH) scaled by the rated clock, because `psutil` on Windows only reports the fixed rated speed.
  - **Processes:** every process is read in **one** `NtQuerySystemInformation` call (about 5 ms). The usual per-process approach takes about 2.5 s for 300+ processes.
  - **Network, memory and disks:** `psutil`.
- **Threads:** slow calls (memory, page file, disk capacity, network, process and connection scans) run on background threads, so the window never stutters. The detailed network (10 samples a second) and process sampling only run while their tab is visible.
- **Rendering:** a layered Tkinter canvas. Static content (text, cards, heat maps) is redrawn once per sample. Only the moving parts (rings, bars and scrolling graphs) are redrawn at 30 fps. Heat maps and the waveform are drawn as images, not thousands of shapes. While minimised, PULSE keeps sampling (so alerts and logging still work) but stops drawing.

## Limitations

- **Windows only.**
- **GPU:** only NVIDIA GPUs are shown. If a system has several, the first one is used.
- **CPU temperature:** requires LibreHardwareMonitor (see above).
- **Fan speeds and motherboard sensors** aren't shown yet.
- **Network by program:** the Network tab counts connections per program, not bandwidth per program.

## Roadmap ideas

- Fan speeds and extra sensors from LibreHardwareMonitor
- AMD and Intel GPU support
- A built-in viewer for recorded CSV logs
- System tray icon
- An in-app settings screen for alert limits

## License

PULSE is released under the [MIT License](LICENSE). You're free to use, modify and share it, including in your own projects, as long as the copyright notice is kept.
