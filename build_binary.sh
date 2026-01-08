#!/bin/bash
# Build script for SyncNext binary on Arch Linux

set -e

echo "Building SyncNext binary for Arch Linux 64-bit..."

# Check if PyInstaller is installed
if ! command -v pyinstaller &> /dev/null; then
    echo "PyInstaller not found. Installing..."
    pip install pyinstaller
fi

# Install icon conversion dependencies if needed
if ! python -c "import PIL, cairosvg" 2>/dev/null; then
    echo "Installing icon conversion dependencies..."
    pip install Pillow cairosvg
fi

# Convert SVG icon to PNG format if needed
if [ ! -f "resources/icons/SynNext.png" ]; then
    echo "Converting SVG icon to PNG format..."
    python convert_icon_to_png.py
    if [ $? -ne 0 ]; then
        echo "WARNING: Failed to convert icon. Using SVG directly."
        ICON_FILE="resources/icons/SynNext.svg"
    else
        ICON_FILE="resources/icons/SynNext.png"
    fi
else
    ICON_FILE="resources/icons/SynNext.png"
fi

# Clean previous builds
echo "Cleaning previous builds..."
rm -rf build/ dist/ *.spec

# Build the binary
echo "Building binary..."
pyinstaller \
    --name=SyncNext \
    --onefile \
    --windowed \
    --icon="$ICON_FILE" \
    --add-data="resources:resources" \
    --hidden-import=PyQt6.QtCore \
    --hidden-import=PyQt6.QtGui \
    --hidden-import=PyQt6.QtWidgets \
    --hidden-import=app.core.database \
    --hidden-import=app.core.device_manager \
    --hidden-import=app.core.erpnext_client \
    --hidden-import=app.core.health_monitor \
    --hidden-import=app.core.sync_service \
    --hidden-import=app.ui.main_window \
    --hidden-import=app.ui.sidebar \
    --hidden-import=app.ui.cards \
    --hidden-import=app.ui.settings_widget \
    --hidden-import=app.ui.system_tray \
    --hidden-import=app.ui.styles \
    --hidden-import=app.services.autostart \
    --hidden-import=app.services.background_service \
    --collect-all=PyQt6 \
    main.py

echo ""
echo "Build complete! Binary is in dist/SyncNext"
echo "You can run it with: ./dist/SyncNext"
