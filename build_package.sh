#!/bin/bash
# Build script for Arch Linux package

set -e

echo "Building Arch Linux package for SyncNext..."

# Clean previous builds
rm -rf pkg src *.pkg.tar.zst *.pkg.tar.xz

# Build package (skip dependency checks for now)
# Note: You may need to install dependencies manually:
#   sudo pacman -S python python-pyqt6 python-requests python-build python-installer python-wheel
#   pip install pyzk  # pyzk is not in official repos

makepkg -s --skipinteg --nodeps

echo ""
echo "Package built! Install with:"
echo "  sudo pacman -U syncnext-0.1.2-1-x86_64.pkg.tar.zst"
echo ""
echo "Note: Make sure dependencies are installed:"
echo "  sudo pacman -S python python-pyqt6 python-requests"
echo "  pip install pyzk"
