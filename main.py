"""
SyncNext - Main application entry point.
Biometric Attendance Sync Tool with PyQt6 GUI.
"""
import sys
import os
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon, QStyleFactory
from PyQt6.QtCore import Qt, QCoreApplication
from PyQt6.QtGui import QIcon
from pathlib import Path
import os

# Add app directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import Database
from app.core.erpnext_client import ERPNextClient
from app.core.health_monitor import HealthMonitor
from app.core.sync_service import SyncService
from app.ui.main_window import MainWindow
from app.ui.system_tray import SystemTray
from app.ui.styles import apply_stylesheet
from app.services.background_service import BackgroundSyncService


# Setup logging - use absolute path relative to SyncNext directory
_log_dir = Path(__file__).parent
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler(_log_dir / 'syncnext.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def check_single_instance():
    """
    Check if another instance of the application is already running.
    Uses a lock file approach that works cross-platform.
    Returns True if this is the first instance, False if another instance exists.
    """
    import atexit
    import fcntl  # For Unix
    
    # Determine lock file path based on OS
    if sys.platform == 'win32':
        # Windows: Use AppData\Local\Temp
        lock_dir = os.getenv('TEMP', os.getenv('TMP', os.path.expanduser('~')))
        lock_file_path = os.path.join(lock_dir, 'SyncNext.lock')
    else:
        # Linux/Mac: Use ~/.syncnext
        lock_dir = os.path.expanduser('~/.syncnext')
        os.makedirs(lock_dir, exist_ok=True)
        lock_file_path = os.path.join(lock_dir, 'SyncNext.lock')
    
    # Check if lock file exists and if the process is still running
    if os.path.exists(lock_file_path):
        try:
            with open(lock_file_path, 'r') as f:
                old_pid = f.read().strip()
                if old_pid:
                    # Check if process with that PID is still running
                    if sys.platform == 'win32':
                        # Windows: Use tasklist or check if process exists
                        import subprocess
                        try:
                            result = subprocess.run(
                                ['tasklist', '/FI', f'PID eq {old_pid}'],
                                capture_output=True,
                                text=True,
                                timeout=2
                            )
                            if old_pid in result.stdout:
                                # Process is still running
                                return False
                        except:
                            # If we can't check, assume process is dead
                            pass
                    else:
                        # Unix: Use kill -0 to check if process exists
                        try:
                            os.kill(int(old_pid), 0)
                            # Process is still running
                            return False
                        except (OSError, ValueError):
                            # Process doesn't exist (PID invalid or process dead)
                            pass
        except Exception:
            # Error reading lock file - assume it's stale
            pass
    
    # Try to create and lock the file
    try:
        if sys.platform == 'win32':
            # Windows: Open file in exclusive mode
            # On Windows, we'll use a simpler approach - just try to open exclusively
            try:
                lock_file = open(lock_file_path, 'x')  # 'x' mode fails if file exists
            except FileExistsError:
                # File exists - another instance might be running
                # Try to read and check PID
                try:
                    with open(lock_file_path, 'r') as f:
                        old_pid = f.read().strip()
                        if old_pid:
                            import subprocess
                            try:
                                result = subprocess.run(
                                    ['tasklist', '/FI', f'PID eq {old_pid}'],
                                    capture_output=True,
                                    text=True,
                                    timeout=2
                                )
                                if old_pid in result.stdout:
                                    return False
                            except:
                                pass
                    # PID not running or can't check - remove stale lock file
                    os.remove(lock_file_path)
                    lock_file = open(lock_file_path, 'w')
                except:
                    return False
        else:
            # Unix: Use fcntl for file locking
            lock_file = open(lock_file_path, 'w')
            try:
                # Try to acquire exclusive non-blocking lock
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except (IOError, OSError):
                # File is locked by another instance
                lock_file.close()
                return False
        
        # Write current PID to lock file
        lock_file.write(str(os.getpid()))
        lock_file.flush()
        
        # Register cleanup function to remove lock file on exit
        def cleanup_lock():
            try:
                if sys.platform != 'win32':
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
                lock_file.close()
                if os.path.exists(lock_file_path):
                    os.remove(lock_file_path)
            except:
                pass
        
        atexit.register(cleanup_lock)
        
        # Successfully acquired lock - we're the first instance
        return True
        
    except Exception as e:
        # Error checking - log but assume we're first instance
        logger.warning(f"Could not check for existing instance: {e}")
        return True


class SyncNextApp:
    """Main application class."""
    
    def __init__(self):
        """Initialize application."""
        # Check environment before creating QApplication
        self._kde_environment = self._is_kde_environment()
        self._windows_environment = self._is_windows()
        
        # Configure Qt plugin paths before creating QApplication (for KDE)
        if self._kde_environment:
            self._configure_qt_plugins()
        
        # Apply zoom level before creating QApplication (requires env var set early)
        self._apply_zoom_level_early()
        
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)  # Don't quit when window is closed
        
        # Set application properties
        self.app.setApplicationName("SyncNext")
        self.app.setOrganizationName("SyncNext")
        
        # Set Qt style based on environment
        self._set_qt_style()
        
        # Set application icon
        self._set_application_icon()
        
        # Initialize database
        # Use appropriate location based on OS:
        # - Windows: %APPDATA%\SyncNext\syncnext.db (C:\Users\Username\AppData\Roaming\SyncNext\syncnext.db)
        # - Linux/Mac: ~/.syncnext/syncnext.db
        if self._windows_environment:
            # Windows: Use AppData\Roaming for user data
            appdata = os.getenv('APPDATA')
            if appdata:
                db_path = os.path.join(appdata, "SyncNext", "syncnext.db")
            else:
                # Fallback to home directory if APPDATA not available
                db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
        else:
            # Linux/Mac: Use hidden directory in home folder
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
        
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db = Database(db_path)
        
        # Initialize components
        self.erpnext_client = None
        self.health_monitor = HealthMonitor()
        self.sync_service = SyncService(self.db)
        self.background_service = BackgroundSyncService(self.db)
        
        # Initialize UI
        self.main_window = None
        self.system_tray = None
        
        # Setup UI
        self._setup_ui()
        self._setup_connections()
        self._load_configuration()
    
    def _get_icon_path(self) -> str:
        """Get path to application icon."""
        # Use SyncNext directory (where main.py is located)
        syncnext_dir = Path(__file__).parent
        icon_paths = [
            syncnext_dir / "resources" / "icons" / "SynNext.svg",  # Primary: SyncNext/resources/icons/
            Path.cwd() / "resources" / "icons" / "SynNext.svg",  # Fallback: current directory
        ]
        
        for path in icon_paths:
            if path.exists():
                return str(path)
        
        return None
    
    @staticmethod
    def _is_kde_environment() -> bool:
        """Check if running in KDE desktop environment."""
        if sys.platform == 'win32':
            return False
        
        kde_indicators = [
            os.environ.get('XDG_CURRENT_DESKTOP', '').lower(),
            os.environ.get('DESKTOP_SESSION', '').lower(),
            os.environ.get('KDE_FULL_SESSION', ''),
        ]
        
        kde_keywords = ['kde', 'plasma']
        for indicator in kde_indicators:
            if any(keyword in indicator for keyword in kde_keywords):
                return True
        
        # Also check if KDE config directory exists
        kde_config = os.path.expanduser('~/.config/kdeglobals')
        if os.path.exists(kde_config):
            return True
        
        return False
    
    @staticmethod
    def _is_windows() -> bool:
        """Check if running on Windows."""
        return sys.platform == 'win32'
    
    def _apply_zoom_level_early(self):
        """Apply zoom level before QApplication is created."""
        # Read zoom from config file directly (before DB is initialized)
        import sqlite3
        db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
        
        if os.path.exists(db_path):
            try:
                conn = sqlite3.connect(db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT value FROM config WHERE key = 'zoom_level'")
                row = cursor.fetchone()
                conn.close()
                
                if row:
                    zoom_level = int(row[0])
                    if zoom_level != 100:
                        scale_factor = zoom_level / 100.0
                        os.environ['QT_SCALE_FACTOR'] = str(scale_factor)
                        logger.info(f"UI scale factor set to {scale_factor}")
            except Exception as e:
                logger.warning(f"Could not read zoom level: {e}")
    
    def _configure_qt_plugins(self):
        """Configure Qt to find KDE style plugins when on KDE."""
        # Common paths where KDE Qt style plugins are installed
        plugin_paths = [
            '/usr/lib/qt6/plugins',
            '/usr/lib64/qt6/plugins',
            '/usr/local/lib/qt6/plugins',
            os.path.expanduser('~/.local/share/qt6/plugins'),
        ]
        
        # Add plugin paths to Qt so it can find KDE styles
        for path in plugin_paths:
            if os.path.exists(path):
                QCoreApplication.addLibraryPath(path)
                logger.info(f"Added Qt plugin path: {path}")
    
    def _set_qt_style(self):
        """Set Qt style based on environment.
        
        On KDE: Use system default style (respects user's KDE style and color scheme settings)
        On Windows: Use Windows native style (respects Windows theme and colors)
        On other systems: Use Fusion style as a modern fallback
        """
        if self._kde_environment:
            # On KDE, don't set any style - let Qt use the system default
            # This will automatically use the user's configured KDE style (Breeze, Darkly, etc.)
            # and respect their color scheme settings
            logger.info("Running on KDE - using system default Qt style and color scheme")
            logger.info("Application will respect KDE's application style and color scheme settings")
            return
        
        if self._windows_environment:
            # On Windows, use Windows native style
            # This will automatically use Windows theme and color scheme
            try:
                available_styles = QStyleFactory.keys()
                if 'Windows' in available_styles:
                    self.app.setStyle('Windows')
                    logger.info("Running on Windows - using Windows native style and color scheme")
                else:
                    logger.info("Windows style not available, using default Qt style")
            except Exception as e:
                logger.warning(f"Could not set Windows style: {e}")
            return
        
        # On other systems (Linux non-KDE, macOS, etc.), use Fusion as a modern fallback
        try:
            available_styles = QStyleFactory.keys()
            if 'Fusion' in available_styles:
                self.app.setStyle('Fusion')
                logger.info("Using Fusion style (non-KDE, non-Windows environment)")
            else:
                logger.info("Using default Qt style (non-KDE, non-Windows environment)")
        except Exception as e:
            logger.warning(f"Could not set Qt style: {e}")
    
    def _set_application_icon(self):
        """Set application icon."""
        icon_path = self._get_icon_path()
        if icon_path:
            icon = QIcon(icon_path)
            self.app.setWindowIcon(icon)
            logger.info(f"Application icon loaded from: {icon_path}")
        else:
            logger.warning("Application icon not found, using default")
    
    def _setup_ui(self):
        """Setup UI components."""
        # Check system tray availability
        if not QSystemTrayIcon.isSystemTrayAvailable():
            QMessageBox.critical(
                None,
                "System Tray",
                "System tray is not available on this system."
            )
            sys.exit(1)
        
        # Create system tray
        self.system_tray = SystemTray()
        self.system_tray.show()
        
        # Create main window
        self.main_window = MainWindow(self.db, self.health_monitor)
        self.main_window.show()
        
        # Set window icon
        icon_path = self._get_icon_path()
        if icon_path:
            self.main_window.setWindowIcon(QIcon(icon_path))
        
        # Only apply custom stylesheet on non-KDE, non-Windows systems
        # On KDE and Windows, let the system handle styling automatically
        if not self._kde_environment and not self._windows_environment:
            # Apply theme based on settings
            theme_mode = self.db.get_config('theme_mode', 'auto')
            if theme_mode == 'auto':
                from app.ui.styles import detect_system_theme
                system_theme = detect_system_theme()
                light_theme = self.db.get_config('light_theme', 'light')
                dark_theme = self.db.get_config('dark_theme', 'dark')
                theme = dark_theme if system_theme == 'dark' else light_theme
            elif theme_mode == 'dark':
                theme = self.db.get_config('dark_theme', 'dark')
            else:  # light
                theme = self.db.get_config('light_theme', 'light')
            
            # Only apply if not darkly (which is disabled)
            if theme != 'darkly':
                apply_stylesheet(self.app, theme=theme)
    
    def _setup_connections(self):
        """Setup signal connections."""
        # System tray signals
        self.system_tray.show_window.connect(self._show_main_window)
        self.system_tray.hide_window.connect(self._hide_main_window)
        self.system_tray.sync_now.connect(self._sync_now)
        self.system_tray.toggle_auto_sync.connect(self._toggle_auto_sync)
        self.system_tray.show_settings.connect(self._show_settings)
        self.system_tray.quit_app.connect(self._quit_application)
        
        # Main window signals
        self.main_window.sync_now_requested.connect(self._sync_now)
        
        # Settings signals
        if hasattr(self.main_window, 'settings_widget'):
            self.main_window.settings_widget.settings_saved.connect(self._on_settings_saved)
            self.main_window.settings_widget.appearance_changed.connect(self._on_appearance_changed)
        
        # Background service signals
        self.background_service.progress.connect(self._on_sync_progress)
        self.background_service.sync_completed.connect(self._on_sync_completed)
        self.background_service.sync_started.connect(self._on_sync_started)
        self.background_service.error_occurred.connect(self._on_sync_error)
        
        # Handle window close event
        self.main_window.closeEvent = self._on_main_window_close
    
    def _load_configuration(self):
        """Load configuration from database."""
        # Load and apply appearance settings
        self._apply_appearance_settings()
        
        # Load ERPNext configuration
        api_key = self.db.get_config('erpnext_api_key')
        api_secret = self.db.get_config('erpnext_api_secret')
        url = self.db.get_config('erpnext_url')
        version = int(self.db.get_config('erpnext_version', '15'))
        
        if api_key and api_secret and url:
            self.erpnext_client = ERPNextClient(api_key, api_secret, url, version)
            self.sync_service.set_erpnext_client(self.erpnext_client)
            self.background_service.set_erpnext_client(self.erpnext_client)
            self.health_monitor.set_erpnext_client(self.erpnext_client)
            
            # Pass real-time connections reference to health monitor
            # This allows health monitor to use existing connections instead of creating new ones
            self.background_service.set_health_monitor(self.health_monitor)
            
            # Trigger initial status check after client is set
            if hasattr(self, 'main_window') and hasattr(self.main_window, 'status_card'):
                # Use QTimer to avoid blocking
                from PyQt6.QtCore import QTimer
                QTimer.singleShot(200, self.main_window.status_card.refresh)
        
        # Load sync settings
        frequency = int(self.db.get_config('sync_frequency', '15'))
        auto_sync = self.db.get_config('auto_sync', 'true') == 'true'
        
        self.background_service.set_sync_frequency(frequency)
        self.background_service.set_auto_sync(auto_sync)
        self.main_window.set_auto_sync(auto_sync)
        self.system_tray.set_auto_sync(auto_sync)
        
        # Start background service if auto sync is enabled
        if auto_sync:
            self.background_service.start_service()
    
    def _apply_appearance_settings(self):
        """Apply appearance settings (theme). Zoom is applied early before QApplication."""
        theme_mode = self.db.get_config('theme_mode', 'auto')
        
        # Determine which theme to use
        if theme_mode == 'auto':
            # Detect system theme
            from app.ui.styles import detect_system_theme
            system_theme = detect_system_theme()
            light_theme = self.db.get_config('light_theme', 'light')
            dark_theme = self.db.get_config('dark_theme', 'dark')
            theme = dark_theme if system_theme == 'dark' else light_theme
        elif theme_mode == 'dark':
            theme = self.db.get_config('dark_theme', 'dark')
        else:  # light
            theme = self.db.get_config('light_theme', 'light')
        
        # Only apply if not darkly (which is disabled)
        if theme != 'darkly':
            # Apply theme - on KDE/Windows, apply_stylesheet will skip, but we still try
            # This allows theme to work when user explicitly chooses a mode
            apply_stylesheet(self.app, theme=theme)
            
            # Also apply to main window and its children if not on KDE/Windows
            # Only if main_window is already initialized
            if not self._kde_environment and not self._windows_environment:
                if hasattr(self, 'main_window') and self.main_window is not None:
                    apply_stylesheet(self.main_window, theme=theme)
            
            # Even on KDE/Windows, we need to update custom colors for cards and UI elements
            # Trigger theme update in main window if it exists
            if hasattr(self, 'main_window') and self.main_window is not None:
                # Apply stylesheet to main window (will skip on KDE/Windows, but needed for other systems)
                if not self._kde_environment and not self._windows_environment:
                    apply_stylesheet(self.main_window, theme=theme)
                
                # Always update custom colors (cards, content areas, sidebar) regardless of environment
                logger.info(f"Updating UI colors for theme '{theme}'")
                if hasattr(self.main_window, '_update_cards_colors'):
                    self.main_window._update_cards_colors()
                if hasattr(self.main_window, '_update_content_theme'):
                    self.main_window._update_content_theme()
                # Update sidebar brand card
                if hasattr(self.main_window, 'sidebar') and hasattr(self.main_window.sidebar, '_update_brand_card_style'):
                    self.main_window.sidebar._update_brand_card_style()
                
                # Update system tray icon for theme change
                if hasattr(self, 'system_tray') and hasattr(self.system_tray, 'update_icon_for_theme'):
                    self.system_tray.update_icon_for_theme()
            else:
                logger.warning("Main window not available for theme update")
    
    def _detect_system_dark_mode(self) -> bool:
        """Detect if system is using dark mode."""
        import os
        import sys
        
        # Check environment variables
        gtk_theme = os.environ.get('GTK_THEME', '').lower()
        if 'dark' in gtk_theme:
            return True
        
        # Check GNOME settings
        try:
            import subprocess
            result = subprocess.run(
                ['gsettings', 'get', 'org.gnome.desktop.interface', 'color-scheme'],
                capture_output=True,
                text=True,
                timeout=2
            )
            if 'dark' in result.stdout.lower():
                return True
        except:
            pass
        
        # Default to light
        return False
    
    def _show_main_window(self):
        """Show main window."""
        self.main_window.show()
        self.main_window.raise_()
        self.main_window.activateWindow()
    
    def _hide_main_window(self):
        """Hide main window."""
        self.main_window.hide()
    
    def _on_main_window_close(self, event):
        """Handle main window close event based on user preference."""
        # Save window geometry before closing
        if hasattr(self.main_window, '_save_window_geometry'):
            self.main_window._save_window_geometry()
        
        close_behavior = self.db.get_config('close_behavior', '')
        
        # First time - ask user preference
        if not close_behavior:
            self._show_first_time_close_dialog(event)
            return
        
        if close_behavior == 'quit':
            # Actually quit the application
            event.accept()
            self._quit_application_direct()
        elif close_behavior == 'ask':
            # Ask every time
            self._show_close_dialog(event)
        else:  # 'minimize' or default
            # Minimize to tray
            event.ignore()
            self.main_window.hide()
    
    def _show_first_time_close_dialog(self, event):
        """Show first-time close behavior dialog."""
        msg = QMessageBox(self.main_window)
        msg.setWindowTitle("Close Behavior")
        msg.setText("What would you like to do when closing the window?")
        msg.setInformativeText("You can change this later in Settings > General")
        
        minimize_btn = msg.addButton("Minimize to Tray", QMessageBox.ButtonRole.AcceptRole)
        quit_btn = msg.addButton("Quit Application", QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        
        msg.setDefaultButton(minimize_btn)
        msg.exec()
        
        clicked = msg.clickedButton()
        
        if clicked == minimize_btn:
            self.db.set_config('close_behavior', 'minimize')
            event.ignore()
            self.main_window.hide()
        elif clicked == quit_btn:
            self.db.set_config('close_behavior', 'quit')
            event.accept()
            self._quit_application_direct()
        else:
            # Cancel - just ignore
            event.ignore()
    
    def _show_close_dialog(self, event):
        """Show close confirmation dialog."""
        msg = QMessageBox(self.main_window)
        msg.setWindowTitle("Close SyncNext")
        msg.setText("What would you like to do?")
        
        minimize_btn = msg.addButton("Minimize to Tray", QMessageBox.ButtonRole.AcceptRole)
        quit_btn = msg.addButton("Quit", QMessageBox.ButtonRole.DestructiveRole)
        cancel_btn = msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        
        msg.setDefaultButton(minimize_btn)
        msg.exec()
        
        clicked = msg.clickedButton()
        
        if clicked == minimize_btn:
            event.ignore()
            self.main_window.hide()
        elif clicked == quit_btn:
            event.accept()
            self._quit_application_direct()
        else:
            event.ignore()
    
    def _quit_application_direct(self):
        """Quit application without confirmation."""
        # Cancel any ongoing refresh operations immediately
        if hasattr(self.main_window, '_refresh_thread') and self.main_window._refresh_thread and self.main_window._refresh_thread.isRunning():
            self.main_window._refresh_thread.terminate()
            self.main_window._refresh_thread.wait(100)  # Wait max 100ms
            self.main_window._refresh_thread = None
            if hasattr(self.main_window, '_refresh_worker'):
                self.main_window._refresh_worker = None
        
        # Cancel status card health check thread
        if hasattr(self.main_window, 'status_card'):
            if hasattr(self.main_window.status_card, '_thread') and self.main_window.status_card._thread and self.main_window.status_card._thread.isRunning():
                self.main_window.status_card._thread.terminate()
                self.main_window.status_card._thread.wait(100)
                self.main_window.status_card._thread = None
                self.main_window.status_card._worker = None
        
        # Cancel settings widget test threads
        if hasattr(self.main_window, 'settings_widget'):
            if hasattr(self.main_window.settings_widget, '_test_thread') and self.main_window.settings_widget._test_thread and self.main_window.settings_widget._test_thread.isRunning():
                self.main_window.settings_widget._test_thread.terminate()
                self.main_window.settings_widget._test_thread.wait(100)
                self.main_window.settings_widget._test_thread = None
                self.main_window.settings_widget._test_worker = None
        
        # Stop background service (with reduced wait time)
        self.background_service.stop_service()
        self.db.close()
        self.app.quit()
    
    def _show_settings(self):
        """Show settings page in main window."""
        # Navigate to settings page in main window
        self.main_window.sidebar.set_active_item('settings')
        self.main_window._on_nav_item_clicked('settings')
        self._show_main_window()
    
    def _on_settings_saved(self):
        """Handle settings saved."""
        # Reload configuration
        self._load_configuration()
        # Refresh main window
        self.main_window._refresh_data()
    
    def _on_appearance_changed(self, restart_required: bool):
        """Handle appearance settings change."""
        if not restart_required:
            # Apply theme changes immediately
            self._apply_appearance_settings()
            # Update card colors and content theme in main window
            if self.main_window:
                if hasattr(self.main_window, '_update_cards_colors'):
                    self.main_window._update_cards_colors()
                if hasattr(self.main_window, '_update_content_theme'):
                    self.main_window._update_content_theme()
                # Update sidebar brand card
                if hasattr(self.main_window, 'sidebar') and hasattr(self.main_window.sidebar, '_update_brand_card_style'):
                    self.main_window.sidebar._update_brand_card_style()
                
                # Update system tray icon for theme change
                if hasattr(self, 'system_tray') and hasattr(self.system_tray, 'update_icon_for_theme'):
                    self.system_tray.update_icon_for_theme()
    
    def _sync_now(self):
        """Trigger manual sync."""
        logger.info("Manual sync requested")
        self.background_service.sync_now()
    
    def _toggle_auto_sync(self):
        """Toggle auto sync."""
        current_state = self.background_service.auto_sync_enabled
        new_state = not current_state
        self.background_service.set_auto_sync(new_state)
        self.main_window.set_auto_sync(new_state)
        self.system_tray.set_auto_sync(new_state)
        
        if new_state and not self.background_service.running:
            self.background_service.start_service()
        elif not new_state:
            # Keep service running but it won't sync automatically
            pass
    
    def _on_sync_progress(self, current: int, total: int, device_id: str):
        """Handle sync progress update."""
        self.main_window.set_sync_progress(current, total, True)
        logger.info(f"Sync progress: {current}/{total} ({device_id})")
    
    def _on_sync_started(self):
        """Handle sync started."""
        logger.info("Sync started")
        self.main_window.set_sync_progress(0, 100, True)
    
    def _on_sync_completed(self, results: dict):
        """Handle sync completed."""
        logger.info(f"Sync completed: {results}")
        self.main_window.set_sync_progress(0, 0, False)
        self.main_window._refresh_data()
    
    def _on_sync_error(self, error: str):
        """Handle sync error."""
        logger.error(f"Sync error: {error}")
        self.main_window.set_sync_progress(0, 0, False)
        self.system_tray.show_message(
            "SyncNext",
            f"Sync error: {error}",
            self.system_tray.tray_icon.MessageIcon.Critical
        )
    
    def _quit_application(self):
        """Quit application."""
        reply = QMessageBox.question(
            self.main_window,
            "Quit SyncNext",
            "Are you sure you want to quit?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Stop background service
            self.background_service.stop_service()
            # Close database
            self.db.close()
            # Quit application
            self.app.quit()
    
    def run(self):
        """Run application."""
        logger.info("Starting SyncNext application")
        return self.app.exec()


def main():
    """Main entry point."""
    # Check for single instance before creating QApplication
    if not check_single_instance():
        # Another instance is already running
        # Create a minimal QApplication just to show a message
        temp_app = QApplication(sys.argv)
        QMessageBox.warning(
            None,
            "SyncNext Already Running",
            "Another instance of SyncNext is already running.\n\n"
            "Please use the existing instance or close it first."
        )
        sys.exit(1)
    
    # First instance - proceed normally
    app = SyncNextApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()
