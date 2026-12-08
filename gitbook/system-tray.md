---
description: "Opt-in tray icon that shows tokens and dollars saved, opens the dashboard, and alerts you when a new Preflight release is out."
---

# System Tray

Preflight can show a small icon in your system tray while it runs. It is **opt-in** and **Windows only for now** (macOS and Linux are planned).

![Preflight tray icon states: live, update available, proxy offline](.gitbook/assets/tray/tray-icon.png)

## Install

```bash
pip install ".[tray]"
```

## Use it

Start the proxy with the tray:

```bash
preflight proxy --tray
```

Or attach a tray to a proxy that is already running:

```bash
preflight tray --port 8787
```

The icon is the Preflight logomark. Windows hides new icons in the overflow flyout (the `^` arrow by the clock); drag it onto the taskbar to pin it. Right-click it:

![Preflight tray right-click menu](.gitbook/assets/tray/tray-menu.png)

| Item | What it does |
| --- | --- |
| `▼ 256M tokens · ~$765.96 saved` | Lifetime tokens and estimated dollars saved (input compression plus output reduction). Click to open the dashboard. |
| **Open Dashboard** | Opens `/dashboard` of the proxy. Also the double-click action. |
| **Update available: x.y.z** | Appears only when a newer release exists; opens the release page. A one-time notification is also shown. |
| **Quit Preflight** | With `preflight proxy --tray`, shuts the proxy down gracefully. With `preflight tray`, only closes the tray (`Exit`). |

The icon turns grey while the proxy is unreachable and gets an orange dot when an update is available. Hovering shows the same totals.

## Notes

- Stats are polled from the proxy's `/stats` endpoint every 5 seconds; nothing leaves your machine.
- Update alerts reuse Preflight's existing update check and honour `PREFLIGHT_UPDATE_CHECK=off`.
- On unsupported platforms or without the extra, `--tray` prints why and the proxy starts normally.
