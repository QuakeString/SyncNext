# Database Location in Production

## SQLite Database File Location

The SyncNext application stores its SQLite database file in a location that depends on the operating system:

### Windows 11/10
**Location**: `%APPDATA%\SyncNext\syncnext.db`

**Full Path Example**: 
```
C:\Users\YourUsername\AppData\Roaming\SyncNext\syncnext.db
```

**Why this location?**
- `AppData\Roaming` is the standard Windows location for user application data
- Data persists across application updates
- Automatically included in Windows user profile backups
- Accessible to the user for backup/restore operations

### Linux
**Location**: `~/.syncnext/syncnext.db`

**Full Path Example**:
```
/home/username/.syncnext/syncnext.db
```

### macOS
**Location**: `~/.syncnext/syncnext.db`

**Full Path Example**:
```
/Users/username/.syncnext/syncnext.db
```

## Database Contents

The database file (`syncnext.db`) contains:

1. **Configuration** (`config` table)
   - ERPNext API credentials
   - Sync settings
   - UI preferences
   - Window geometry

2. **Devices** (`devices` table)
   - Device configurations (IP, port, name, etc.)

3. **Employees** (`employees` table)
   - Employee data from biometric devices
   - Sync enabled/disabled status
   - Last seen timestamps

4. **Attendance Logs** (`attendance_logs` table)
   - All attendance records fetched from devices
   - Timestamps, punch types, sync status

5. **Sync Status** (`sync_status` table)
   - Last pull/push timestamps per device
   - Error counts and status

## Backup Recommendations

### For Production Use:

1. **Regular Backups**
   - Backup the entire database file regularly
   - SQLite databases can be safely copied while the application is running (with WAL mode)

2. **Backup Location**
   - Store backups in a separate location (external drive, network share, cloud storage)
   - Keep multiple backup versions (daily, weekly, monthly)

3. **Backup Script Example (Windows)**
   ```batch
   @echo off
   set SOURCE=%APPDATA%\SyncNext\syncnext.db
   set DEST=D:\Backups\SyncNext\syncnext_%date:~-4,4%%date:~-7,2%%date:~-10,2%.db
   copy "%SOURCE%" "%DEST%"
   ```

4. **Backup Script Example (Linux/Mac)**
   ```bash
   #!/bin/bash
   SOURCE="$HOME/.syncnext/syncnext.db"
   DEST="/backup/syncnext/syncnext_$(date +%Y%m%d).db"
   cp "$SOURCE" "$DEST"
   ```

## Database File Size

- **Initial size**: ~50-100 KB
- **Growth**: Depends on:
  - Number of employees
  - Number of attendance records
  - Retention period

**Typical sizes**:
- Small deployment (10 employees, 1 month): ~1-5 MB
- Medium deployment (100 employees, 6 months): ~50-200 MB
- Large deployment (1000+ employees, 1 year): ~500 MB - 2 GB

## Migration

If you need to move the database to a different location:

1. **Stop the application**
2. **Copy the database file** to the new location
3. **Update the code** to use the new path (modify `main.py`)
4. **Restart the application**

## Database File Permissions

- **Windows**: The database file inherits permissions from the `AppData\Roaming` folder
- **Linux/Mac**: The `.syncnext` directory is created with user permissions (700)

## WAL Mode

The database uses WAL (Write-Ahead Logging) mode for better concurrency:
- Main database file: `syncnext.db`
- WAL file: `syncnext.db-wal` (temporary, can be ignored in backups)
- SHM file: `syncnext.db-shm` (temporary, can be ignored in backups)

When backing up, you only need to copy `syncnext.db`. The WAL and SHM files are automatically managed by SQLite.
