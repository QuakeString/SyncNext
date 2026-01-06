"""
Card components for status display.
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QFrame)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QObject
from ..core.health_monitor import HealthMonitor


class HealthCheckWorker(QObject):
    """Worker to perform health checks in background thread."""
    
    # Signals
    server_status_ready = pyqtSignal(str)  # status
    device_status_ready = pyqtSignal(int, int)  # online_count, total_count
    check_complete = pyqtSignal()
    
    def __init__(self, health_monitor: HealthMonitor, db):
        super().__init__()
        self.health_monitor = health_monitor
        self.db = db
    
    def check_health(self):
        """Perform all health checks."""
        try:
            # Clear cache to force fresh check
            self.health_monitor.clear_cache()
            
            # Check server
            server_status = self.health_monitor.check_server_health()
            self.server_status_ready.emit(server_status)
            
            # Check devices
            devices = self.db.get_all_devices()
            online_count = 0
            for device in devices:
                device_id = device.get('id')
                ip = device.get('ip')
                port = device.get('port', 4370)
                if device_id and ip:
                    status = self.health_monitor.check_device_health(device_id, ip, port)
                    if status == HealthMonitor.STATUS_ONLINE:
                        online_count += 1
            
            self.device_status_ready.emit(online_count, len(devices))
            
        except Exception as e:
            print(f"Health check error: {e}")
        finally:
            self.check_complete.emit()


class StatusCard(QWidget):
    """Status card showing server and device health."""
    
    def __init__(self, health_monitor: HealthMonitor, db, parent=None):
        """Initialize status card."""
        super().__init__(parent)
        self.health_monitor = health_monitor
        self.db = db
        self._worker = None
        self._thread = None
        self._is_checking = False
        self._setup_ui()
        # Load initial cached status (if available)
        self._load_cached_status()
    
    def _setup_ui(self):
        """Setup UI components."""
        self.setObjectName("statusCard")
        # Enable background painting for QWidget with stylesheets
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        title = QLabel("Status")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        
        # Server status
        server_layout = QHBoxLayout()
        server_layout.setSpacing(10)
        
        server_label = QLabel("Server:")
        server_layout.addWidget(server_label)
        
        self.server_status = QLabel("Unknown")
        self.server_status.setObjectName("statusIndicator")
        self.server_status.setProperty("status", "unknown")
        server_layout.addWidget(self.server_status)
        
        server_layout.addStretch()
        layout.addLayout(server_layout)
        
        # Device status
        device_layout = QHBoxLayout()
        device_layout.setSpacing(10)
        
        device_label = QLabel("Devices:")
        device_layout.addWidget(device_label)
        
        self.device_status = QLabel("Unknown")
        self.device_status.setObjectName("statusIndicator")
        device_layout.addWidget(self.device_status)
        
        device_layout.addStretch()
        layout.addLayout(device_layout)
        
        # Refresh button
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.setObjectName("cardButton")
        self.refresh_btn.clicked.connect(self.refresh)
        layout.addWidget(self.refresh_btn)
    
    def _load_cached_status(self):
        """Load cached status values if available, otherwise trigger initial check."""
        # Server status from cache
        server_status = self.health_monitor.get_server_status()
        if server_status == HealthMonitor.STATUS_UNKNOWN:
            # No cache exists, trigger initial check in background
            # Use QTimer to avoid blocking initialization
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(100, self.refresh)
        else:
            # Use cached status
            if server_status == HealthMonitor.STATUS_ONLINE:
                self.server_status.setText("Online")
                self.server_status.setProperty("status", "online")
            elif server_status == HealthMonitor.STATUS_OFFLINE:
                self.server_status.setText("Offline")
                self.server_status.setProperty("status", "offline")
            else:
                self.server_status.setText("Unknown")
                self.server_status.setProperty("status", "unknown")
            
            self.server_status.style().unpolish(self.server_status)
            self.server_status.style().polish(self.server_status)
        
        # Device status from cache
        devices = self.db.get_all_devices()
        if devices:
            online_count = 0
            for device in devices:
                device_id = device.get('id')
                if device_id:
                    status = self.health_monitor.get_device_status(device_id)
                    if status == HealthMonitor.STATUS_ONLINE:
                        online_count += 1
            self.device_status.setText(f"{online_count}/{len(devices)} online")
        else:
            self.device_status.setText("No devices configured")
    
    def refresh(self):
        """Refresh status information asynchronously (silently in background)."""
        if self._is_checking:
            return  # Already checking
        
        self._is_checking = True
        # Don't disable button or show "Checking..." - just check silently in background
        
        # Create worker and thread
        self._thread = QThread()
        self._worker = HealthCheckWorker(self.health_monitor, self.db)
        self._worker.moveToThread(self._thread)
        
        # Connect signals
        self._thread.started.connect(self._worker.check_health)
        self._worker.server_status_ready.connect(self._on_server_status)
        self._worker.device_status_ready.connect(self._on_device_status)
        self._worker.check_complete.connect(self._on_check_complete)
        
        # Start thread
        self._thread.start()
    
    def _on_server_status(self, status: str):
        """Handle server status result."""
        if status == HealthMonitor.STATUS_ONLINE:
            self.server_status.setText("Online")
            self.server_status.setProperty("status", "online")
        elif status == HealthMonitor.STATUS_OFFLINE:
            self.server_status.setText("Offline")
            self.server_status.setProperty("status", "offline")
        else:
            self.server_status.setText("Unknown")
            self.server_status.setProperty("status", "unknown")
        
        self.server_status.style().unpolish(self.server_status)
        self.server_status.style().polish(self.server_status)
    
    def _on_device_status(self, online_count: int, total_count: int):
        """Handle device status result."""
        if total_count > 0:
            self.device_status.setText(f"{online_count}/{total_count} online")
        else:
            self.device_status.setText("No devices configured")
    
    def _on_check_complete(self):
        """Handle check completion."""
        self._is_checking = False
        
        # Clean up thread
        if self._thread:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
    
    def update_status(self):
        """Update status (called by timer)."""
        self.refresh()
    


class AutoSyncCard(QWidget):
    """Auto Sync card showing sync status and controls."""
    
    # Signal emitted when auto sync is toggled
    auto_sync_toggled = pyqtSignal(bool)
    
    def __init__(self, parent=None):
        """Initialize auto sync card."""
        super().__init__(parent)
        self._setup_ui()
    
    def _setup_ui(self):
        """Setup UI components."""
        self.setObjectName("autoSyncCard")
        # Enable background painting for QWidget with stylesheets
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # Title
        title = QLabel("Auto Sync")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        
        # Status
        self.status_label = QLabel("Status: Off")
        layout.addWidget(self.status_label)
        
        # Last sync info
        self.last_sync_label = QLabel("Last sync: Never")
        layout.addWidget(self.last_sync_label)
        
        # Buttons row
        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)
        
        # Toggle button
        self.toggle_btn = QPushButton("Enable Auto Sync")
        self.toggle_btn.setObjectName("cardButton")
        self.toggle_btn.setCheckable(True)
        self.toggle_btn.clicked.connect(self._on_toggle)
        buttons_layout.addWidget(self.toggle_btn)
        
        # Sync now button
        self.sync_now_btn = QPushButton("Sync Now")
        self.sync_now_btn.setObjectName("cardButton")
        buttons_layout.addWidget(self.sync_now_btn)
        
        layout.addLayout(buttons_layout)
    
    def _on_toggle(self):
        """Handle toggle button click."""
        enabled = self.toggle_btn.isChecked()
        self.toggle_btn.setText("Disable Auto Sync" if enabled else "Enable Auto Sync")
        self.status_label.setText(f"Status: {'On' if enabled else 'Off'}")
        self.auto_sync_toggled.emit(enabled)
    
    def set_auto_sync(self, enabled: bool):
        """Set auto sync state."""
        self.toggle_btn.setChecked(enabled)
        self.toggle_btn.setText("Disable Auto Sync" if enabled else "Enable Auto Sync")
        self.status_label.setText(f"Status: {'On' if enabled else 'Off'}")
    
    def set_last_sync(self, last_sync_text: str):
        """Set last sync information."""
        self.last_sync_label.setText(f"Last sync: {last_sync_text}")
    
