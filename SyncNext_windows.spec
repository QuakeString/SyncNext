# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for Windows 11 build

from PyInstaller.utils.hooks import collect_all
import os

# Collect all data files
datas = [
    ('resources', 'resources'),
]

binaries = []
hiddenimports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'PyQt6.QtSvg',  # For SVG icon support
    'app.core.database',
    'app.core.device_manager',
    'app.core.erpnext_client',
    'app.core.health_monitor',
    'app.core.sync_service',
    'app.ui.main_window',
    'app.ui.sidebar',
    'app.ui.cards',
    'app.ui.settings_widget',
    'app.ui.system_tray',
    'app.ui.styles',
    'app.services.autostart',
    'app.services.background_service',
    'matplotlib',
    'matplotlib.backends.backend_qt5agg',
    'openpyxl',
    'zk',  # pyzk library
    'unittest',  # Required by matplotlib/pyparsing
    'pyparsing',  # Required by matplotlib
]

# Collect PyQt6 dependencies
tmp_ret = collect_all('PyQt6')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

# Collect matplotlib dependencies
try:
    tmp_ret = collect_all('matplotlib')
    datas += tmp_ret[0]
    binaries += tmp_ret[1]
    hiddenimports += tmp_ret[2]
except:
    pass

# Collect openpyxl dependencies
try:
    tmp_ret = collect_all('openpyxl')
    datas += tmp_ret[0]
    binaries += tmp_ret[1]
    hiddenimports += tmp_ret[2]
except:
    pass

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter',  # Exclude tkinter (not needed)
        'pytest',  # Exclude testing frameworks
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

# Determine icon path - use ICO if available, otherwise None (PyInstaller will use default)
icon_path = None
if os.path.exists('resources/icons/SynNext.ico'):
    icon_path = 'resources/icons/SynNext.ico'
else:
    print("WARNING: SynNext.ico not found. Executable will use default icon.")

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='SyncNext',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,  # Enable UPX compression (if available)
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window (GUI app)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_path,  # Will be None if ICO file doesn't exist, PyInstaller handles this gracefully
    version_file=None,
)
