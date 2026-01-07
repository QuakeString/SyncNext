# Building SyncNext for Arch Linux

## Why is the binary so large (~264MB)?

The binary size is large because PyInstaller bundles:
1. **Python interpreter** (~20-30MB)
2. **PyQt6 framework** (~150-200MB) - includes entire Qt6 libraries
3. **Qt plugins and resources** (~30-50MB)
4. **Python standard library** (~20-30MB)
5. **Application code and dependencies** (~10-20MB)

**PyQt6 is particularly large** because it includes the entire Qt6 framework, which is a full-featured GUI framework. This is normal for PyQt6 applications.

## Option 1: Standalone Binary (PyInstaller)

This creates a single executable file that includes everything.

### Prerequisites
```bash
pip install pyinstaller
```

### Standard Build (Full Size)
```bash
./build_binary.sh
```

Or manually:
```bash
pyinstaller SyncNext.spec
```

### Optimized Build (Smaller Size)
```bash
pyinstaller SyncNext_optimized.spec
```

This excludes unused Qt modules and can reduce size by 20-30MB, but may break if you use excluded features.

### Run
```bash
./dist/SyncNext
```

## Option 2: Arch Linux Package (PKGBUILD)

This creates a native Arch package that can be installed with `pacman`. The installed package will be smaller because it uses system libraries.

### Build Package
```bash
# Create source tarball
cd ..
tar -czf syncnext-0.1.2.tar.gz SyncNext/
mv syncnext-0.1.2.tar.gz SyncNext/

# Build package
cd SyncNext
makepkg -s

# Install
sudo pacman -U syncnext-0.1.2-1-x86_64.pkg.tar.zst
```

### Install Dependencies
The package will automatically install:
- python
- python-pyqt6
- python-pyzk
- python-requests

## Option 3: Python Package (pip)

### Install
```bash
pip install -e .
```

### Run
```bash
syncnext-gui
```

## Size Comparison

- **Standalone binary**: ~264MB (everything bundled)
- **Arch package**: ~5-10MB (uses system libraries)
- **Python package**: ~5-10MB (uses system libraries)

## Notes

- The standalone binary is portable and doesn't require Python to be installed
- The Arch package integrates with the system package manager and is much smaller
- The Python package is good for development
- For distribution, consider using the Arch package format for smaller size
