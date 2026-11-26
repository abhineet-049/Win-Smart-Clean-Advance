# Win Smart Clean Advance V1.0

Professional Windows cleaning & maintenance suite — a native PySide6 desktop
application with a dark cyan "cyber-tech" dashboard UI.

## Rebranding / configuration

**Everything brand/version/path related lives in `app_config.py`.** Window
titles, the About page, HTML report headers/footers, log/report folder
locations, the top-bar logo caption, and the Nuitka build metadata should
all be updated there — nowhere else. `ui/theme.py` is the equivalent single
source of truth for colors/design tokens used by custom-painted widgets.

## Running (development)

```bash
pip install -r requirements.txt
python main.py
```

On first launch, Password Protection is enabled with a default password of
**`1111`** (see `app_config.DEFAULT_PASSWORD`) — you'll be prompted to enter
it at startup. Change it immediately via Settings > Change Password (current
password = `1111`), or disable protection entirely via the Enable/Disable
radio buttons.

On Windows this will prompt for UAC elevation automatically (the app
performs registry and protected-path operations). On other platforms the
elevation request is skipped and Windows-only tool actions show an
informational dialog instead of failing silently.

## Building a standalone executable

```
build.bat
```

Uses Nuitka (not PyInstaller) per the packaging requirements — `--standalone`
mode, the `pyside6` plugin, and `--windows-uac-admin` to embed the elevation
manifest. Requires an MSVC Build Tools or MinGW64 C compiler on the build
machine.

## Architecture

```
win_smart_clean/
  main.py                  entrypoint: elevation, stylesheet, window bootstrap
  app_config.py             single source of truth for branding/paths/version
  ui/
    theme.py                 design tokens (colors, sizes) for Python-painted widgets
    main_window.py            frameless shell: assembles topbar/sidebar/pages/statusbar
    topbar.py                 custom title bar + segmented action toolbar + window controls
    sidebar.py                nav rail + rotating logo footer
    statusbar.py               bottom OS/admin/progress/space/status segments
    pages/                     one module per page (see build brief page list)
      base_page.py              shared header/footer + scan/clean thread wiring
      dashboard.py, quick_clean.py, advanced_clean.py, privacy.py,
      browsers.py, maintenance.py, storage.py, network.py,
      reports.py, scheduler.py, settings.py, about.py
    widgets/
      donut_gauge.py            QPainter ring/donut gauge (reused everywhere)
      toggle_switch.py           custom-painted ON/OFF switch
      card.py, stat_card.py, risk_badge.py
      items_table.py             checkbox + risk-badge data table
      action_table.py             table with real QPushButton action cells
      category_chip.py, browser_tabs.py
  services/
    scanner.py                  real folder scanning (temp/cache/etc.)
    cleaner.py                   dry-run-capable deletion logic
    system_info.py               live psutil/platform system stats
    network_tools.py             ping / DNS lookup / traceroute / firewall
    report_store.py              sqlite history + scheduled jobs + HTML export
    worker_threads.py            QThread wrappers around scanner/cleaner
  resources/
    style.qss                   global stylesheet (dark cyan cyber-tech theme)
    icons/, images/
  build.bat
  requirements.txt
```

## Notable implementation choices (per build brief)

- **No native title bar.** `MainWindow` sets `Qt.FramelessWindowHint`;
  `TopBar` supplies all chrome and implements drag-to-move itself.
- **No QtCharts.** `DonutGauge` is a single reusable `QPainter`-based ring
  widget used for every gauge/donut across all pages.
- **No native checkbox for toggles.** `ToggleSwitch` is a custom-painted
  `QCheckBox` subclass with an animated sliding knob.
- **Real `QPushButton`s in table cells**, not styled static text, for the
  Maintenance/Storage/Network action columns (`ActionTable`).
- **`QButtonGroup` of checkable buttons**, not `QTabWidget`, for the
  Browsers page tab selector (`BrowserTabs`).
- Scan/clean run on background `QThread`s (`services/worker_threads.py`)
  so the UI never blocks, with live progress reported to the bottom status
  bar.
- Destructive cleaning always goes through a confirmation dialog; a
  `dry_run` mode exists in `services/cleaner.py` for preview-only runs.
- A few genuinely deep Windows-API-only categories (DISM internals, Store
  cache internals, WER enumeration) use clearly-documented estimates
  rather than being silently faked — see `NEEDS_WINDOWS_API` in
  `services/scanner.py`.
