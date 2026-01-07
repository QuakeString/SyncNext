"""
Settings widget for embedding in main window (not a dialog).
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
                             QLabel, QLineEdit, QPushButton, QSpinBox,
                             QCheckBox, QTableWidget, QTableWidgetItem, QMessageBox,
                             QDoubleSpinBox, QGroupBox, QFormLayout, QDialog,
                             QComboBox, QSlider, QStyleFactory, QHeaderView,
                             QPlainTextEdit, QTextEdit, QFileDialog, QSizePolicy,
                             QScrollArea, QStackedWidget, QButtonGroup)
from PyQt6.QtCore import Qt, pyqtSignal, QRegularExpression, QThread, QObject, QTimer
from PyQt6.QtGui import (QRegularExpressionValidator, QTextCharFormat, QColor, 
                        QTextCursor, QFont)
import logging
from logging.handlers import RotatingFileHandler
from ..core.database import Database
from ..core.erpnext_client import ERPNextClient
from ..core.device_manager import DeviceManager
from ..services.autostart import AutostartService
from .styles import apply_stylesheet, apply_custom_scrollbar, detect_system_theme, COLORS_LIGHT, COLORS_DARK

class LiveLogHandler(QObject, logging.Handler):
    """Custom logging handler that emits signals for live log display."""
    
    log_message = pyqtSignal(str)  # Emits formatted log message
    
    def __init__(self):
        QObject.__init__(self)
        logging.Handler.__init__(self)
        self.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    
    def emit(self, record):
        """Emit log record as formatted message."""
        try:
            msg = self.format(record)
            self.log_message.emit(msg)
        except Exception:
            self.handleError(record)


class ConnectionTestWorker(QObject):
    """Worker to test connections in background thread."""
    
    # Signals
    device_result = pyqtSignal(bool, str)  # success, message
    erpnext_result = pyqtSignal(bool, str)  # success, message
    finished = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        self.test_type = None
        self.device_ip = None
        self.device_port = None
        self.erpnext_params = None
    
    def test_device(self):
        """Test device connection."""
        try:
            dm = DeviceManager()
            success = dm.test_connection(self.device_ip, self.device_port, timeout=10)
            msg = f"Successfully connected to device at {self.device_ip}:{self.device_port}" if success else f"Failed to connect to device at {self.device_ip}:{self.device_port}"
            self.device_result.emit(success, msg)
        except Exception as e:
            self.device_result.emit(False, str(e))
        finally:
            self.finished.emit()
    
    def test_erpnext(self):
        """Test ERPNext connection."""
        try:
            api_key, api_secret, url, version = self.erpnext_params
            client = ERPNextClient(api_key, api_secret, url, version)
            success, message = client.test_connection()
            self.erpnext_result.emit(success, message)
        except Exception as e:
            self.erpnext_result.emit(False, str(e))
        finally:
            self.finished.emit()


class PillTabWidget(QWidget):
    """Custom pill-shaped button tab widget."""
    
    currentChanged = pyqtSignal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._buttons = []
        self._button_group = QButtonGroup(self)
        self._stack = QStackedWidget()
        self._current_index = 0
        
        # Get theme colors
        from ..core.database import Database
        import os
        theme = 'light'
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    theme = detect_system_theme()
                elif theme_mode == 'dark':
                    theme = 'dark'
        except Exception:
            theme = detect_system_theme()
        
        self.colors = COLORS_DARK if theme == 'dark' else COLORS_LIGHT
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup the pill tab widget UI."""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Outer container with scroll area and arrows
        tab_bar_widget = QWidget()
        tab_bar_layout = QHBoxLayout(tab_bar_widget)
        tab_bar_layout.setContentsMargins(0, 0, 0, 0)
        tab_bar_layout.setSpacing(0)
        
        # Left arrow button (hidden by default)
        self.left_arrow = QPushButton("◀")
        self.left_arrow.setFixedWidth(30)
        self.left_arrow.setFixedHeight(40)
        self.left_arrow.setVisible(False)
        self.left_arrow.clicked.connect(self._scroll_left)
        self.left_arrow.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                font-size: 16px;
                color: #666666;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        tab_bar_layout.addWidget(self.left_arrow)
        
        # Scroll area for buttons
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)  # Allow widget to resize
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll_area.setMinimumHeight(40)  # Ensure scroll area has minimum height
        scroll_area.setMaximumHeight(40)  # Fixed height for pill container
        
        # Container for pill buttons
        button_container = QWidget()
        button_container.setObjectName("pillTabContainer")
        button_container.setMinimumHeight(40)
        button_layout = QHBoxLayout(button_container)
        button_layout.setContentsMargins(2, 2, 2, 2)
        button_layout.setSpacing(4)
        
        # Style the container - use border_light if available, otherwise use a light gray
        # Set fixed height for pill shape (40px to accommodate 32px buttons + 4px padding top/bottom)
        bg_color = self.colors.get('border_light', self.colors.get('border', '#f0f0f0'))
        button_container.setStyleSheet(f"""
            QWidget#pillTabContainer {{
                background-color: {bg_color};
                border-radius: 20px;
                border: none;
            }}
        """)
        
        scroll_area.setWidget(button_container)
        tab_bar_layout.addWidget(scroll_area, 1)
        
        # Right arrow button (hidden by default)
        self.right_arrow = QPushButton("▶")
        self.right_arrow.setFixedWidth(30)
        self.right_arrow.setFixedHeight(40)
        self.right_arrow.setVisible(False)
        self.right_arrow.clicked.connect(self._scroll_right)
        self.right_arrow.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                font-size: 16px;
                color: #666666;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
        tab_bar_layout.addWidget(self.right_arrow)
        
        self.button_container = button_container
        self.button_layout = button_layout
        self.scroll_area = scroll_area
        
        layout.addWidget(tab_bar_widget)
        layout.addWidget(self._stack, 1)
        
        # Connect resize event to check if arrows are needed
        self.scroll_area.installEventFilter(self)
        button_container.installEventFilter(self)
    
    def addTab(self, widget, label):
        """Add a tab with the given widget and label."""
        index = self._stack.addWidget(widget)
        
        # Create pill button
        button = QPushButton(label)
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        # Set fixed height for consistent pill shape - height will be determined by padding + font
        # We'll set it after styling to ensure proper sizing
        
        # Style the button
        self._update_button_style(button, False)
        
        # Force button to have proper height for pill shape
        button.setMinimumHeight(32)
        button.setMaximumHeight(32)
        
        # Connect button
        button.clicked.connect(lambda checked, idx=index: self._on_button_clicked(idx))
        self._button_group.addButton(button, index)
        
        self.button_layout.addWidget(button)
        self._buttons.append(button)
        
        # Select first tab by default
        if index == 0:
            button.setChecked(True)
            self._update_button_style(button, True)
            self._stack.setCurrentIndex(0)
            self._current_index = 0
        
        # Check if arrows are needed after adding button
        QTimer.singleShot(10, self._check_overflow)
        
        return index
    
    def _on_button_clicked(self, index):
        """Handle button click."""
        if index != self._current_index:
            # Update previous button style
            if self._current_index < len(self._buttons):
                self._update_button_style(self._buttons[self._current_index], False)
            
            # Update new button style
            if index < len(self._buttons):
                self._update_button_style(self._buttons[index], True)
            
            self._current_index = index
            self._stack.setCurrentIndex(index)
            self.currentChanged.emit(index)
    
    def _update_button_style(self, button, selected):
        """Update button style based on selection state."""
        # Get colors with fallbacks
        primary = self.colors.get('primary', '#186f74')
        primary_light = self.colors.get('primary_light', '#2a8f96')
        surface = self.colors.get('surface', '#ffffff')
        text_secondary = self.colors.get('text_secondary', '#666666')
        text_primary = self.colors.get('text_primary', '#1a1a1a')
        border = self.colors.get('border', '#e0e0e0')
        
        # Use 16px border-radius (half of 32px height) for perfect pill shape
        # Fixed height ensures consistent pill shape
        if selected:
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: {primary};
                    color: {surface};
                    border: none;
                    border-radius: 16px;
                    padding: 0px 16px;
                    font-weight: 600;
                    font-size: 13px;
                    height: 32px;
                }}
                QPushButton:hover {{
                    background-color: {primary_light};
                }}
            """)
        else:
            button.setStyleSheet(f"""
                QPushButton {{
                    background-color: transparent;
                    color: {text_secondary};
                    border: none;
                    border-radius: 16px;
                    padding: 0px 16px;
                    font-weight: 400;
                    font-size: 13px;
                    height: 32px;
                }}
                QPushButton:hover {{
                    background-color: {border};
                    color: {text_primary};
                }}
            """)
    
    def setCurrentIndex(self, index):
        """Set the current tab index."""
        if 0 <= index < len(self._buttons):
            self._buttons[index].click()
    
    def currentIndex(self):
        """Get the current tab index."""
        return self._current_index
    
    def widget(self, index):
        """Get the widget at the given index."""
        return self._stack.widget(index)
    
    def _scroll_left(self):
        """Scroll tabs to the left."""
        scrollbar = self.scroll_area.horizontalScrollBar()
        scrollbar.setValue(scrollbar.value() - 100)
        self._update_arrow_visibility()
    
    def _scroll_right(self):
        """Scroll tabs to the right."""
        scrollbar = self.scroll_area.horizontalScrollBar()
        scrollbar.setValue(scrollbar.value() + 100)
        self._update_arrow_visibility()
    
    def _update_arrow_visibility(self):
        """Update arrow visibility based on scroll position."""
        scrollbar = self.scroll_area.horizontalScrollBar()
        can_scroll_left = scrollbar.value() > 0
        can_scroll_right = scrollbar.value() < scrollbar.maximum()
        
        self.left_arrow.setVisible(can_scroll_left)
        self.right_arrow.setVisible(can_scroll_right)
    
    def eventFilter(self, obj, event):
        """Filter events to detect resize and update arrow visibility."""
        if event.type() == event.Type.Resize:
            # Use QTimer to delay check until layout is updated
            QTimer.singleShot(10, self._check_overflow)
        return super().eventFilter(obj, event)
    
    def _check_overflow(self):
        """Check if buttons overflow and update arrow visibility."""
        scrollbar = self.scroll_area.horizontalScrollBar()
        needs_scrolling = scrollbar.maximum() > 0
        
        if needs_scrolling:
            # Show right arrow if we can scroll right
            self.right_arrow.setVisible(scrollbar.value() < scrollbar.maximum())
            # Show left arrow if we can scroll left
            self.left_arrow.setVisible(scrollbar.value() > 0)
        else:
            # Hide both arrows if no scrolling needed
            self.left_arrow.setVisible(False)
            self.right_arrow.setVisible(False)


class SettingsWidget(QWidget):
    """Settings widget with tabbed interface (for embedding in main window)."""
    
    # Signals
    settings_saved = pyqtSignal()
    appearance_changed = pyqtSignal(bool)  # True if restart required (zoom changed)
    
    def __init__(self, db: Database, parent=None):
        """
        Initialize settings widget.
        
        Args:
            db: Database instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.db = db
        self.device_manager = DeviceManager()
        apply_stylesheet(self)
        
        # Live log handler
        self.live_log_handler = None
        self.live_log_enabled = False
        
        # Debounce timers for text fields (save after 800ms of no typing)
        self._erpnext_save_timer = QTimer(self)
        self._erpnext_save_timer.setSingleShot(True)
        self._erpnext_save_timer.timeout.connect(self._save_erpnext_settings)
        
        self._sync_save_timer = QTimer(self)
        self._sync_save_timer.setSingleShot(True)
        self._sync_save_timer.timeout.connect(self._save_sync_settings)
        
        self._advanced_save_timer = QTimer(self)
        self._advanced_save_timer.setSingleShot(True)
        self._advanced_save_timer.timeout.connect(self._save_advanced_settings)
        
        # Debounce timers for checkboxes (save after 300ms delay for better responsiveness)
        self._general_save_timer = QTimer(self)
        self._general_save_timer.setSingleShot(True)
        self._general_save_timer.timeout.connect(self._save_general_settings)
        
        self._sync_checkbox_timer = QTimer(self)
        self._sync_checkbox_timer.setSingleShot(True)
        self._sync_checkbox_timer.timeout.connect(self._save_sync_settings)
        
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        # Reduced margins for better space utilization
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Create custom pill tab widget
        self.tabs = PillTabWidget(self)
        layout.addWidget(self.tabs)
        
        # General Tab (first tab) - wrapped in scroll area
        general_content = self._create_general_tab()
        self.general_tab = self._wrap_in_scroll_area(general_content)
        self.tabs.addTab(self.general_tab, "General")
        
        # ERPNext Tab
        erpnext_content = self._create_erpnext_tab()
        self.erpnext_tab = self._wrap_in_scroll_area(erpnext_content)
        self.tabs.addTab(self.erpnext_tab, "ERPNext")
        
        # Devices Tab
        devices_content = self._create_devices_tab()
        self.devices_tab = self._wrap_in_scroll_area(devices_content)
        self.tabs.addTab(self.devices_tab, "Devices")
        
        # Sync Tab
        sync_content = self._create_sync_tab()
        self.sync_tab = self._wrap_in_scroll_area(sync_content)
        self.tabs.addTab(self.sync_tab, "Sync")
        
        # Advanced Tab - wrapped in scroll area
        advanced_content = self._create_advanced_tab()
        self.advanced_tab = self._wrap_in_scroll_area(advanced_content)
        self.tabs.addTab(self.advanced_tab, "Advanced")
        
        # Connect tab change to disable live log when leaving settings
        self.tabs.currentChanged.connect(self._on_tab_changed)
        
        # Connect all controls to auto-save (must be after all tabs are created)
        self._connect_auto_save()
    
    def _create_general_tab(self) -> QWidget:
        """Create general settings tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # === Startup & Behavior Section ===
        startup_group = QGroupBox("Startup && Behavior")
        startup_form = QFormLayout()
        startup_form.setSpacing(15)
        
        # Auto start at startup
        self.autostart_check = QCheckBox("Start SyncNext when system starts")
        self.autostart_check.setToolTip("Automatically launch SyncNext when you log in")
        startup_form.addRow("", self.autostart_check)
        
        # Check current autostart status
        self.autostart_service = AutostartService("syncnext")
        self.autostart_check.setChecked(self.autostart_service.is_service_installed())
        
        # Close behavior
        self.close_behavior_combo = QComboBox()
        self.close_behavior_combo.addItem("Minimize to System Tray", "minimize")
        self.close_behavior_combo.addItem("Quit Application", "quit")
        self.close_behavior_combo.addItem("Ask Every Time", "ask")
        self.close_behavior_combo.setToolTip("What happens when you close the main window")
        startup_form.addRow("On Close:", self.close_behavior_combo)
        
        startup_group.setLayout(startup_form)
        layout.addWidget(startup_group)
        
        # === Appearance Section ===
        appearance_group = QGroupBox("Appearance")
        appearance_form = QFormLayout()
        appearance_form.setSpacing(15)
        
        # Theme mode
        self.theme_mode_combo = QComboBox()
        self.theme_mode_combo.addItem("Auto (Follow System)", "auto")
        self.theme_mode_combo.addItem("Light", "light")
        self.theme_mode_combo.addItem("Dark", "dark")
        self.theme_mode_combo.setToolTip("Choose the overall theme mode")
        self.theme_mode_combo.currentIndexChanged.connect(self._on_theme_mode_changed)
        appearance_form.addRow("Theme Mode:", self.theme_mode_combo)
        
        # Preferred color theme for Light mode
        self.light_theme_combo = QComboBox()
        self.light_theme_combo.addItem("Light", "light")
        self.light_theme_combo.addItem("Darkly (Coming soon...)", "darkly")
        # Disable darkly option (index 1)
        model = self.light_theme_combo.model()
        item = model.item(1)
        if item:
            item.setEnabled(False)
        self.light_theme_combo.setToolTip("Color theme to use in Light mode")
        appearance_form.addRow("Light Theme:", self.light_theme_combo)
        
        # Preferred color theme for Dark mode
        self.dark_theme_combo = QComboBox()
        self.dark_theme_combo.addItem("Dark", "dark")
        self.dark_theme_combo.addItem("Darkly (Coming soon...)", "darkly")
        # Disable darkly option (index 1)
        model = self.dark_theme_combo.model()
        item = model.item(1)
        if item:
            item.setEnabled(False)
        self.dark_theme_combo.setToolTip("Color theme to use in Dark mode")
        appearance_form.addRow("Dark Theme:", self.dark_theme_combo)
        
        # Connect to handle disabled items
        self.light_theme_combo.currentIndexChanged.connect(self._on_light_theme_changed)
        self.dark_theme_combo.currentIndexChanged.connect(self._on_dark_theme_changed)
        
        # HiDPI / Zoom level
        zoom_layout = QHBoxLayout()
        zoom_layout.setContentsMargins(0, 0, 0, 0)
        zoom_layout.setSpacing(10)
        
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(50)
        self.zoom_slider.setMaximum(200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.zoom_slider.setTickInterval(25)
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        # Set a compact fixed width for the slider
        self.zoom_slider.setFixedWidth(150)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setMinimumWidth(50)
        
        zoom_layout.addWidget(self.zoom_slider)
        zoom_layout.addWidget(self.zoom_label)
        
        zoom_widget = QWidget()
        zoom_widget.setLayout(zoom_layout)
        appearance_form.addRow("UI Scale:", zoom_widget)
        
        # Note about zoom
        zoom_note = QLabel("Note: UI scaling requires application restart to take effect")
        zoom_note.setWordWrap(True)  # Allow text to wrap to multiple lines
        zoom_note.setStyleSheet("color: #666; font-size: 11px;")
        appearance_form.addRow("", zoom_note)
        
        appearance_group.setLayout(appearance_form)
        layout.addWidget(appearance_group)
        
        layout.addStretch()
        return widget
    
    def _on_theme_mode_changed(self, index: int):
        """Handle theme mode change."""
        mode = self.theme_mode_combo.currentData()
        # Enable/disable theme combos based on mode
        self.light_theme_combo.setEnabled(mode in ['auto', 'light'])
        self.dark_theme_combo.setEnabled(mode in ['auto', 'dark'])
    
    def _on_light_theme_changed(self, index: int):
        """Handle light theme change - prevent selecting disabled items."""
        if index == 1:  # Darkly option (disabled)
            self.light_theme_combo.setCurrentIndex(0)  # Revert to Light
        else:
            self._save_general_settings()
    
    def _on_dark_theme_changed(self, index: int):
        """Handle dark theme change - prevent selecting disabled items."""
        if index == 1:  # Darkly option (disabled)
            self.dark_theme_combo.setCurrentIndex(0)  # Revert to Dark
        else:
            self._save_general_settings()
    
    def _on_zoom_changed(self, value: int):
        """Handle zoom slider change."""
        self.zoom_label.setText(f"{value}%")
    
    def _create_erpnext_tab(self) -> QWidget:
        """Create ERPNext configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        # Group box
        group = QGroupBox("ERPNext Connection")
        form = QFormLayout()
        form.setSpacing(15)
        
        # API Key
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setPlaceholderText("Enter API Key")
        form.addRow("API Key:", self.api_key_edit)
        
        # API Secret
        self.api_secret_edit = QLineEdit()
        self.api_secret_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_secret_edit.setPlaceholderText("Enter API Secret")
        form.addRow("API Secret:", self.api_secret_edit)
        
        # URL
        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://erp.example.com/")
        form.addRow("ERPNext URL:", self.url_edit)
        
        # Version
        self.version_spin = QSpinBox()
        self.version_spin.setMinimum(12)
        self.version_spin.setMaximum(20)
        self.version_spin.setValue(15)
        form.addRow("ERPNext Version:", self.version_spin)
        
        group.setLayout(form)
        layout.addWidget(group)
        
        # Test Connection Button
        self.test_erpnext_btn = QPushButton("Test Connection")
        self.test_erpnext_btn.clicked.connect(self._test_erpnext_connection)
        layout.addWidget(self.test_erpnext_btn)
        
        layout.addStretch()
        return widget
    
    def _create_devices_tab(self) -> QWidget:
        """Create devices configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(15)
        
        # Buttons
        btn_layout = QHBoxLayout()
        self.add_device_btn = QPushButton("Add Device")
        self.add_device_btn.clicked.connect(self._add_device)
        btn_layout.addWidget(self.add_device_btn)
        
        self.edit_device_btn = QPushButton("Edit Device")
        self.edit_device_btn.clicked.connect(self._edit_device)
        btn_layout.addWidget(self.edit_device_btn)
        
        self.delete_device_btn = QPushButton("Delete Device")
        self.delete_device_btn.setProperty("class", "error")
        self.delete_device_btn.clicked.connect(self._delete_device)
        btn_layout.addWidget(self.delete_device_btn)
        
        self.test_device_btn = QPushButton("Test Connection")
        self.test_device_btn.clicked.connect(self._test_device_connection)
        btn_layout.addWidget(self.test_device_btn)
        
        btn_layout.addStretch()
        layout.addLayout(btn_layout)
        
        # Devices Table
        self.devices_table = QTableWidget()
        self.devices_table.setColumnCount(7)
        self.devices_table.setHorizontalHeaderLabels([
            "ID", "Name", "IP", "Port", "Latitude", "Longitude", "Punch Direction"
        ])
        # Set columns to resize to contents
        header = self.devices_table.horizontalHeader()
        # All columns resize to content
        for col in range(7):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.devices_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.devices_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        # Apply custom scrollbar
        self._apply_custom_scrollbar_to_widget(self.devices_table)
        layout.addWidget(self.devices_table)
        
        self._refresh_devices_table()
        return widget
    
    def _create_sync_tab(self) -> QWidget:
        """Create sync configuration tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        group = QGroupBox("Sync Settings")
        form = QFormLayout()
        form.setSpacing(15)
        
        # Pull Frequency
        self.frequency_spin = QSpinBox()
        self.frequency_spin.setMinimum(1)
        self.frequency_spin.setMaximum(1440)  # Max 24 hours
        self.frequency_spin.setValue(15)
        self.frequency_spin.setSuffix(" minutes")
        form.addRow("Sync Frequency:", self.frequency_spin)
        
        # Auto Sync
        self.auto_sync_check = QCheckBox("Enable Auto Sync")
        self.auto_sync_check.setChecked(True)
        form.addRow("", self.auto_sync_check)
        
        # Import Start Date
        self.import_date_edit = QLineEdit()
        self.import_date_edit.setPlaceholderText("YYYYMMDD (e.g., 20240101) or leave empty")
        date_regex = QRegularExpression(r'^\d{8}$|^$')
        date_validator = QRegularExpressionValidator(date_regex)
        self.import_date_edit.setValidator(date_validator)
        form.addRow("Import Start Date:", self.import_date_edit)
        
        group.setLayout(form)
        layout.addWidget(group)
        
        layout.addStretch()
        return widget
    
    def _create_advanced_tab(self) -> QWidget:
        """Create advanced settings tab."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setSpacing(20)
        
        group = QGroupBox("Advanced Settings")
        form = QFormLayout()
        form.setSpacing(15)
        
        # Log Directory
        self.log_dir_edit = QLineEdit()
        self.log_dir_edit.setPlaceholderText("logs")
        form.addRow("Log Directory:", self.log_dir_edit)
        
        # Allowed Exceptions
        self.exception_check_1 = QCheckBox("Ignore: Employee Not Found")
        self.exception_check_1.setChecked(True)
        form.addRow("", self.exception_check_1)
        
        self.exception_check_2 = QCheckBox("Ignore: Employee Inactive")
        self.exception_check_2.setChecked(True)
        form.addRow("", self.exception_check_2)
        
        self.exception_check_3 = QCheckBox("Ignore: Duplicate Check-in")
        self.exception_check_3.setChecked(True)
        form.addRow("", self.exception_check_3)
        
        group.setLayout(form)
        layout.addWidget(group)
        
        # Live Log Section
        live_log_group = QGroupBox()
        live_log_group.setTitle("")  # Remove default title
        live_log_layout = QVBoxLayout()
        live_log_layout.setSpacing(10)
        live_log_layout.setContentsMargins(10, 10, 10, 10)  # Consistent padding
        
        # Header with checkbox, title, and export button
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(10)
        
        # Checkbox on the left side
        self.live_log_check = QCheckBox()
        self.live_log_check.toggled.connect(self._on_live_log_toggled)
        header_layout.addWidget(self.live_log_check)
        
        # Title label (after checkbox)
        title_label = QLabel("Live Log")
        title_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()  # Push export button to the right
        
        # Export button (store as instance variable for show/hide)
        self.export_log_btn = QPushButton("Export Log")
        self.export_log_btn.clicked.connect(self._export_log)
        self.export_log_btn.setVisible(False)  # Hidden by default
        header_layout.addWidget(self.export_log_btn)
        
        live_log_layout.addLayout(header_layout)
        
        # Log display widget (using QTextEdit for syntax coloring)
        self.live_log_display = QTextEdit()
        self.live_log_display.setReadOnly(True)
        self.live_log_display.setPlaceholderText("Live log will appear here when enabled...")
        # Don't set minimum height when hidden - will be set when enabled
        self.live_log_display.setMinimumHeight(0)
        # Use monospace font for better log readability
        font = QFont("Courier", 9)
        self.live_log_display.setFont(font)
        # Store max lines for manual limiting (QTextEdit doesn't have setMaximumBlockCount)
        self.live_log_max_lines = 1000
        self.live_log_display.setVisible(False)  # Hidden by default
        self.live_log_display.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)  # Don't take space when hidden
        
        # Apply custom scrollbar to QTextEdit
        from ..core.database import Database
        import os
        theme = 'light'
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    theme = detect_system_theme()
                elif theme_mode == 'dark':
                    theme = 'dark'
        except Exception:
            theme = detect_system_theme()
        apply_custom_scrollbar(self.live_log_display, theme)
        
        live_log_layout.addWidget(self.live_log_display, 1)  # Add stretch factor to expand
        
        live_log_group.setLayout(live_log_layout)
        # Don't add stretch factor when collapsed - only expand when enabled
        layout.addWidget(live_log_group)
        
        return widget
    
    def _apply_custom_scrollbar_to_widget(self, widget):
        """Apply custom scrollbar to a widget (table, text edit, etc.)."""
        from ..core.database import Database
        import os
        
        theme = 'light'
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    theme = detect_system_theme()
                elif theme_mode == 'dark':
                    theme = 'dark'
        except Exception:
            theme = detect_system_theme()
        
        apply_custom_scrollbar(widget, theme)
    
    def _wrap_in_scroll_area(self, widget: QWidget) -> QScrollArea:
        """Wrap a widget in a scroll area for scrollable content with custom rounded scrollbars."""
        scroll_area = QScrollArea()
        scroll_area.setWidget(widget)
        scroll_area.setWidgetResizable(True)  # Allow widget to resize, but show scrollbar when needed
        scroll_area.setFrameShape(QScrollArea.Shape.NoFrame)  # Remove border
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        
        # Get current theme
        from ..core.database import Database
        import os
        
        theme = 'light'
        try:
            db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
            if os.path.exists(db_path):
                db = Database(db_path)
                theme_mode = db.get_config('theme_mode', 'auto')
                if theme_mode == 'auto':
                    theme = detect_system_theme()
                elif theme_mode == 'dark':
                    theme = 'dark'
        except Exception:
            theme = detect_system_theme()
        
        # Apply custom scrollbar globally
        apply_custom_scrollbar(scroll_area, theme)
        
        return scroll_area
    
    def _refresh_devices_table(self):
        """Refresh devices table from database."""
        devices = self.db.get_all_devices()
        self.devices_table.setRowCount(len(devices))
        
        for row, device in enumerate(devices):
            self.devices_table.setItem(row, 0, QTableWidgetItem(device.get('id', '')))
            self.devices_table.setItem(row, 1, QTableWidgetItem(device.get('name', '')))
            self.devices_table.setItem(row, 2, QTableWidgetItem(device.get('ip', '')))
            self.devices_table.setItem(row, 3, QTableWidgetItem(str(device.get('port', 4370))))
            self.devices_table.setItem(row, 4, QTableWidgetItem(str(device.get('latitude', ''))))
            self.devices_table.setItem(row, 5, QTableWidgetItem(str(device.get('longitude', ''))))
            self.devices_table.setItem(row, 6, QTableWidgetItem(device.get('punch_direction', 'None')))
        
        # Resize columns to fit content
        self.devices_table.resizeColumnsToContents()
    
    def _add_device(self):
        """Show dialog to add new device."""
        from .settings_window import DeviceDialog
        dialog = DeviceDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            device = dialog.get_device()
            if self.db.add_device(device):
                self._refresh_devices_table()
                QMessageBox.information(self, "Success", "Device added successfully")
            else:
                QMessageBox.warning(self, "Error", "Failed to add device")
    
    def _edit_device(self):
        """Edit selected device."""
        from .settings_window import DeviceDialog
        row = self.devices_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Please select a device to edit")
            return
        
        device_id = self.devices_table.item(row, 0).text()
        device = self.db.get_device(device_id)
        if not device:
            QMessageBox.warning(self, "Error", "Device not found")
            return
        
        dialog = DeviceDialog(self, device)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            updated_device = dialog.get_device()
            if self.db.add_device(updated_device):  # add_device does INSERT OR REPLACE
                self._refresh_devices_table()
                QMessageBox.information(self, "Success", "Device updated successfully")
            else:
                QMessageBox.warning(self, "Error", "Failed to update device")
    
    def _delete_device(self):
        """Delete selected device."""
        row = self.devices_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Please select a device to delete")
            return
        
        device_id = self.devices_table.item(row, 0).text()
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Are you sure you want to delete device '{device_id}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.db.delete_device(device_id):
                self._refresh_devices_table()
                QMessageBox.information(self, "Success", "Device deleted successfully")
            else:
                QMessageBox.warning(self, "Error", "Failed to delete device")
    
    def _test_device_connection(self):
        """Test connection to selected device (async)."""
        row = self.devices_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Please select a device to test")
            return
        
        ip = self.devices_table.item(row, 2).text()
        port = int(self.devices_table.item(row, 3).text() or 4370)
        
        self.test_device_btn.setEnabled(False)
        self.test_device_btn.setText("Testing...")
        
        # Run in background thread
        self._test_thread = QThread()
        self._test_worker = ConnectionTestWorker()
        self._test_worker.device_ip = ip
        self._test_worker.device_port = port
        self._test_worker.moveToThread(self._test_thread)
        
        self._test_thread.started.connect(self._test_worker.test_device)
        self._test_worker.device_result.connect(self._on_device_test_result)
        self._test_worker.finished.connect(self._cleanup_test_thread)
        
        self._test_thread.start()
    
    def _on_device_test_result(self, success: bool, message: str):
        """Handle device test result."""
        self.test_device_btn.setEnabled(True)
        self.test_device_btn.setText("Test Connection")
        
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.warning(self, "Failed", message)
    
    def _test_erpnext_connection(self):
        """Test ERPNext connection (async)."""
        api_key = self.api_key_edit.text()
        api_secret = self.api_secret_edit.text()
        url = self.url_edit.text()
        version = self.version_spin.value()
        
        if not api_key or not api_secret or not url:
            QMessageBox.warning(self, "Missing Fields", "Please fill in all ERPNext fields")
            return
        
        self.test_erpnext_btn.setEnabled(False)
        self.test_erpnext_btn.setText("Testing...")
        
        # Run in background thread
        self._test_thread = QThread()
        self._test_worker = ConnectionTestWorker()
        self._test_worker.erpnext_params = (api_key, api_secret, url, version)
        self._test_worker.moveToThread(self._test_thread)
        
        self._test_thread.started.connect(self._test_worker.test_erpnext)
        self._test_worker.erpnext_result.connect(self._on_erpnext_test_result)
        self._test_worker.finished.connect(self._cleanup_test_thread)
        
        self._test_thread.start()
    
    def _on_erpnext_test_result(self, success: bool, message: str):
        """Handle ERPNext test result."""
        self.test_erpnext_btn.setEnabled(True)
        self.test_erpnext_btn.setText("Test Connection")
        
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.warning(self, "Connection Failed", message)
    
    def _cleanup_test_thread(self):
        """Clean up test thread."""
        if hasattr(self, '_test_thread') and self._test_thread:
            self._test_thread.quit()
            self._test_thread.wait()
            self._test_thread = None
            self._test_worker = None
    
    def _load_settings(self):
        """Load settings from database."""
        # General settings
        close_behavior = self.db.get_config('close_behavior', 'minimize')
        idx = self.close_behavior_combo.findData(close_behavior)
        if idx >= 0:
            self.close_behavior_combo.setCurrentIndex(idx)
        
        theme_mode = self.db.get_config('theme_mode', 'auto')
        idx = self.theme_mode_combo.findData(theme_mode)
        if idx >= 0:
            self.theme_mode_combo.setCurrentIndex(idx)
        
        light_theme = self.db.get_config('light_theme', 'light')
        idx = self.light_theme_combo.findData(light_theme)
        if idx >= 0 and idx != 1:  # Don't select disabled darkly option
            self.light_theme_combo.setCurrentIndex(idx)
        else:
            self.light_theme_combo.setCurrentIndex(0)  # Default to Light
        
        dark_theme = self.db.get_config('dark_theme', 'dark')
        idx = self.dark_theme_combo.findData(dark_theme)
        if idx >= 0 and idx != 1:  # Don't select disabled darkly option
            self.dark_theme_combo.setCurrentIndex(idx)
        else:
            self.dark_theme_combo.setCurrentIndex(0)  # Default to Dark
        
        zoom_level = int(self.db.get_config('zoom_level', '100'))
        self.zoom_slider.setValue(zoom_level)
        self.zoom_label.setText(f"{zoom_level}%")
        
        # Update style combo states based on theme mode
        self._on_theme_mode_changed(0)
        
        # ERPNext settings
        self.api_key_edit.setText(self.db.get_config('erpnext_api_key', ''))
        self.api_secret_edit.setText(self.db.get_config('erpnext_api_secret', ''))
        self.url_edit.setText(self.db.get_config('erpnext_url', ''))
        version = int(self.db.get_config('erpnext_version', '15'))
        self.version_spin.setValue(version)
        
        # Sync settings
        frequency = int(self.db.get_config('sync_frequency', '15'))
        self.frequency_spin.setValue(frequency)
        auto_sync = self.db.get_config('auto_sync', 'true') == 'true'
        self.auto_sync_check.setChecked(auto_sync)
        self.import_date_edit.setText(self.db.get_config('import_start_date', ''))
        
        # Advanced settings
        self.log_dir_edit.setText(self.db.get_config('log_directory', 'logs'))
        exceptions = self.db.get_config('allowed_exceptions', '1,2,3').split(',')
        self.exception_check_1.setChecked('1' in exceptions)
        self.exception_check_2.setChecked('2' in exceptions)
        self.exception_check_3.setChecked('3' in exceptions)
    
    def _connect_auto_save(self):
        """Connect all setting controls to auto-save on change."""
        # General settings - use debounced saves for checkboxes
        self.close_behavior_combo.currentIndexChanged.connect(self._save_general_settings)
        self.theme_mode_combo.currentIndexChanged.connect(self._save_general_settings)
        # Note: light/dark theme combos are connected via _on_light_theme_changed/_on_dark_theme_changed
        # which will call _save_general_settings after preventing disabled selection
        self.zoom_slider.valueChanged.connect(self._save_general_settings)
        self.autostart_check.toggled.connect(self._debounce_general_save)
        
        # ERPNext settings - use debounced saves for text fields
        self.api_key_edit.textChanged.connect(self._debounce_erpnext_save)
        self.api_secret_edit.textChanged.connect(self._debounce_erpnext_save)
        self.url_edit.textChanged.connect(self._debounce_erpnext_save)
        self.version_spin.valueChanged.connect(self._save_erpnext_settings)  # Immediate save for spinbox
        
        # Sync settings - use debounced saves for text fields and checkboxes
        self.frequency_spin.valueChanged.connect(self._save_sync_settings)
        self.auto_sync_check.toggled.connect(self._debounce_sync_checkbox)
        self.import_date_edit.textChanged.connect(self._debounce_sync_save)
        
        # Advanced settings - use debounced saves for text fields and checkboxes
        self.log_dir_edit.textChanged.connect(self._debounce_advanced_save)
        self.exception_check_1.toggled.connect(self._debounce_advanced_save)
        self.exception_check_2.toggled.connect(self._debounce_advanced_save)
        self.exception_check_3.toggled.connect(self._debounce_advanced_save)
    
    def _debounce_erpnext_save(self):
        """Debounce ERPNext settings save - restarts timer on each keystroke."""
        self._erpnext_save_timer.stop()
        self._erpnext_save_timer.start(800)  # 800ms delay
    
    def _debounce_sync_save(self):
        """Debounce sync settings save - restarts timer on each keystroke."""
        self._sync_save_timer.stop()
        self._sync_save_timer.start(800)  # 800ms delay
    
    def _debounce_advanced_save(self):
        """Debounce advanced settings save - restarts timer on each keystroke or checkbox toggle."""
        self._advanced_save_timer.stop()
        self._advanced_save_timer.start(300)  # 300ms delay for checkboxes (faster than text)
    
    def _debounce_general_save(self):
        """Debounce general settings save for checkbox - restarts timer on toggle."""
        self._general_save_timer.stop()
        self._general_save_timer.start(300)  # 300ms delay for checkboxes
    
    def _debounce_sync_checkbox(self):
        """Debounce sync settings save for checkbox - restarts timer on toggle."""
        self._sync_checkbox_timer.stop()
        self._sync_checkbox_timer.start(300)  # 300ms delay for checkboxes
    
    def _save_general_settings(self):
        """Save general settings automatically."""
        # Track if zoom changed (requires restart)
        old_zoom = int(self.db.get_config('zoom_level', '100'))
        new_zoom = self.zoom_slider.value()
        zoom_changed = old_zoom != new_zoom
        
        # Track if theme changed (can be applied immediately)
        old_theme_mode = self.db.get_config('theme_mode', 'auto')
        old_light_theme = self.db.get_config('light_theme', 'light')
        old_dark_theme = self.db.get_config('dark_theme', 'dark')
        
        new_theme_mode = self.theme_mode_combo.currentData()
        new_light_theme = self.light_theme_combo.currentData()
        new_dark_theme = self.dark_theme_combo.currentData()
        
        theme_changed = (old_theme_mode != new_theme_mode or 
                        old_light_theme != new_light_theme or 
                        old_dark_theme != new_dark_theme)
        
        # Save General settings
        self.db.set_config('close_behavior', self.close_behavior_combo.currentData())
        self.db.set_config('theme_mode', new_theme_mode)
        self.db.set_config('light_theme', new_light_theme)
        self.db.set_config('dark_theme', new_dark_theme)
        self.db.set_config('zoom_level', str(new_zoom))
        
        # Handle autostart service
        autostart_enabled = self.autostart_check.isChecked()
        currently_installed = self.autostart_service.is_service_installed()
        
        if autostart_enabled and not currently_installed:
            success, msg = self.autostart_service.install_service()
            if not success:
                QMessageBox.warning(self, "Autostart", f"Failed to enable autostart: {msg}")
        elif not autostart_enabled and currently_installed:
            success, msg = self.autostart_service.uninstall_service()
            if not success:
                QMessageBox.warning(self, "Autostart", f"Failed to disable autostart: {msg}")
        
        # Emit signals
        self.settings_saved.emit()
        
        # Notify about appearance changes
        if zoom_changed:
            self.appearance_changed.emit(True)  # Restart required
            # Note: Restart notification removed - user can see the note below the slider
        elif theme_changed:
            # Theme changes can be applied immediately
            self.appearance_changed.emit(False)
    
    def _save_erpnext_settings(self):
        """Save ERPNext settings automatically."""
        self.db.set_config('erpnext_api_key', self.api_key_edit.text())
        self.db.set_config('erpnext_api_secret', self.api_secret_edit.text())
        self.db.set_config('erpnext_url', self.url_edit.text())
        self.db.set_config('erpnext_version', str(self.version_spin.value()))
        self.settings_saved.emit()
    
    def _save_sync_settings(self):
        """Save sync settings automatically."""
        self.db.set_config('sync_frequency', str(self.frequency_spin.value()))
        self.db.set_config('auto_sync', 'true' if self.auto_sync_check.isChecked() else 'false')
        self.db.set_config('import_start_date', self.import_date_edit.text())
        self.settings_saved.emit()
    
    def _save_advanced_settings(self):
        """Save advanced settings automatically."""
        self.db.set_config('log_directory', self.log_dir_edit.text())
        exceptions = []
        if self.exception_check_1.isChecked():
            exceptions.append('1')
        if self.exception_check_2.isChecked():
            exceptions.append('2')
        if self.exception_check_3.isChecked():
            exceptions.append('3')
        self.db.set_config('allowed_exceptions', ','.join(exceptions))
        self.settings_saved.emit()
    
    def _on_live_log_toggled(self, enabled: bool):
        """Handle live log toggle."""
        self.live_log_enabled = enabled
        
        # Show/hide display and export button based on enabled state
        if hasattr(self, 'live_log_display'):
            self.live_log_display.setVisible(enabled)
            # Adjust size policy and minimum height - when hidden, don't take up space
            if enabled:
                self.live_log_display.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
                self.live_log_display.setMinimumHeight(200)
            else:
                self.live_log_display.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)
                self.live_log_display.setMinimumHeight(0)
        
        if hasattr(self, 'export_log_btn'):
            self.export_log_btn.setVisible(enabled)
        
        # Update parent layout to adjust size
        if hasattr(self, 'live_log_display'):
            parent = self.live_log_display.parent()
            if parent:
                parent.updateGeometry()
                # Also update the group box
                group_box = parent.parent()
                if group_box:
                    group_box.updateGeometry()
        
        if enabled:
            # Enable live log
            self._enable_live_log()
        else:
            # Disable live log
            self._disable_live_log()
    
    def _enable_live_log(self):
        """Enable live log display."""
        if self.live_log_handler is None:
            # Create and add custom log handler
            self.live_log_handler = LiveLogHandler()
            self.live_log_handler.log_message.connect(self._append_log_message)
            
            # Add handler to root logger to capture all logs
            root_logger = logging.getLogger()
            root_logger.addHandler(self.live_log_handler)
            
            # Load recent log entries from file
            self._load_recent_logs()
    
    def _disable_live_log(self):
        """Disable live log display."""
        if self.live_log_handler:
            # Remove handler from root logger
            root_logger = logging.getLogger()
            root_logger.removeHandler(self.live_log_handler)
            self.live_log_handler = None
    
    def _append_log_message(self, message: str):
        """Append log message to display widget with syntax coloring."""
        if self.live_log_enabled and hasattr(self, 'live_log_display'):
            # Determine color based on log level
            color = self._get_log_color(message)
            
            # Format message with color
            formatted_message = f'<span style="color: {color};">{self._escape_html(message)}</span><br>'
            
            # Append formatted message
            self.live_log_display.insertHtml(formatted_message)
            
            # Limit number of blocks (QTextEdit doesn't have setMaximumBlockCount)
            document = self.live_log_display.document()
            if document.blockCount() > self.live_log_max_lines:
                cursor = QTextCursor(document)
                cursor.movePosition(QTextCursor.MoveOperation.Start)
                # Delete blocks until we're under the limit
                blocks_to_remove = document.blockCount() - self.live_log_max_lines
                for _ in range(blocks_to_remove):
                    cursor.movePosition(QTextCursor.MoveOperation.NextBlock, 
                                      QTextCursor.MoveMode.KeepAnchor)
                cursor.removeSelectedText()
            
            # Auto-scroll to bottom
            scrollbar = self.live_log_display.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
    def _get_log_color(self, message: str) -> str:
        """Get color for log message based on log level."""
        message_upper = message.upper()
        if '[ERROR]' in message_upper or '[CRITICAL]' in message_upper:
            return '#ff4444'  # Red for errors
        elif '[WARNING]' in message_upper or '[WARN]' in message_upper:
            return '#ff8800'  # Orange for warnings
        elif '[INFO]' in message_upper:
            return '#4488ff'  # Blue for info
        elif '[DEBUG]' in message_upper:
            return '#888888'  # Gray for debug
        else:
            return '#000000'  # Black for unknown/default
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters."""
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;')
                   .replace("'", '&#39;'))
    
    def _load_recent_logs(self):
        """Load recent log entries from log file with syntax coloring."""
        try:
            from pathlib import Path
            log_file = Path(__file__).parent.parent.parent / 'syncnext.log'
            if log_file.exists():
                # Read last 100 lines
                with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.readlines()
                    recent_lines = lines[-100:] if len(lines) > 100 else lines
                    
                    # Format each line with color
                    formatted_lines = []
                    for line in recent_lines:
                        color = self._get_log_color(line)
                        escaped_line = self._escape_html(line.rstrip('\n\r'))
                        formatted_lines.append(f'<span style="color: {color};">{escaped_line}</span>')
                    
                    # Set formatted HTML content
                    self.live_log_display.setHtml('<br>'.join(formatted_lines))
                    
                    # Scroll to bottom
                    scrollbar = self.live_log_display.verticalScrollBar()
                    scrollbar.setValue(scrollbar.maximum())
        except Exception as e:
            if hasattr(self, 'live_log_display'):
                error_msg = self._escape_html(f"Error loading log file: {e}")
                self.live_log_display.setHtml(f'<span style="color: #ff4444;">{error_msg}</span>')
    
    def _export_log(self):
        """Export live log content to a file."""
        if not hasattr(self, 'live_log_display'):
            return
        
        # Get log content (plain text without HTML formatting)
        log_content = self.live_log_display.toPlainText()
        
        if not log_content.strip():
            QMessageBox.information(
                self,
                "Export Log",
                "No log content to export."
            )
            return
        
        # Generate default filename with timestamp
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_filename = f"syncnext_log_{timestamp}.log"
        
        # Open file dialog to choose save location
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Log",
            default_filename,
            "Log Files (*.log);;Text Files (*.txt);;All Files (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(log_content)
                QMessageBox.information(
                    self,
                    "Export Log",
                    f"Log exported successfully to:\n{file_path}"
                )
            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Export Error",
                    f"Failed to export log:\n{str(e)}"
                )
    
    def _on_tab_changed(self, index: int):
        """Handle tab change - disable live log when leaving settings."""
        # Get current tab widget
        current_tab = self.tabs.widget(index)
        
        # If not on Advanced tab, disable live log
        if current_tab != self.advanced_tab:
            if self.live_log_enabled and hasattr(self, 'live_log_check'):
                self.live_log_check.setChecked(False)
                self._disable_live_log()