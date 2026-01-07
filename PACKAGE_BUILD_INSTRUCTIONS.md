# Building Arch Linux Package for SyncNext

## Prerequisites

Install required dependencies:

```bash
# System packages
sudo pacman -S python python-pyqt6 python-requests python-build python-installer python-wheel

# pyzk is not in official repos, install via pip
pip install pyzk
```

## Build Steps

1. **Ensure source tarball exists:**
   ```bash
   cd SyncNext
   ls syncnext-0.1.2.tar.gz  # Should exist
   ```

2. **Build the package:**
   ```bash
   # Clean previous builds
   rm -rf pkg src *.pkg.tar.zst *.pkg.tar.xz
   
   # Build (skip dependency checks since pyzk needs pip)
   makepkg -s --skipinteg --nodeps
   ```

3. **Install the package:**
   ```bash
   sudo pacman -U syncnext-0.1.2-1-x86_64.pkg.tar.zst
   ```

## After Installation

- Run from terminal: `syncnext-gui`
- Or find "SyncNext" in your Applications menu
- The package will be ~5-10MB (much smaller than standalone binary!)

## Troubleshooting

If `makepkg` fails with dependency errors:
- Install missing packages manually first
- Use `--nodeps` flag to skip dependency checks
- pyzk must be installed via pip (not available in official repos)
