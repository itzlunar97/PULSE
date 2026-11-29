# Changelog

All notable changes to PULSE are listed here. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

Nothing yet.

## [1.0.0] - 2026-11-29

First versioned release, also available as a ready-to-run `PULSE.exe` on the [Releases page](https://github.com/itzlunar97/PULSE/releases/tag/v1.0.0).

### Added
- **History tab:** charts of CPU and GPU load, CPU and GPU temperature, memory and network over the last 10 minutes, 1 hour or the whole session. Each shows its current, average and peak values, and a hover crosshair is synced across all six charts. PULSE keeps every second for the last hour and 10-second averages for up to 24 hours.
- **Sensors tab:** every temperature, fan speed, power and voltage sensor from LibreHardwareMonitor, grouped by component, with bars and session maximums. NVIDIA GPUs always show the driver's readings (temperature, fan, core and memory clock, power, performance state). Without LibreHardwareMonitor, the tab explains how to set it up.
- **AMD and Intel GPU support:** usage and dedicated memory from Windows' own GPU counters (the same source Task Manager uses), plus temperature, power and clock when LibreHardwareMonitor is running.
- **Tray icon:** live readings in its tooltip, left-click to show PULSE, and a right-click menu (show/hide, mini overlay, Start with Windows, minimise to tray, notifications, settings, exit).
- **Start with Windows** (optional): starts at sign-in, hidden in the tray, using a normal per-user startup entry with no administrator rights needed.
- **Minimise to tray** (optional): PULSE keeps sampling, alerting and logging in the background.
- **Windows notifications for alerts** when PULSE is in the background or in the tray.
- **Settings screen** (⚙ or `S`): alert limits, °C/°F, UI size, 30 or 15 fps animation, colour theme, startup screen, and tray and startup options, plus LibreHardwareMonitor connection status.
- **Recording summary:** stopping a CSV recording shows average and peak load, temperatures, GPU power and RAM, plus network totals, with a button to open the log folder.
- **Sharp on high-DPI screens:** PULSE draws at full resolution on displays scaled to 125–200%. A **UI size** setting (80–200%) adds your own enlargement.
- **Downloadable releases:** each version tag is tested, built into `PULSE.exe` and published automatically.
- **Automated tests:** `tests/smoke_test.py` drives every tab, theme, overlay and setting in demo mode, and runs on GitHub for every push.
- New command-line options: `--history`, `--sensors` and `--tray`.
- Demo mode now simulates a 2-hour session, LibreHardwareMonitor sensors and NVIDIA driver details.

### Changed
- The header fits five tabs and a ⚙ settings button. The minimum window size is now 1140 × 720.
- The GPU card shows **N/A**, instead of 0, for readings a GPU doesn't report, and its heat map only shows the rows that GPU supports.
- Temperatures follow the °C/°F setting everywhere, including alerts, charts and the tray tooltip.

### Before 1.0

PULSE was developed in public before it had version numbers. Those changes are all part of 1.0.0:

- **Dashboard:** CPU (live clock, per-thread heat map), GPU, memory, storage and network panels, smooth 30 fps animation, light on CPU.
- **Network tab:** pixelated 10-samples-a-second traffic waveform, adapters, and connections by program.
- **Processes tab:** programs grouped by name with CPU heat strips. Process scanning uses a single system call, about 450× faster than reading each process.
- **Alerts, CSV logging, mini overlay, pin, and remembered window settings.**
- **Eight colour themes** with a live theme picker, including the Daylight light theme.
- **Branding:** crescent-moon icon, startup screen that crossfades into the dashboard, redesigned header with a sliding tab highlight.
- **Running it:** windowless launcher (`PULSE.pyw`), standalone `PULSE.exe` build (so the taskbar shows PULSE's icon on Microsoft Store Python), demo mode, and README screenshots.

[Unreleased]: https://github.com/itzlunar97/PULSE/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/itzlunar97/PULSE/releases/tag/v1.0.0
