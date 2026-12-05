# <img src="preview/icon.png" width="28" style="vertical-align:middle;margin-right:6px;"> Pronote Modder

Customize and deploy **Pronote Mobile** (Android) with a modern dark theme, in one click.

## Preview

<p align="center">
  <img src="preview/before.png" width="45%" alt="Before">
  <img src="preview/after.png" width="45%" alt="After (Gray)">
</p>

<p align="center">
  <img src="preview/gray_home.png" width="18%" alt="Gray">
  <img src="preview/pink_home.png" width="18%" alt="Pink">
  <img src="preview/blue_home.png" width="18%" alt="Blue">
  <img src="preview/green_home.png" width="18%" alt="Green">
  <img src="preview/purple_home.png" width="18%" alt="Purple">
</p>

## Download

**➡️ [Download the latest release](https://github.com/bleacher-cc/PronoteModder/releases/latest)**

The release contains the pre-built tools, base APK and keystore. Extract them into the project folder and you're ready to go.

## Features

- 10 color themes (Gray, OLED Black, Blue, Electric Blue, Pink, Green, Purple, Red, Orange, Cyan)
- Hide profile photo (neutral silhouette)
- Color-coded grades (green / orange / red)
- Hide banners, widgets, footer
- Compact 52px header with larger icons
- Clean sidebar (Notifications, Contact, Disconnect)
- Fast 120ms animations (zero color flash)
- Disable Firebase / HMS telemetry

## Requirements

1. Python 3 (tkinter included, no pip dependencies)
2. ADB in PATH (USB debugging enabled on the phone)
3. Android build tools (`zipalign`, `apksigner`, `jre`) — included in the release

## Usage

```powershell
python pronote_modder.py
```

1. Connect your phone via USB (debugging authorized).
2. Check the green "Connected" status (refresh ADB if needed).
3. Pick a theme and toggle the options.
4. Click **Build, Sign & Install via ADB**.

## License

See [LICENSE](LICENSE) (GPL-3.0). Personal use and pull requests are welcome.