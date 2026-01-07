"""
System tray icon and menu for SyncNext application.
"""
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtCore import QObject, pyqtSignal, Qt, QSize
import os
from pathlib import Path


class SystemTray(QObject):
    """System tray icon with menu."""
    
    # Signals
    show_window = pyqtSignal()
    hide_window = pyqtSignal()
    sync_now = pyqtSignal()
    toggle_auto_sync = pyqtSignal()
    show_settings = pyqtSignal()
    quit_app = pyqtSignal()
    
    def __init__(self, parent=None):
        """
        Initialize system tray.
        
        Args:
            parent: Parent widget
        """
        super().__init__(parent)
        self.tray_icon = QSystemTrayIcon(parent)
        self.menu = QMenu()
        self.auto_sync_action = None
        self._auto_sync_enabled = False
        self._current_theme = 'light'  # Track current theme
        self._setup_menu()
        self._setup_icon()
    
    def _get_icon_path(self) -> str:
        """Get path to monochrome application icon."""
        # Get SyncNext directory (parent of app directory)
        syncnext_dir = Path(__file__).parent.parent.parent
        icon_paths = [
            syncnext_dir / "resources" / "icons" / "SynNext_monochrome.svg",  # Primary: SyncNext/resources/icons/
            Path.cwd() / "resources" / "icons" / "SynNext_monochrome.svg",  # Fallback: current directory
        ]
        
        for path in icon_paths:
            if path.exists():
                return str(path)
        
        return None
    
    def _is_dark_mode(self) -> bool:
        """Check if dark mode is currently active."""
        try:
            from ..core.database import Database
            from .styles import detect_system_theme
            import os
            
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    system_theme = detect_system_theme()
                    return (system_theme == 'dark')
                elif theme_mode == 'dark':
                    return True
            return False
        except Exception:
            # Fallback to system theme detection
            try:
                from .styles import detect_system_theme
                return (detect_system_theme() == 'dark')
            except Exception:
                return False
    
    def _create_inverted_icon(self, icon_path: str) -> QIcon:
        """Create an inverted version of the icon for dark mode."""
        # Use QSvgRenderer for SVG files
        renderer = QSvgRenderer(icon_path)
        if not renderer.isValid():
            # Fallback to QIcon if SVG renderer fails
            return QIcon(icon_path)
        
        # Render SVG to pixmap at a reasonable size (system tray icons are typically 16-24px)
        size = QSize(24, 24)
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        
        # Create inverted pixmap
        inverted_pixmap = QPixmap(size)
        inverted_pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(inverted_pixmap)
        # Draw original
        painter.drawPixmap(0, 0, pixmap)
        # Invert colors using difference blend mode
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Difference)
        painter.fillRect(pixmap.rect(), Qt.GlobalColor.white)
        painter.end()
        
        return QIcon(inverted_pixmap)
    
    def _setup_icon(self):
        """Setup system tray icon with theme-aware coloring."""
        icon_path = self._get_icon_path()
        if icon_path:
            # Check if dark mode is active
            is_dark = self._is_dark_mode()
            self._current_theme = 'dark' if is_dark else 'light'
            
            if is_dark:
                # Invert colors for dark mode
                icon = self._create_inverted_icon(icon_path)
            else:
                # Use normal icon for light mode
                icon = QIcon(icon_path)
            
            self.tray_icon.setIcon(icon)
        else:
            # Fallback to default icon if not found
            self.tray_icon.setIcon(QIcon())
        
        self.tray_icon.setToolTip("SyncNext - Biometric Attendance Sync")
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.setContextMenu(self.menu)
    
    def update_icon_for_theme(self):
        """Update icon when theme changes."""
        self._setup_icon()
    
    def _setup_menu(self):
        """Setup context menu."""
        # Show/Hide Window
        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self.show_window.emit)
        self.menu.addAction(show_action)
        
        hide_action = QAction("Hide Window", self)
        hide_action.triggered.connect(self.hide_window.emit)
        self.menu.addAction(hide_action)
        
        self.menu.addSeparator()
        
        # Sync Now
        sync_action = QAction("Sync Now", self)
        sync_action.triggered.connect(self.sync_now.emit)
        self.menu.addAction(sync_action)
        
        # Auto Sync Toggle
        self.auto_sync_action = QAction("Auto Sync: Off", self)
        self.auto_sync_action.triggered.connect(self._toggle_auto_sync)
        self.menu.addAction(self.auto_sync_action)
        
        self.menu.addSeparator()
        
        # Settings
        settings_action = QAction("Settings", self)
        settings_action.triggered.connect(self.show_settings.emit)
        self.menu.addAction(settings_action)
        
        self.menu.addSeparator()
        
        # Quit
        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_app.emit)
        self.menu.addAction(quit_action)
    
    def _toggle_auto_sync(self):
        """Toggle auto sync and update menu."""
        self._auto_sync_enabled = not self._auto_sync_enabled
        self.update_auto_sync_label()
        self.toggle_auto_sync.emit()
    
    def _on_tray_activated(self, reason):
        """Handle tray icon activation."""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window.emit()
    
    def set_auto_sync(self, enabled: bool):
        """Set auto sync state."""
        self._auto_sync_enabled = enabled
        self.update_auto_sync_label()
    
    def update_auto_sync_label(self):
        """Update auto sync menu label."""
        if self.auto_sync_action:
            status = "On" if self._auto_sync_enabled else "Off"
            self.auto_sync_action.setText(f"Auto Sync: {status}")
    
    def show(self):
        """Show system tray icon."""
        self.tray_icon.show()
    
    def hide(self):
        """Hide system tray icon."""
        self.tray_icon.hide()
    
    def set_icon(self, icon_path: str):
        """Set custom icon from path."""
        if os.path.exists(icon_path):
            icon = QIcon(icon_path)
            self.tray_icon.setIcon(icon)
    
    def show_message(self, title: str, message: str, 
                    icon: QSystemTrayIcon.MessageIcon = QSystemTrayIcon.MessageIcon.Information,
                    duration: int = 3000):
        """Show notification message."""
        self.tray_icon.showMessage(title, message, icon, duration)
    
    def is_system_tray_available(self) -> bool:
        """Check if system tray is available."""
        return QSystemTrayIcon.isSystemTrayAvailable()
