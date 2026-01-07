# SyncNext

A modern PyQt6 application for syncing biometric attendance data from ZKT devices to ERPNext.

## Features

- **Modern UI**: Beautiful PyQt6 interface with consistent styling
- **System Tray**: Runs in background with system tray integration
- **Auto Sync**: Configurable automatic synchronization
- **Manual Sync**: Trigger sync on demand
- **Health Monitoring**: Real-time status indicators for devices and ERPNext server
- **Employee Management**: View employees from devices and their attendance status
- **Attendance Dashboard**: 7-day attendance overview
- **SQLite Storage**: All data stored in local SQLite database
- **Settings Management**: Comprehensive settings with tabbed interface
- **Autostart Support**: Linux (systemd) and Windows (task scheduler) support

## Installation

1. Install dependencies:
```bash
cd SyncNext
pip install -r requirements.txt
```

2. Run the application:
```bash
python main.py
```

## Migration from Old Config

If you have an existing `local_config.py` and `status.json`, run the migration script:

```bash
# Search common locations automatically
python migrate.py

# Or specify paths manually
python migrate.py --config /path/to/local_config.py --status /path/to/status.json

# Or search parent directory (for backward compatibility)
python migrate.py --search-parent
```

This will import your existing configuration and status into the SQLite database.

## Configuration

1. Launch the application
2. Click "Settings" button
3. Configure:
   - **ERPNext Tab**: API Key, Secret, URL, Version
   - **Devices Tab**: Add/edit devices (IP, ID, Name, GPS coordinates)
   - **Sync Tab**: Sync frequency, auto-sync toggle
   - **Advanced Tab**: Log directory, allowed exceptions

## Usage

- **Main Window**: View employees, attendance status, and sync status
- **System Tray**: Right-click for menu (Show/Hide, Sync Now, Auto Sync, Settings, Quit)
- **Auto Sync**: Toggle auto-sync from main window or system tray
- **Manual Sync**: Click "Sync Now" button or use system tray menu

## Autostart

### Linux (systemd)

The application can be configured to start automatically using systemd user services. This is handled through the Settings window (future feature) or manually:

```bash
systemctl --user enable syncnext.service
systemctl --user start syncnext.service
```

### Windows

Autostart is configured via Task Scheduler (future feature in Settings).

## Database

The SQLite database is stored at:
- **Windows**: `%APPDATA%\SyncNext\syncnext.db` (typically `C:\Users\Username\AppData\Roaming\SyncNext\syncnext.db`)
- **Linux/Mac**: `~/.syncnext/syncnext.db` (typically `/home/username/.syncnext/syncnext.db`)

Tables:
- `config`: Application configuration
- `devices`: Device configurations
- `employees`: Employee data from devices
- `attendance_logs`: Synced attendance records
- `sync_status`: Sync tracking per device

## Color Palette

Primary color: `#186f74` (teal)
- Consistent styling throughout the application
- Modern, professional appearance

## Requirements

- Python 3.8+
- PyQt6
- pyzk (ZKT device library)
- requests (ERPNext API)

## License

See LICENSE file for details.
