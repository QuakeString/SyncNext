"""
System tray icon and menu for SyncNext application.
"""
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon, QAction
from PyQt6.QtCore import QObject, pyqtSignal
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
        self._setup_menu()
        self._setup_icon()
    
    def _get_icon_path(self) -> str:
        """Get path to application icon."""
        # Get SyncNext directory (parent of app directory)
        syncnext_dir = Path(__file__).parent.parent.parent
        icon_paths = [
            syncnext_dir / "resources" / "icons" / "SynNext.svg",  # Primary: SyncNext/resources/icons/
            Path.cwd() / "resources" / "icons" / "SynNext.svg",  # Fallback: current directory
        ]
        
        for path in icon_paths:
            if path.exists():
                return str(path)
        
        return None
    
    def _setup_icon(self):
        """Setup system tray icon."""
        icon_path = self._get_icon_path()
        if icon_path:
            icon = QIcon(icon_path)
            self.tray_icon.setIcon(icon)
        else:
            # Fallback to default icon if not found
            self.tray_icon.setIcon(QIcon())
        
        self.tray_icon.setToolTip("SyncNext - Biometric Attendance Sync")
        self.tray_icon.activated.connect(self._on_tray_activated)
        self.tray_icon.setContextMenu(self.menu)
    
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
