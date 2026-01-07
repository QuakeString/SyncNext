"""
Settings widget for embedding in main window (not a dialog).
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget,
                             QLabel, QLineEdit, QPushButton, QSpinBox,
                             QCheckBox, QTableWidget, QTableWidgetItem, QMessageBox,
                             QDoubleSpinBox, QGroupBox, QFormLayout, QDialog,
                             QComboBox, QSlider, QStyleFactory, QHeaderView)
from PyQt6.QtCore import Qt, pyqtSignal, QRegularExpression, QThread, QObject
from PyQt6.QtGui import QRegularExpressionValidator
from ..core.database import Database
from ..core.erpnext_client import ERPNextClient
from ..core.device_manager import DeviceManager
from ..services.autostart import AutostartService
from .styles import apply_stylesheet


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
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        # Reduced margins for better space utilization
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
        # General Tab (first tab)
        self.general_tab = self._create_general_tab()
        self.tabs.addTab(self.general_tab, "General")
        
        # ERPNext Tab
        self.erpnext_tab = self._create_erpnext_tab()
        self.tabs.addTab(self.erpnext_tab, "ERPNext")
        
        # Devices Tab
        self.devices_tab = self._create_devices_tab()
        self.tabs.addTab(self.devices_tab, "Devices")
        
        # Sync Tab
        self.sync_tab = self._create_sync_tab()
        self.tabs.addTab(self.sync_tab, "Sync")
        
        # Advanced Tab
        self.advanced_tab = self._create_advanced_tab()
        self.tabs.addTab(self.advanced_tab, "Advanced")
        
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
        appearance_form.addRow("Light Mode Color Theme:", self.light_theme_combo)
        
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
        appearance_form.addRow("Dark Mode Color Theme:", self.dark_theme_combo)
        
        # Connect to handle disabled items
        self.light_theme_combo.currentIndexChanged.connect(self._on_light_theme_changed)
        self.dark_theme_combo.currentIndexChanged.connect(self._on_dark_theme_changed)
        
        # HiDPI / Zoom level
        zoom_layout = QHBoxLayout()
        self.zoom_slider = QSlider(Qt.Orientation.Horizontal)
        self.zoom_slider.setMinimum(50)
        self.zoom_slider.setMaximum(200)
        self.zoom_slider.setValue(100)
        self.zoom_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.zoom_slider.setTickInterval(25)
        self.zoom_slider.valueChanged.connect(self._on_zoom_changed)
        
        self.zoom_label = QLabel("100%")
        self.zoom_label.setMinimumWidth(50)
        
        zoom_layout.addWidget(self.zoom_slider)
        zoom_layout.addWidget(self.zoom_label)
        
        zoom_widget = QWidget()
        zoom_widget.setLayout(zoom_layout)
        appearance_form.addRow("UI Scale:", zoom_widget)
        
        # Note about zoom
        zoom_note = QLabel("Note: UI scaling requires application restart to take effect")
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
        
        layout.addStretch()
        return widget
    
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
        # General settings
        self.close_behavior_combo.currentIndexChanged.connect(self._save_general_settings)
        self.theme_mode_combo.currentIndexChanged.connect(self._save_general_settings)
        # Note: light/dark theme combos are connected via _on_light_theme_changed/_on_dark_theme_changed
        # which will call _save_general_settings after preventing disabled selection
        self.zoom_slider.valueChanged.connect(self._save_general_settings)
        self.autostart_check.toggled.connect(self._save_general_settings)
        
        # ERPNext settings
        self.api_key_edit.textChanged.connect(self._save_erpnext_settings)
        self.api_secret_edit.textChanged.connect(self._save_erpnext_settings)
        self.url_edit.textChanged.connect(self._save_erpnext_settings)
        self.version_spin.valueChanged.connect(self._save_erpnext_settings)
        
        # Sync settings
        self.frequency_spin.valueChanged.connect(self._save_sync_settings)
        self.auto_sync_check.toggled.connect(self._save_sync_settings)
        self.import_date_edit.textChanged.connect(self._save_sync_settings)
        
        # Advanced settings
        self.log_dir_edit.textChanged.connect(self._save_advanced_settings)
        self.exception_check_1.toggled.connect(self._save_advanced_settings)
        self.exception_check_2.toggled.connect(self._save_advanced_settings)
        self.exception_check_3.toggled.connect(self._save_advanced_settings)
    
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
            QMessageBox.information(
                self, 
                "Restart Required",
                "UI scaling changes require restarting the application to take effect."
            )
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
