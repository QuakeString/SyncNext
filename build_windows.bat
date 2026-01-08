@echo off
REM Build script for SyncNext binary on Windows 11
REM This script creates a standalone executable using PyInstaller

echo Building SyncNext binary for Windows 11...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if PyInstaller is installed
python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
)

REM Install/upgrade required packages
echo Installing/upgrading required packages...
pip install --upgrade PyQt6 pyzk requests matplotlib openpyxl Pillow cairosvg

REM Clean previous builds
echo Cleaning previous builds...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__
for /d /r . %%d in (__pycache__) do @if exist "%%d" rmdir /s /q "%%d"

REM Convert SVG icon to ICO format if needed
if not exist "resources\icons\SynNext.ico" (
    echo Converting SVG icon to ICO format...
    python convert_icon_to_ico.py
    if errorlevel 1 (
        echo WARNING: Failed to convert icon. The executable may not have a custom icon.
    ) else (
        echo Icon converted successfully.
    )
)

REM Build the binary using the spec file
echo Building binary with PyInstaller...
pyinstaller SyncNext_windows.spec

if errorlevel 1 (
    echo ERROR: Build failed!
    pause
    exit /b 1
)

echo.
echo ========================================
echo Build complete!
echo ========================================
echo Binary is in: dist\SyncNext.exe
echo.
echo You can now distribute the entire 'dist' folder or just SyncNext.exe
echo (Note: SyncNext.exe may require some DLL files from dist folder)
echo.
pause
