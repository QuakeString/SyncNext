"""
Main dashboard window for SyncNext application with sidebar navigation.
"""
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                             QHeaderView, QProgressBar, QGroupBox, QGridLayout,
                             QStackedWidget, QScrollArea, QDialog, QTextEdit, QSizePolicy)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QObject, QByteArray
from PyQt6.QtGui import QFont, QIcon, QPixmap, QFontDatabase, QScreen
from PyQt6.QtWidgets import QApplication
from datetime import datetime, timedelta
from pathlib import Path
from ..core.database import Database
from ..core.device_manager import DeviceManager
from ..core.health_monitor import HealthMonitor
from .styles import apply_stylesheet, COLORS
from .sidebar import Sidebar
from .cards import StatusCard, AutoSyncCard
from .settings_widget import SettingsWidget


class DataRefreshWorker(QObject):
    """Worker to fetch data from devices in background thread."""
    
    # Signals
    employees_fetched = pyqtSignal(list)  # list of employee dicts
    progress = pyqtSignal(str)  # status message
    finished = pyqtSignal()
    
    def __init__(self, db: Database, device_manager: DeviceManager):
        super().__init__()
        self.db = db
        self.device_manager = device_manager
    
    def fetch_employees(self):
        """Fetch employees from all devices."""
        try:
            devices = self.db.get_all_devices()
            all_users = []
            
            for device in devices:
                ip = device.get('ip')
                port = device.get('port', 4370)
                device_id = device.get('id')
                
                self.progress.emit(f"Fetching from {device_id}...")
                
                try:
                    users = self.device_manager.get_users(ip, port)
                    for user in users:
                        user_data = {
                            'user_id': user['user_id'],
                            'device_id': device_id,
                            'name': user.get('name'),
                            'uid': user.get('uid'),
                            'last_seen': datetime.now()
                        }
                        all_users.append(user_data)
                        # Save to DB
                        self.db.upsert_employee(user_data)
                except Exception as e:
                    self.progress.emit(f"Error from {device_id}: {e}")
            
            self.employees_fetched.emit(all_users)
            
        except Exception as e:
            self.progress.emit(f"Error: {e}")
        finally:
            self.finished.emit()


class MainWindow(QMainWindow):
    """Main dashboard window with sidebar navigation."""
    
    # Signals
    sync_now_requested = pyqtSignal()
    
    def __init__(self, db: Database, health_monitor: HealthMonitor, parent=None):
        """
        Initialize main window.
        
        Args:
            db: Database instance
            health_monitor: Health monitor instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.db = db
        self.health_monitor = health_monitor
        self.device_manager = DeviceManager()
        self._sidebar_collapsed = False  # Track sidebar collapse state
        self.setWindowTitle("SyncNext - Biometric Attendance Sync")
        self.setMinimumSize(400, 500)
        # Window is resizable by default (setMinimumSize only sets minimum, not fixed size)
        # Don't apply stylesheet here - it will be applied after theme is determined
        self._setup_ui()
        self._setup_timers()
        
        # Connect signals to save geometry when window changes
        self._setup_geometry_saving()
        
        # Restore window geometry after window is shown (ensures proper restoration)
        # Schedule initial data refresh after window is shown (non-blocking)
        # This prevents blocking the application startup
        QTimer.singleShot(100, self._restore_window_geometry)
        QTimer.singleShot(100, lambda: self._handle_responsive_sidebar())  # Check responsive state after geometry restore
        QTimer.singleShot(500, self._initial_refresh)
    
    def _setup_ui(self):
        """Setup UI components with unified layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main horizontal layout
        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # ===== LEFT SIDE - Sidebar =====
        self.left_container = QWidget()
        self.left_container.setFixedWidth(220)
        
        left_layout = QVBoxLayout(self.left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        
        # Sidebar
        self.sidebar = Sidebar(self)
        self.sidebar.item_clicked.connect(self._on_nav_item_clicked)
        self.sidebar.about_clicked.connect(self._show_about_dialog)
        left_layout.addWidget(self.sidebar, 1)  # Stretch to fill remaining space
        
        main_layout.addWidget(self.left_container)
        
        # ===== RIGHT SIDE - Status/Auto Sync Cards + Content =====
        right_container = QWidget()
        right_layout = QVBoxLayout(right_container)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)
        
        # Cards row (Status and Auto Sync cards)
        cards_widget = self._create_cards_row()
        right_layout.addWidget(cards_widget)
        
        # Content area
        content_widget = QWidget()
        content_widget.setObjectName("contentArea")
        content_widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        # Theme will be applied via _update_content_theme
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(5, 5, 5, 5)
        content_layout.setSpacing(20)
        
        # Content stack (for different pages)
        self.content_stack = QStackedWidget()
        content_layout.addWidget(self.content_stack)
        
        # Create content pages
        self._create_content_pages()
        
        # Store content widget reference for theme updates
        self.content_area_widget = content_widget
        
        # Apply theme to content area
        self._update_content_theme()
        
        right_layout.addWidget(content_widget, 1)  # Stretch to fill remaining space
        
        main_layout.addWidget(right_container, 1)  # Right side takes remaining space
        
        # Set initial page
        self.sidebar.set_active_item('overview')
        self._on_nav_item_clicked('overview')
    
    def _create_cards_row(self) -> QWidget:
        """Create cards row with Status Card, Auto Sync Card, and About button."""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Get current theme colors
        from .styles import COLORS_LIGHT, COLORS_DARK
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            from .styles import detect_system_theme
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Status Card
        self.status_card = StatusCard(self.health_monitor, self.db)
        self.status_card.setAutoFillBackground(True)
        self.status_card.setStyleSheet(f"""
            QWidget#statusCard {{
                background-color: {colors['card_status_bg']};
                border: 1px solid {colors['card_status_border']};
                border-radius: 12px;
            }}
            QWidget#statusCard QLabel {{
                background-color: transparent;
                color: {colors['text_primary']};
            }}
            QWidget#statusCard QPushButton {{
                background-color: {colors['card_status_button']};
                border: 1px solid {colors['card_status_border']};
                border-radius: 4px;
                padding: 8px;
                color: {colors['text_primary']};
            }}
            QWidget#statusCard QPushButton:hover {{
                background-color: {colors['card_status_button_hover']};
            }}
        """)
        layout.addWidget(self.status_card, 1)
        
        # Auto Sync Card
        self.auto_sync_card = AutoSyncCard()
        self.auto_sync_card.setAutoFillBackground(True)
        self.auto_sync_card.setStyleSheet(f"""
            QWidget#autoSyncCard {{
                background-color: {colors['card_sync_bg']};
                border: 1px solid {colors['card_sync_border']};
                border-radius: 12px;
            }}
            QWidget#autoSyncCard QLabel {{
                background-color: transparent;
                color: {colors['text_primary']};
            }}
            QWidget#autoSyncCard QPushButton {{
                background-color: {colors['card_sync_button']};
                border: 1px solid {colors['card_sync_border']};
                border-radius: 4px;
                padding: 8px;
                color: {colors['text_primary']};
            }}
            QWidget#autoSyncCard QPushButton:hover {{
                background-color: {colors['card_sync_button_hover']};
            }}
        """)
        self.auto_sync_card.auto_sync_toggled.connect(self._on_auto_sync_toggled)
        self.auto_sync_card.sync_now_btn.clicked.connect(self.sync_now_requested.emit)
        layout.addWidget(self.auto_sync_card, 1)
        
        # Store colors reference for theme updates
        self._current_colors = colors
        
        return widget
    
    def _create_branding_area(self) -> QWidget:
        """Create branding area with icon and app name."""
        widget = QWidget()
        widget.setObjectName("brandingArea")
        widget.setStyleSheet("""
            QWidget#brandingArea {
                background-color: #f5f0e1;
                border: 1px solid #e8e0c8;
                border-radius: 8px;
            }
        """)
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setSpacing(8)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Icon
        icon_path = self._get_icon_path()
        if icon_path:
            icon_label = QLabel()
            pixmap = QIcon(icon_path).pixmap(48, 48)
            icon_label.setPixmap(pixmap)
            icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(icon_label)
        
        # App name
        app_name_label = QLabel("SyncNext")
        app_name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_name_label.setProperty("class", "brandingText")
        app_name_label.setStyleSheet("background-color: transparent;")
        font = QFont()
        font.setBold(True)
        font.setPointSize(14)
        app_name_label.setFont(font)
        layout.addWidget(app_name_label)
        
        return widget
    
    def _get_icon_path(self) -> str:
        """Get path to application icon."""
        from pathlib import Path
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
    
    def _create_content_pages(self):
        """Create content pages for different navigation items."""
        # Overview page
        overview_page = self._create_overview_page()
        self.content_stack.addWidget(overview_page)
        
        # Employees page
        employees_page = self._create_employees_page()
        self.content_stack.addWidget(employees_page)
        
        # Attendance Status page
        attendance_page = self._create_attendance_page()
        self.content_stack.addWidget(attendance_page)
        
        # Sync Status page
        sync_status_page = self._create_sync_status_page()
        self.content_stack.addWidget(sync_status_page)
        
        # Settings page
        self.settings_widget = SettingsWidget(self.db)
        self.settings_widget.settings_saved.connect(self._on_settings_saved)
        self.content_stack.addWidget(self.settings_widget)
    
    def _create_overview_page(self) -> QWidget:
        """Create overview page."""
        widget = QWidget()
        # Make widget theme-aware
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Overview")
        title.setProperty("class", "heading")
        layout.addWidget(title)
        
        # Summary info
        summary_label = QLabel("Welcome to SyncNext. Use the sidebar to navigate to different sections.")
        layout.addWidget(summary_label)
        
        layout.addStretch()
        
        return widget
    
    def _apply_content_theme(self, widget: QWidget):
        """Apply theme-aware styling to content widgets."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        widget.setStyleSheet(f"""
            QWidget {{
                background-color: {colors['background']};
                color: {colors['text_primary']};
            }}
            QLabel[class="heading"] {{
                color: {colors['text_primary']};
                font-size: 18px;
                font-weight: 600;
            }}
        """)
    
    def _create_employees_page(self) -> QWidget:
        """Create employees page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_layout = QHBoxLayout()
        title = QLabel("Employees")
        title.setProperty("class", "heading")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        refresh_btn = QPushButton("Refresh from Device")
        refresh_btn.clicked.connect(self._refresh_employees)
        header_layout.addWidget(refresh_btn)
        layout.addLayout(header_layout)
        
        # Employee Table
        self.employee_table = QTableWidget()
        self.employee_table.setColumnCount(4)
        self.employee_table.setHorizontalHeaderLabels([
            "Name", "User ID", "Device", "Last Seen"
        ])
        # Set columns to resize to contents
        header = self.employee_table.horizontalHeader()
        # All columns resize to content to show full text
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)  # Name
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)  # User ID
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)  # Device
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)  # Last Seen
        self.employee_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.employee_table.setAlternatingRowColors(True)
        layout.addWidget(self.employee_table)
        
        return widget
    
    def _create_attendance_page(self) -> QWidget:
        """Create attendance status page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Attendance Status (Last 7 Days)")
        title.setProperty("class", "heading")
        layout.addWidget(title)
        
        # Attendance Table
        self.attendance_table = QTableWidget()
        self.attendance_table.setColumnCount(8)  # Employee + 7 days
        headers = ["Employee"]
        today = datetime.now().date()
        for i in range(7):
            date = today - timedelta(days=6-i)
            headers.append(date.strftime("%m/%d\n%a"))
        self.attendance_table.setHorizontalHeaderLabels(headers)
        # Set columns to resize to contents
        header = self.attendance_table.horizontalHeader()
        # Employee column and all day columns resize to content
        for col in range(8):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.attendance_table.setAlternatingRowColors(True)
        layout.addWidget(self.attendance_table)
        
        return widget
    
    def _create_sync_status_page(self) -> QWidget:
        """Create sync status page."""
        widget = QWidget()
        widget.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._apply_content_theme(widget)
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        title = QLabel("Sync Status")
        title.setProperty("class", "heading")
        layout.addWidget(title)
        
        # Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Sync Status Table
        self.sync_table = QTableWidget()
        self.sync_table.setColumnCount(5)
        self.sync_table.setHorizontalHeaderLabels([
            "Device", "Last Pull", "Last Push", "Last Success", "Status"
        ])
        # Set columns to resize to contents
        header = self.sync_table.horizontalHeader()
        # All columns resize to content
        for col in range(5):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.sync_table.setAlternatingRowColors(True)
        layout.addWidget(self.sync_table)
        
        return widget
    
    def _on_nav_item_clicked(self, item_id: str):
        """Handle navigation item click."""
        page_map = {
            'overview': 0,
            'employees': 1,
            'attendance': 2,
            'sync_status': 3,
            'settings': 4,
        }
        
        if item_id in page_map:
            self.content_stack.setCurrentIndex(page_map[item_id])
    
    def _on_auto_sync_toggled(self, enabled: bool):
        """Handle auto sync toggle."""
        self.auto_sync_card.set_auto_sync(enabled)
    
    def _show_about_dialog(self):
        """Show About dialog with application information."""
        dialog = QDialog(self)
        dialog.setWindowTitle("About SyncNext")
        dialog.setModal(True)
        dialog.setFixedSize(450, 500)
        
        layout = QVBoxLayout(dialog)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)
        
        # Logo
        icon_path = self._get_icon_path()
        if icon_path:
            logo_label = QLabel()
            pixmap = QIcon(icon_path).pixmap(64, 64)
            logo_label.setPixmap(pixmap)
            logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(logo_label)
        
        # Software Name
        name_label = QLabel("SyncNext")
        name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setBold(True)
        font.setPointSize(18)
        name_label.setFont(font)
        layout.addWidget(name_label)
        
        # Version
        version_label = QLabel("Version 0.1.2")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet("color: #666;")
        layout.addWidget(version_label)
        
        # Separator
        separator = QWidget()
        separator.setFixedHeight(1)
        separator.setStyleSheet("background-color: #ddd;")
        layout.addWidget(separator)
        
        # Information
        info_text = """
        <p style="line-height: 1.6;">
        <b>Company:</b> INVENIA SYSTEMS<br>
        <b>Website:</b> <a href="https://inveniasystems.com/">https://inveniasystems.com/</a><br>
        <b>Phone:</b> +91 33659 81805
        </p>
        <p style="line-height: 1.6; margin-top: 10px;">
        A modern PyQt6 application for syncing biometric attendance data 
        from ZKT devices to ERPNext.
        </p>
        """
        info_label = QLabel(info_text)
        info_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        info_label.setWordWrap(True)
        info_label.setOpenExternalLinks(True)
        info_label.setStyleSheet("""
            QLabel {
                background-color: transparent;
                padding: 10px;
            }
            QLabel a {
                color: #186f74;
                text-decoration: none;
            }
            QLabel a:hover {
                text-decoration: underline;
            }
        """)
        layout.addWidget(info_label)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #186f74;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 10px 30px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #155a5f;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignCenter)
        
        dialog.exec()
    
    def _restore_window_geometry(self):
        """Restore window geometry (size and position) from database or set default based on screen size."""
        # Try to restore saved geometry (includes both size and position)
        saved_geometry = self.db.get_config('window_geometry')
        saved_state = self.db.get_config('window_state')
        
        if saved_geometry:
            try:
                geometry_bytes = QByteArray.fromBase64(saved_geometry.encode())
                if self.restoreGeometry(geometry_bytes):
                    # Geometry restored successfully (includes size and position)
                    # If we have a saved maximized state, restore it
                    if saved_state:
                        state_bytes = QByteArray.fromBase64(saved_state.encode())
                        self.restoreState(state_bytes)
                    return
            except Exception as e:
                print(f"Failed to restore geometry: {e}")
                pass  # If restore fails, use default
        
        # No saved geometry or restore failed - set default based on screen size
        screen = QApplication.primaryScreen()
        if screen:
            screen_geometry = screen.availableGeometry()
            # Default to 80% of screen width and height, but at least minimum size
            default_width = max(900, int(screen_geometry.width() * 0.8))
            default_height = max(600, int(screen_geometry.height() * 0.8))
            
            # Center the window on screen
            x = screen_geometry.x() + (screen_geometry.width() - default_width) // 2
            y = screen_geometry.y() + (screen_geometry.height() - default_height) // 2
            
            # Use setGeometry to set both position and size
            self.setGeometry(x, y, default_width, default_height)
        else:
            # Fallback if no screen available
            self.resize(900, 600)
    
    def _setup_geometry_saving(self):
        """Setup signals to save window geometry when it changes."""
        # Save geometry when window is resized or moved
        self._geometry_timer = QTimer()
        self._geometry_timer.setSingleShot(True)
        self._geometry_timer.timeout.connect(self._save_window_geometry)
        
        # Connect to resize and move events via event filter
        self.installEventFilter(self)
    
    def eventFilter(self, obj, event):
        """Event filter to detect window geometry changes."""
        if obj == self:
            from PyQt6.QtCore import QEvent
            if event.type() == QEvent.Type.Resize:
                # Handle responsive sidebar collapse/expand
                self._handle_responsive_sidebar()
                # Debounce saves - wait 500ms after last change
                self._geometry_timer.stop()
                self._geometry_timer.start(500)
            elif event.type() in (QEvent.Type.Move, QEvent.Type.WindowStateChange):
                # Debounce saves - wait 500ms after last change
                self._geometry_timer.stop()
                self._geometry_timer.start(500)
        return super().eventFilter(obj, event)
    
    def _handle_responsive_sidebar(self):
        """Handle sidebar collapse/expand based on window width."""
        window_width = self.width()
        if window_width <= 600:
            # Collapse: show only icons
            self._collapse_sidebar()
        else:
            # Expand: show icons and text
            self._expand_sidebar()
    
    def _collapse_sidebar(self):
        """Collapse sidebar to show only icons."""
        if self._sidebar_collapsed:
            return  # Already collapsed
        
        self._sidebar_collapsed = True
        
        # Set left panel width to icon-only width
        self.left_container.setFixedWidth(60)  # Increased from 80 to 130 (80 + 50)
        # Adjust container layout margins to match top and side padding in icon-only mode
        if hasattr(self.sidebar, 'container'):
            container_layout = self.sidebar.container.layout()
            if container_layout:
                # Ensure top padding matches side padding (both 8px) - no extra spacing needed
                container_layout.setContentsMargins(8, 8, 8, 15)  # Left, Top, Right, Bottom
                # Remove spacing after brand card (index 1) if it exists
                if container_layout.count() > 1:
                    item = container_layout.itemAt(1)
                    if item and item.spacerItem():
                        container_layout.removeItem(item)
        # Hide brand card, logo, and app name completely in icon-only mode
        if hasattr(self.sidebar, 'brand_card'):
            self.sidebar.brand_card.setVisible(False)
        if hasattr(self.sidebar, 'app_name_label'):
            self.sidebar.app_name_label.setVisible(False)
        if hasattr(self.sidebar, 'brand_logo') and self.sidebar.brand_logo:
            self.sidebar.brand_logo.setVisible(False)
        # Hide text in navigation items and adjust layout
        for nav_item in self.sidebar.nav_items.values():
            if hasattr(nav_item, '_text_label'):
                nav_item._text_label.setVisible(False)
            # Remove stretch and adjust margins to center icon
            if hasattr(nav_item, '_btn_layout') and hasattr(nav_item, '_stretch_item'):
                nav_item._btn_layout.removeItem(nav_item._stretch_item)
                # Remove horizontal margins completely to center icon
                nav_item._btn_layout.setContentsMargins(0, 8, 0, 8)
                nav_item._btn_layout.setSpacing(0)  # Remove spacing between icon and text (text is hidden)
                # Find and expand icon label to fill available space
                for i in range(nav_item._btn_layout.count()):
                    item = nav_item._btn_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        obj_name = widget.objectName() if hasattr(widget, 'objectName') else ''
                        if 'navIcon' in obj_name:
                            # Make icon label expand to fill space and center its content
                            nav_item._btn_layout.setStretchFactor(widget, 1)
                            widget.setAlignment(Qt.AlignmentFlag.AlignCenter)
                            break
                # Center the entire layout content
                nav_item._btn_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Change bottom buttons to vertical layout
        if hasattr(self.sidebar, 'bottom_container') and hasattr(self.sidebar, 'settings_btn') and hasattr(self.sidebar, 'about_btn'):
            self._switch_bottom_layout(vertical=True)
    
    def _expand_sidebar(self):
        """Expand sidebar to show icons and text."""
        if not self._sidebar_collapsed:
            return  # Already expanded
        
        self._sidebar_collapsed = False
        
        # Set left panel width to full width
        self.left_container.setFixedWidth(220)
        # Restore brand card, logo, and app name
        if hasattr(self.sidebar, 'brand_card'):
            self.sidebar.brand_card.setVisible(True)
            # Restore the card background
            self.sidebar.brand_card.setStyleSheet("""
                QWidget#brandCard {
                    background-color: #f3ffff;
                    border-radius: 8px;
                }
            """)
            # Restore padding to brand card layout
            brand_card_layout = self.sidebar.brand_card.layout()
            if brand_card_layout:
                brand_card_layout.setContentsMargins(8, 8, 8, 8)  # Restore reduced padding
        if hasattr(self.sidebar, 'app_name_label'):
            self.sidebar.app_name_label.setVisible(True)
        if hasattr(self.sidebar, 'brand_logo') and self.sidebar.brand_logo:
            self.sidebar.brand_logo.setVisible(True)
        # Show text in navigation items and restore layout
        for nav_item in self.sidebar.nav_items.values():
            if hasattr(nav_item, '_text_label'):
                nav_item._text_label.setVisible(True)
            # Restore stretch and reset alignment
            if hasattr(nav_item, '_btn_layout') and hasattr(nav_item, '_stretch_item'):
                # Check if stretch is already added
                if nav_item._btn_layout.indexOf(nav_item._stretch_item) == -1:
                    nav_item._btn_layout.addItem(nav_item._stretch_item)
                # Restore original margins and spacing
                nav_item._btn_layout.setContentsMargins(12, 8, 12, 8)
                nav_item._btn_layout.setSpacing(10)  # Restore spacing between icon and text
                # Remove stretch factor from icon label
                for i in range(nav_item._btn_layout.count()):
                    item = nav_item._btn_layout.itemAt(i)
                    if item and item.widget():
                        widget = item.widget()
                        obj_name = widget.objectName() if hasattr(widget, 'objectName') else ''
                        if 'navIcon' in obj_name:
                            nav_item._btn_layout.setStretchFactor(widget, 0)
                            break
                nav_item._btn_layout.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        # Change bottom buttons back to horizontal layout
        if hasattr(self.sidebar, 'bottom_container') and hasattr(self.sidebar, 'settings_btn') and hasattr(self.sidebar, 'about_btn'):
            self._switch_bottom_layout(vertical=False)
    
    def _switch_bottom_layout(self, vertical: bool):
        """Switch bottom buttons layout between horizontal and vertical."""
        if not hasattr(self.sidebar, 'bottom_container'):
            return
        
        # Store button references
        settings_btn = self.sidebar.settings_btn
        about_btn = self.sidebar.about_btn
        
        # Get current layout
        old_layout = self.sidebar.bottom_container.layout()
        
        # Check if we need to change
        if vertical and isinstance(old_layout, QVBoxLayout):
            return  # Already vertical
        if not vertical and isinstance(old_layout, QHBoxLayout):
            return  # Already horizontal
        
        # Instead of replacing layout, recreate the container widget
        # This is safer than trying to replace layouts
        container_parent = self.sidebar.bottom_container.parent()
        if container_parent:
            parent_layout = container_parent.layout()
            if parent_layout:
                # Find and remove old container from parent layout
                for i in range(parent_layout.count()):
                    item = parent_layout.itemAt(i)
                    if item and item.widget() == self.sidebar.bottom_container:
                        parent_layout.removeWidget(self.sidebar.bottom_container)
                        break
                
                # Delete old container
                self.sidebar.bottom_container.setParent(None)
                self.sidebar.bottom_container.deleteLater()
                
                # Create new container with appropriate layout
                self.sidebar.bottom_container = QWidget()
                if vertical:
                    self.sidebar.bottom_row = QVBoxLayout(self.sidebar.bottom_container)
                else:
                    self.sidebar.bottom_row = QHBoxLayout(self.sidebar.bottom_container)
                
                self.sidebar.bottom_row.setContentsMargins(0, 0, 0, 0)
                self.sidebar.bottom_row.setSpacing(8)
                self.sidebar.bottom_row.addWidget(settings_btn)
                self.sidebar.bottom_row.addWidget(about_btn)
                
                # Add new container back to parent layout
                parent_layout.addWidget(self.sidebar.bottom_container)
    
    def _save_window_geometry(self):
        """Save current window geometry (size and position) and state to database."""
        # Only save if window is not minimized
        if not self.isMinimized():
            # Save geometry (includes both size and position)
            geometry_bytes = self.saveGeometry()
            if geometry_bytes:
                geometry_base64 = geometry_bytes.toBase64().data().decode()
                self.db.set_config('window_geometry', geometry_base64)
            
            # Save state (maximized, minimized, etc.)
            state_bytes = self.saveState()
            if state_bytes:
                state_base64 = state_bytes.toBase64().data().decode()
                self.db.set_config('window_state', state_base64)
    
    def closeEvent(self, event):
        """Override close event to save geometry before closing."""
        # Save geometry before closing
        self._save_window_geometry()
        # Call parent closeEvent (which may be overridden in main.py)
        super().closeEvent(event)
    
    def _on_settings_saved(self):
        """Handle settings saved."""
        # Refresh data after settings are saved
        self._refresh_data()
        # Update card colors and content theme if theme changed
        self._update_cards_colors()
        self._update_content_theme()
    
    def _update_cards_colors(self):
        """Update card colors based on current theme."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Update status card
        if hasattr(self, 'status_card'):
            self.status_card.setStyleSheet(f"""
                QWidget#statusCard {{
                    background-color: {colors['card_status_bg']};
                    border: 1px solid {colors['card_status_border']};
                    border-radius: 12px;
                }}
                QWidget#statusCard QLabel {{
                    background-color: transparent;
                    color: {colors['text_primary']};
                }}
                QWidget#statusCard QPushButton {{
                    background-color: {colors['card_status_button']};
                    border: 1px solid {colors['card_status_border']};
                    border-radius: 4px;
                    padding: 8px;
                    color: {colors['text_primary']};
                }}
                QWidget#statusCard QPushButton:hover {{
                    background-color: {colors['card_status_button_hover']};
                }}
            """)
        
        # Update auto sync card
        if hasattr(self, 'auto_sync_card'):
            self.auto_sync_card.setStyleSheet(f"""
                QWidget#autoSyncCard {{
                    background-color: {colors['card_sync_bg']};
                    border: 1px solid {colors['card_sync_border']};
                    border-radius: 12px;
                }}
                QWidget#autoSyncCard QLabel {{
                    background-color: transparent;
                    color: {colors['text_primary']};
                }}
                QWidget#autoSyncCard QPushButton {{
                    background-color: {colors['card_sync_button']};
                    border: 1px solid {colors['card_sync_border']};
                    border-radius: 4px;
                    padding: 8px;
                    color: {colors['text_primary']};
                }}
                QWidget#autoSyncCard QPushButton:hover {{
                    background-color: {colors['card_sync_button_hover']};
                }}
            """)
        
        # Update sidebar brand card
        if hasattr(self, 'sidebar') and hasattr(self.sidebar, '_update_brand_card_style'):
            self.sidebar._update_brand_card_style()
        
        # Update content area theme
        self._update_content_theme()
    
    def _update_content_theme(self):
        """Update content area and all pages with theme colors."""
        from .styles import COLORS_LIGHT, COLORS_DARK, detect_system_theme
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        if theme_mode == 'auto':
            system_theme = detect_system_theme()
            colors = COLORS_DARK if system_theme == 'dark' else COLORS_LIGHT
        elif theme_mode == 'dark':
            colors = COLORS_DARK
        else:
            colors = COLORS_LIGHT
        
        # Update content area background
        if hasattr(self, 'content_area_widget'):
            self.content_area_widget.setStyleSheet(f"""
                QWidget#contentArea {{
                    background-color: {colors['background']};
                    border-radius: 12px;
                }}
            """)
        
        # Update content stack and all pages
        if hasattr(self, 'content_stack'):
            self.content_stack.setStyleSheet(f"""
                QStackedWidget {{
                    background-color: {colors['background']};
                }}
            """)
            
            # Apply to all pages in the stack
            for i in range(self.content_stack.count()):
                page = self.content_stack.widget(i)
                if page:
                    page.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
                    page.setStyleSheet(f"""
                        QWidget {{
                            background-color: {colors['background']};
                            color: {colors['text_primary']};
                        }}
                        QLabel[class="heading"] {{
                            color: {colors['text_primary']};
                            font-size: 18px;
                            font-weight: 600;
                        }}
                    """)
        
        # Update sidebar container
        if hasattr(self, 'sidebar') and hasattr(self.sidebar, 'container'):
            self.sidebar.container.setStyleSheet(f"""
                QWidget#sidebarContainer {{
                    background-color: {colors['surface_light']};
                    border: 1px solid {colors['border']};
                    border-radius: 12px;
                }}
            """)
    
    def _setup_timers(self):
        """Setup refresh timers."""
        # Refresh data every 60 seconds (longer interval since refresh is async)
        self.refresh_timer = QTimer()
        self.refresh_timer.timeout.connect(self._refresh_data)
        self.refresh_timer.start(60000)  # 60 seconds
        
        # Refresh health every 30 seconds
        self.health_timer = QTimer()
        self.health_timer.timeout.connect(self._refresh_health)
        self.health_timer.start(30000)  # 30 seconds
    
    def _initial_refresh(self):
        """Initial data refresh after window is shown (non-blocking)."""
        # Update display from cached database data first (instant)
        self._update_employee_display()
        self._refresh_attendance()
        self._refresh_sync_status()
        
        # Then trigger async refresh from devices in background
        self._refresh_employees()
        
        # Trigger async health check
        if hasattr(self, 'status_card'):
            self.status_card.refresh()
    
    def _refresh_data(self):
        """Refresh all data displays."""
        self._refresh_employees()
        self._refresh_attendance()
        self._refresh_sync_status()
        self._refresh_health()
        if hasattr(self, 'status_card'):
            self.status_card.update_status()
    
    def _refresh_employees(self):
        """Refresh employees from devices (async) and display."""
        if hasattr(self, '_refresh_thread') and self._refresh_thread and self._refresh_thread.isRunning():
            return  # Already refreshing
        
        # Show loading state
        self.employee_table.setRowCount(1)
        self.employee_table.setItem(0, 0, QTableWidgetItem("Loading..."))
        self.employee_table.setItem(0, 1, QTableWidgetItem(""))
        self.employee_table.setItem(0, 2, QTableWidgetItem(""))
        self.employee_table.setItem(0, 3, QTableWidgetItem(""))
        
        # Create worker and thread
        self._refresh_thread = QThread()
        self._refresh_worker = DataRefreshWorker(self.db, self.device_manager)
        self._refresh_worker.moveToThread(self._refresh_thread)
        
        # Connect signals
        self._refresh_thread.started.connect(self._refresh_worker.fetch_employees)
        self._refresh_worker.employees_fetched.connect(self._on_employees_fetched)
        self._refresh_worker.progress.connect(lambda msg: print(f"Refresh: {msg}"))
        self._refresh_worker.finished.connect(self._on_refresh_complete)
        
        # Start thread
        self._refresh_thread.start()
    
    def _on_employees_fetched(self, employees: list):
        """Handle employees fetched from devices."""
        # Update display from database (includes any previously saved data)
        self._update_employee_display()
    
    def _on_refresh_complete(self):
        """Handle refresh completion."""
        if hasattr(self, '_refresh_thread') and self._refresh_thread:
            self._refresh_thread.quit()
            self._refresh_thread.wait()
            self._refresh_thread = None
            self._refresh_worker = None
    
    def _update_employee_display(self):
        """Update employee table display from database."""
        employees = self.db.get_employees()
        self.employee_table.setRowCount(len(employees))
        
        for row, emp in enumerate(employees):
            self.employee_table.setItem(row, 0, QTableWidgetItem(emp.get('name', 'N/A')))
            self.employee_table.setItem(row, 1, QTableWidgetItem(str(emp.get('user_id', ''))))
            self.employee_table.setItem(row, 2, QTableWidgetItem(emp.get('device_id', '')))
            last_seen = emp.get('last_seen')
            if last_seen:
                try:
                    if isinstance(last_seen, str):
                        dt = datetime.fromisoformat(last_seen)
                    else:
                        dt = last_seen
                    self.employee_table.setItem(row, 3, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.employee_table.setItem(row, 3, QTableWidgetItem(str(last_seen)))
            else:
                self.employee_table.setItem(row, 3, QTableWidgetItem("Never"))
        
        # Resize columns to fit content
        self.employee_table.resizeColumnsToContents()
    
    def _refresh_attendance(self):
        """Refresh attendance status for last 7 days."""
        employees = self.db.get_employees()
        today = datetime.now().date()
        start_date = today - timedelta(days=6)
        
        # Get unique employees
        employee_map = {}
        for emp in employees:
            key = (emp.get('user_id'), emp.get('device_id'))
            if key not in employee_map:
                employee_map[key] = emp
        
        self.attendance_table.setRowCount(len(employee_map))
        
        for row, ((user_id, device_id), emp) in enumerate(employee_map.items()):
            # Employee name
            name = emp.get('name', 'N/A')
            if not name or name == '':
                name = f"User {user_id}"
            self.attendance_table.setItem(row, 0, QTableWidgetItem(name))
            
            # Get attendance for each day
            for day_idx in range(7):
                date = start_date + timedelta(days=day_idx)
                start_dt = datetime.combine(date, datetime.min.time())
                end_dt = datetime.combine(date, datetime.max.time())
                
                logs = self.db.get_attendance_logs(
                    device_id=device_id,
                    user_id=user_id,
                    start_date=start_dt,
                    end_date=end_dt,
                    sync_status='success'
                )
                
                if logs:
                    # Count check-ins and check-outs
                    check_ins = sum(1 for log in logs if log.get('punch') in [0, 4])
                    check_outs = sum(1 for log in logs if log.get('punch') in [1, 5])
                    
                    if check_ins > 0 and check_outs > 0:
                        status = "✓"
                        color = COLORS['success']
                    elif check_ins > 0:
                        status = "IN"
                        color = COLORS['warning']
                    else:
                        status = "?"
                        color = COLORS['text_secondary']
                else:
                    if date == today:
                        status = "-"
                        color = COLORS['text_light']
                    else:
                        status = "✗"
                        color = COLORS['error']
                
                item = QTableWidgetItem(status)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setForeground(Qt.GlobalColor.white if color == COLORS['success'] else Qt.GlobalColor.black)
                self.attendance_table.setItem(row, day_idx + 1, item)
        
        # Resize columns to fit content
        self.attendance_table.resizeColumnsToContents()
    
    def _refresh_sync_status(self):
        """Refresh sync status table."""
        devices = self.db.get_all_devices()
        sync_statuses = self.db.get_sync_status()
        
        # Create status map
        status_map = {s['device_id']: s for s in sync_statuses}
        
        self.sync_table.setRowCount(len(devices))
        
        for row, device in enumerate(devices):
            device_id = device.get('id', '')
            status = status_map.get(device_id, {})
            
            self.sync_table.setItem(row, 0, QTableWidgetItem(device.get('name', device_id)))
            
            # Last Pull
            last_pull = status.get('last_pull')
            if last_pull:
                try:
                    if isinstance(last_pull, str):
                        dt = datetime.fromisoformat(last_pull)
                    else:
                        dt = last_pull
                    self.sync_table.setItem(row, 1, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 1, QTableWidgetItem(str(last_pull)))
            else:
                self.sync_table.setItem(row, 1, QTableWidgetItem("Never"))
            
            # Last Push
            last_push = status.get('last_push')
            if last_push:
                try:
                    if isinstance(last_push, str):
                        dt = datetime.fromisoformat(last_push)
                    else:
                        dt = last_push
                    self.sync_table.setItem(row, 2, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 2, QTableWidgetItem(str(last_push)))
            else:
                self.sync_table.setItem(row, 2, QTableWidgetItem("Never"))
            
            # Last Success
            last_success = status.get('last_success')
            if last_success:
                try:
                    if isinstance(last_success, str):
                        dt = datetime.fromisoformat(last_success)
                    else:
                        dt = last_success
                    self.sync_table.setItem(row, 3, QTableWidgetItem(dt.strftime("%Y-%m-%d %H:%M")))
                except:
                    self.sync_table.setItem(row, 3, QTableWidgetItem(str(last_success)))
            else:
                self.sync_table.setItem(row, 3, QTableWidgetItem("Never"))
            
            # Status
            error_count = status.get('error_count', 0)
            if error_count == 0 and last_success:
                status_text = "✓ OK"
            elif error_count > 0:
                status_text = f"⚠ {error_count} errors"
            else:
                status_text = "Pending"
            self.sync_table.setItem(row, 4, QTableWidgetItem(status_text))
        
        # Resize columns to fit content
        self.sync_table.resizeColumnsToContents()
    
    def _refresh_health(self):
        """Refresh health indicators."""
        if hasattr(self, 'status_card'):
            self.status_card.update_status()
    
    def set_auto_sync(self, enabled: bool):
        """Set auto sync state."""
        if hasattr(self, 'auto_sync_card'):
            self.auto_sync_card.set_auto_sync(enabled)
    
    def set_sync_progress(self, current: int, total: int, visible: bool = True):
        """Set sync progress bar."""
        if visible and total > 0:
            self.progress_bar.setMaximum(total)
            self.progress_bar.setValue(current)
            self.progress_bar.setVisible(True)
        else:
            self.progress_bar.setVisible(False)
