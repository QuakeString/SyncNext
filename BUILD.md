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

## Option 2: Arch Linux Package (PKGBUILD) - RECOMMENDED

This creates a native Arch package that can be installed with `pacman`. The installed package will be **much smaller** (~5-10MB) because it uses system libraries.

### Install Dependencies First

```bash
# Install system packages
sudo pacman -S python python-pyqt6 python-requests python-build python-installer python-wheel

# Install pyzk (not in official repos, use pip)
pip install pyzk
```

### Build Package

```bash
# Make sure source tarball exists
cd SyncNext
ls syncnext-0.1.2.tar.gz  # Should exist

# Build package
./build_package.sh

# Or manually:
makepkg -s --skipinteg --nodeps
```

### Install Package

```bash
sudo pacman -U syncnext-0.1.2-1-x86_64.pkg.tar.zst
```

### After Installation

The package will install:
- `syncnext-gui` command (run from terminal)
- Desktop entry in Applications menu
- Icon in `/usr/share/pixmaps/syncnext.svg`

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
- **Arch package**: ~5-10MB (uses system libraries) ⭐ **BEST CHOICE**
- **Python package**: ~5-10MB (uses system libraries)

## Notes

- The standalone binary is portable and doesn't require Python to be installed
- The Arch package integrates with the system package manager and is **much smaller**
- The Python package is good for development
- **For distribution on Arch Linux, use the PKGBUILD approach** - it's the smallest and best integrated
