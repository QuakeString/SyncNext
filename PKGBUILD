# Maintainer: INVENIA SYSTEMS <info@inveniasystems.com>
pkgname=syncnext
pkgver=0.1.2
pkgrel=1
pkgdesc="Biometric Attendance Sync Tool with PyQt6 GUI"
arch=('x86_64')
url="https://inveniasystems.com/"
license=('custom')
depends=(
    'python'
    'python-pyqt6'
    'python-requests'
    'python-pip'  # For pyzk which may not be in repos
)
makedepends=(
    'python-setuptools'
    'python-build'
    'python-installer'
    'python-wheel'
)
source=("$pkgname-$pkgver.tar.gz")
sha256sums=('SKIP')

build() {
    cd "$srcdir/$pkgname-$pkgver"
    python -m build --wheel --no-isolation
}

package() {
    cd "$srcdir/$pkgname-$pkgver"
    
    # Install Python package using pip
    python -m installer --destdir="$pkgdir" dist/*.whl
    
    # Install pyzk if not available as system package (it's usually from pip)
    # This will be installed to the package's site-packages
    python -m pip install --root="$pkgdir" --prefix=/usr --no-deps pyzk || true
    
    # Install desktop file
    if [ -f "syncnext.desktop" ]; then
        install -Dm644 "syncnext.desktop" \
            "$pkgdir/usr/share/applications/syncnext.desktop"
    fi
    
    # Install icon
    if [ -f "resources/icons/SynNext.svg" ]; then
        install -Dm644 "resources/icons/SynNext.svg" \
            "$pkgdir/usr/share/pixmaps/syncnext.svg"
    fi
    
    # Install systemd user service (optional)
    if [ -f "syncnext.service" ]; then
        install -Dm644 "syncnext.service" \
            "$pkgdir/usr/lib/systemd/user/syncnext.service"
    fi
    
    # Install license if exists
    if [ -f "LICENSE" ]; then
        install -Dm644 "LICENSE" \
            "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
    elif [ -f "../LICENSE" ]; then
        install -Dm644 "../LICENSE" \
            "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
    fi
}
