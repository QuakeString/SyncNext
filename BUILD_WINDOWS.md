# Building SyncNext for Windows 11

This guide explains how to build a standalone Windows executable for SyncNext.

## Prerequisites

1. **Python 3.8 or higher** - Download from [python.org](https://www.python.org/downloads/)
2. **Windows 11** (or Windows 10)
3. **pip** (comes with Python)

## Setup Instructions

### 1. Install Python Dependencies

Open Command Prompt or PowerShell in the `SyncNext` directory and run:

```bash
pip install -r requirements.txt
pip install pyinstaller
```

### 2. Convert Icon (Optional but Recommended)

The application uses an SVG icon, but Windows executables work better with `.ico` format.

**Option A: Online Converter**
- Go to [convertio.co/svg-ico](https://convertio.co/svg-ico/) or similar
- Upload `resources/icons/SynNext.svg`
- Download as `SynNext.ico`
- Place it in `resources/icons/SynNext.ico`

**Option B: Using ImageMagick (if installed)**
```bash
magick convert resources/icons/SynNext.svg -define icon:auto-resize=256,128,64,48,32,16 resources/icons/SynNext.ico
```

**Option C: Using PIL/Pillow (Python)**
```python
from PIL import Image
img = Image.open('resources/icons/SynNext.svg')
img.save('resources/icons/SynNext.ico', format='ICO', sizes=[(256,256), (128,128), (64,64), (48,48), (32,32), (16,16)])
```

### 3. Build the Executable

**Option A: Using the Batch Script (Recommended)**
```bash
build_windows.bat
```

**Option B: Using PyInstaller Directly**
```bash
pyinstaller SyncNext_windows.spec
```

### 4. Output Location

After building, the executable will be in:
```
dist/SyncNext.exe
```

## Distribution

### Single File Distribution
The `SyncNext.exe` file in the `dist` folder is a standalone executable. However, you may need to distribute the entire `dist` folder if there are DLL dependencies.

### Testing
1. Navigate to the `dist` folder
2. Double-click `SyncNext.exe` to run
3. Test all features to ensure everything works

### Creating an Installer (Optional)

You can use tools like:
- **Inno Setup** - Free installer creator
- **NSIS** - Nullsoft Scriptable Install System
- **WiX Toolset** - Microsoft's installer framework

## Troubleshooting

### "Module not found" errors
- Make sure all dependencies are installed: `pip install -r requirements.txt`
- Check that all modules are listed in `hiddenimports` in the spec file

### Large executable size
- This is normal for PyQt6 applications (usually 50-100MB)
- PyInstaller bundles Python, PyQt6, and all dependencies

### Antivirus warnings
- Some antivirus software may flag PyInstaller executables as suspicious
- This is a false positive - you can add an exception or sign the executable

### Missing DLL errors
- Make sure Visual C++ Redistributable is installed
- Download from: https://aka.ms/vs/17/release/vc_redist.x64.exe

### Icon not showing
- Make sure `SynNext.ico` exists in `resources/icons/`
- The icon should have multiple sizes (16x16, 32x32, 48x48, 256x256)

## Build Options

You can modify `SyncNext_windows.spec` to customize the build:

- **`console=False`** - No console window (GUI only)
- **`upx=True`** - Enable UPX compression (requires UPX installed)
- **`onefile=True`** - Create single file executable (already enabled)

## Notes

- The first build may take 5-10 minutes
- Subsequent builds are faster due to caching
- The executable is platform-specific (Windows only)
- For Linux/Mac builds, use the respective build scripts
