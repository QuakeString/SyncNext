"""
Settings window for configuring ERPNext, devices, and sync options.
"""
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTabWidget,
                             QWidget, QLabel, QLineEdit, QPushButton, QSpinBox,
                             QCheckBox, QTableWidget, QTableWidgetItem, QMessageBox,
                             QDoubleSpinBox, QComboBox, QGroupBox, QFormLayout)
from PyQt6.QtCore import Qt, pyqtSignal, QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator, QIntValidator, QDoubleValidator
import re
from ..core.database import Database
from ..core.erpnext_client import ERPNextClient
from ..core.device_manager import DeviceManager
from .styles import apply_stylesheet


class SettingsWindow(QDialog):
    """Settings dialog with tabbed interface."""
    
    # Signals
    settings_saved = pyqtSignal()
    
    def __init__(self, db: Database, parent=None):
        """
        Initialize settings window.
        
        Args:
            db: Database instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.db = db
        self.device_manager = DeviceManager()
        self.setWindowTitle("SyncNext Settings")
        self.setMinimumSize(700, 600)
        apply_stylesheet(self)
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self):
        """Setup UI components."""
        layout = QVBoxLayout(self)
        
        # Create tab widget
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        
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
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self._save_settings)
        button_layout.addWidget(self.save_btn)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setProperty("class", "outline")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        layout.addLayout(button_layout)
    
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
        test_btn = QPushButton("Test Connection")
        test_btn.clicked.connect(self._test_erpnext_connection)
        layout.addWidget(test_btn)
        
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
    
    def _add_device(self):
        """Show dialog to add new device."""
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
        """Test connection to selected device."""
        row = self.devices_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "No Selection", "Please select a device to test")
            return
        
        ip = self.devices_table.item(row, 2).text()
        port = int(self.devices_table.item(row, 3).text() or 4370)
        
        self.test_device_btn.setEnabled(False)
        self.test_device_btn.setText("Testing...")
        
        # Test in a separate thread would be better, but for simplicity:
        success = self.device_manager.test_connection(ip, port, timeout=10)
        
        self.test_device_btn.setEnabled(True)
        self.test_device_btn.setText("Test Connection")
        
        if success:
            QMessageBox.information(self, "Success", f"Successfully connected to device at {ip}:{port}")
        else:
            QMessageBox.warning(self, "Failed", f"Failed to connect to device at {ip}:{port}")
    
    def _test_erpnext_connection(self):
        """Test ERPNext connection."""
        api_key = self.api_key_edit.text()
        api_secret = self.api_secret_edit.text()
        url = self.url_edit.text()
        version = self.version_spin.value()
        
        if not api_key or not api_secret or not url:
            QMessageBox.warning(self, "Missing Fields", "Please fill in all ERPNext fields")
            return
        
        self.save_btn.setEnabled(False)
        self.save_btn.setText("Testing...")
        
        client = ERPNextClient(api_key, api_secret, url, version)
        success, message = client.test_connection()
        
        self.save_btn.setEnabled(True)
        self.save_btn.setText("Save")
        
        if success:
            QMessageBox.information(self, "Success", message)
        else:
            QMessageBox.warning(self, "Connection Failed", message)
    
    def _load_settings(self):
        """Load settings from database."""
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
    
    def _save_settings(self):
        """Save settings to database."""
        # Save ERPNext settings
        self.db.set_config('erpnext_api_key', self.api_key_edit.text())
        self.db.set_config('erpnext_api_secret', self.api_secret_edit.text())
        self.db.set_config('erpnext_url', self.url_edit.text())
        self.db.set_config('erpnext_version', str(self.version_spin.value()))
        
        # Save sync settings
        self.db.set_config('sync_frequency', str(self.frequency_spin.value()))
        self.db.set_config('auto_sync', 'true' if self.auto_sync_check.isChecked() else 'false')
        self.db.set_config('import_start_date', self.import_date_edit.text())
        
        # Save advanced settings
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
        self.accept()


class DeviceDialog(QDialog):
    """Dialog for adding/editing a device."""
    
    def __init__(self, parent=None, device=None):
        """
        Initialize device dialog.
        
        Args:
            parent: Parent widget
            device: Existing device data (for editing)
        """
        super().__init__(parent)
        self.device = device
        self.setWindowTitle("Add Device" if not device else "Edit Device")
        self.setMinimumWidth(400)
        apply_stylesheet(self)
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI."""
        layout = QVBoxLayout(self)
        
        form = QFormLayout()
        form.setSpacing(15)
        
        # Device ID
        self.id_edit = QLineEdit()
        self.id_edit.setPlaceholderText("e.g., DEVICE_001")
        if self.device:
            self.id_edit.setText(self.device.get('id', ''))
            self.id_edit.setEnabled(False)  # Don't allow changing ID
        form.addRow("Device ID *:", self.id_edit)
        
        # Name
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Device Name")
        if self.device:
            self.name_edit.setText(self.device.get('name', ''))
        form.addRow("Name:", self.name_edit)
        
        # IP Address
        self.ip_edit = QLineEdit()
        self.ip_edit.setPlaceholderText("192.168.1.100")
        ip_regex = QRegularExpression(r'^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$')
        ip_validator = QRegularExpressionValidator(ip_regex)
        self.ip_edit.setValidator(ip_validator)
        if self.device:
            self.ip_edit.setText(self.device.get('ip', ''))
        form.addRow("IP Address *:", self.ip_edit)
        
        # Port
        self.port_spin = QSpinBox()
        self.port_spin.setMinimum(1)
        self.port_spin.setMaximum(65535)
        self.port_spin.setValue(self.device.get('port', 4370) if self.device else 4370)
        form.addRow("Port:", self.port_spin)
        
        # Latitude
        self.lat_spin = QDoubleSpinBox()
        self.lat_spin.setMinimum(-90.0)
        self.lat_spin.setMaximum(90.0)
        self.lat_spin.setDecimals(6)
        if self.device and self.device.get('latitude'):
            self.lat_spin.setValue(self.device.get('latitude'))
        form.addRow("Latitude:", self.lat_spin)
        
        # Longitude
        self.lon_spin = QDoubleSpinBox()
        self.lon_spin.setMinimum(-180.0)
        self.lon_spin.setMaximum(180.0)
        self.lon_spin.setDecimals(6)
        if self.device and self.device.get('longitude'):
            self.lon_spin.setValue(self.device.get('longitude'))
        form.addRow("Longitude:", self.lon_spin)
        
        # Punch Direction
        self.punch_combo = QComboBox()
        self.punch_combo.addItems(["None", "IN", "OUT", "AUTO"])
        if self.device:
            punch_dir = self.device.get('punch_direction') or "None"
            index = self.punch_combo.findText(punch_dir)
            if index >= 0:
                self.punch_combo.setCurrentIndex(index)
        form.addRow("Punch Direction:", self.punch_combo)
        
        # Clear on Fetch
        self.clear_check = QCheckBox()
        if self.device:
            self.clear_check.setChecked(self.device.get('clear_on_fetch', False))
        form.addRow("Clear on Fetch:", self.clear_check)
        
        layout.addLayout(form)
        
        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setProperty("class", "outline")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        
        layout.addLayout(btn_layout)
    
    def get_device(self) -> dict:
        """Get device data from form."""
        punch_dir = self.punch_combo.currentText()
        if punch_dir == "None":
            punch_dir = None
        
        return {
            'id': self.id_edit.text().strip(),
            'name': self.name_edit.text().strip() or None,
            'ip': self.ip_edit.text().strip(),
            'port': self.port_spin.value(),
            'latitude': self.lat_spin.value() if self.lat_spin.value() != 0.0 else None,
            'longitude': self.lon_spin.value() if self.lon_spin.value() != 0.0 else None,
            'punch_direction': punch_dir,
            'clear_on_fetch': self.clear_check.isChecked()
        }
    
    def accept(self):
        """Validate and accept."""
        if not self.id_edit.text().strip():
            QMessageBox.warning(self, "Validation", "Device ID is required")
            return
        
        if not self.ip_edit.text().strip():
            QMessageBox.warning(self, "Validation", "IP Address is required")
            return
        
        super().accept()
