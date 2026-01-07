"""
Background sync service running in a separate thread.
"""
from PyQt6.QtCore import QThread, pyqtSignal
import logging
import time
from datetime import datetime
from typing import Dict, Any
from ..core.database import Database
from ..core.sync_service import SyncService
from ..core.erpnext_client import ERPNextClient


logger = logging.getLogger(__name__)


class BackgroundSyncService(QThread):
    """Background sync service thread."""
    
    # Signals
    progress = pyqtSignal(int, int, str)  # current, total, device_id
    sync_completed = pyqtSignal(dict)  # results dictionary
    sync_started = pyqtSignal()
    error_occurred = pyqtSignal(str)  # error message
    
    def __init__(self, db: Database, parent=None):
        """
        Initialize background sync service.
        
        Args:
            db: Database instance
            parent: Parent widget
        """
        super().__init__(parent)
        self.db = db
        self.sync_service = SyncService(db)
        self.running = False
        self.auto_sync_enabled = False
        self.sync_frequency = 15  # minutes
        self.last_sync_time = None
        self.realtime_connections = {}  # Store real-time event connections
        self.use_realtime = True  # Try to use real-time events when auto sync is enabled
    
    def set_erpnext_client(self, client: ERPNextClient):
        """Set ERPNext client."""
        self.sync_service.set_erpnext_client(client)
    
    def set_auto_sync(self, enabled: bool):
        """Set auto sync enabled state."""
        self.auto_sync_enabled = enabled
        logger.info(f"Auto sync {'enabled' if enabled else 'disabled'}")
    
    def set_sync_frequency(self, minutes: int):
        """Set sync frequency in minutes."""
        self.sync_frequency = minutes
        logger.info(f"Sync frequency set to {minutes} minutes")
    
    def set_progress_callback(self):
        """Set progress callback."""
        self.sync_service.set_progress_callback(self._on_progress)
    
    def _on_progress(self, current: int, total: int, device_id: str):
        """Handle progress update."""
        self.progress.emit(current, total, device_id)
    
    def start_service(self):
        """Start the background service."""
        if not self.running:
            self.running = True
            self.set_progress_callback()
            self.start()
            logger.info("Background sync service started")
    
    def stop_service(self):
        """Stop the background service."""
        self.running = False
        logger.info("Background sync service stopping...")
        # Clean up real-time connections
        self._cleanup_realtime_connections()
        # Don't wait - terminate immediately if still running
        if self.isRunning():
            self.terminate()  # Force terminate instead of waiting
            self.wait(100)  # Wait max 100ms for termination
    
    def run(self):
        """Main service loop."""
        logger.info("Background sync service thread started")
        
        while self.running:
            try:
                # Check if auto sync is enabled
                if not self.auto_sync_enabled:
                    # Clean up real-time connections if auto sync is disabled
                    self._cleanup_realtime_connections()
                    time.sleep(10)  # Check every 10 seconds
                    continue
                
                # Try to use real-time sync if enabled
                if self.use_realtime:
                    if not self.realtime_connections:
                        # Setup real-time event connections
                        self._setup_realtime_sync()
                    
                    # Keep connections alive and poll for new attendance
                    # Note: pyzk's reg_event() doesn't support callbacks directly
                    # So we poll the connection periodically for new attendance records
                    if self.realtime_connections:
                        self._poll_realtime_attendance()
                    
                    # Sleep for a short interval before checking again
                    time.sleep(10)  # Check every 10 seconds for new attendance
                    continue
                
                # Fallback to polling mode
                # Check if it's time to sync
                should_sync = False
                if self.last_sync_time is None:
                    should_sync = True
                else:
                    elapsed = (datetime.now() - self.last_sync_time).total_seconds() / 60
                    if elapsed >= self.sync_frequency:
                        should_sync = True
                
                if should_sync:
                    self._perform_sync()
                    self.last_sync_time = datetime.now()
                
                # Sleep for 1 minute before checking again
                time.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in background sync service: {e}")
                self.error_occurred.emit(str(e))
                # Fall back to polling if real-time fails
                if self.use_realtime:
                    logger.warning("Real-time sync failed, falling back to polling")
                    self.use_realtime = False
                    self._cleanup_realtime_connections()
                time.sleep(60)  # Wait before retrying
    
    def _setup_realtime_sync(self):
        """Setup real-time event connections for all devices."""
        devices = self.db.get_all_devices()
        if not devices:
            logger.warning("No devices configured for real-time sync")
            return
        
        from ..core.device_manager import DeviceManager
        device_manager = DeviceManager()
        
        for device in devices:
            device_id = device['id']
            ip = device['ip']
            port = device.get('port', 4370)
            
            try:
                # Create callback for this device
                def make_callback(dev_id, dev_config):
                    def on_attendance_event(attendance_dict):
                        """Handle real-time attendance event."""
                        try:
                            logger.info(f"Real-time attendance event from device {dev_id}: {attendance_dict}")
                            # Process and sync this single attendance record
                            self._process_realtime_attendance(dev_config, attendance_dict)
                        except Exception as e:
                            logger.error(f"Error processing real-time attendance: {e}")
                    return on_attendance_event
                
                callback = make_callback(device_id, device)
                
                # Register for real-time events
                conn = device_manager.register_realtime_events(
                    ip=ip,
                    port=port,
                    callback=callback
                )
                
                if conn:
                    self.realtime_connections[device_id] = {
                        'connection': conn,
                        'device': device,
                        'device_manager': device_manager
                    }
                    logger.info(f"Real-time sync enabled for device {device_id} at {ip}:{port}")
                    # Notify health monitor about updated connections
                    self._update_health_monitor_connections()
                else:
                    logger.warning(f"Failed to register real-time events for device {device_id}, will use polling")
                    self.use_realtime = False
                    
            except Exception as e:
                logger.error(f"Error setting up real-time sync for device {device_id}: {e}")
                self.use_realtime = False
        
        if not self.realtime_connections:
            logger.warning("No real-time connections established, falling back to polling")
            self.use_realtime = False
    
    def _process_realtime_attendance(self, device: Dict[str, Any], attendance_dict: Dict[str, Any]):
        """Process a single real-time attendance record."""
        try:
            # Process and sync this attendance record immediately
            result = self.sync_service.process_and_sync_device(
                device=device,
                attendance_logs=[attendance_dict],
                force_sync=False
            )
            
            # Emit progress signal
            if result.get('total', 0) > 0:
                self.progress.emit(1, 1, device['id'])
            
            logger.info(f"Real-time sync completed for device {device['id']}: {result}")
            
        except Exception as e:
            logger.error(f"Error processing real-time attendance: {e}")
            self.error_occurred.emit(str(e))
    
    def _poll_realtime_attendance(self):
        """Poll real-time connections for new attendance records."""
        for device_id, conn_info in list(self.realtime_connections.items()):
            try:
                conn = conn_info['connection']
                device = conn_info['device']
                
                # Check if connection is still alive
                if not conn:
                    # Connection might be dead, remove it
                    logger.warning(f"Real-time connection for device {device_id} appears to be dead")
                    self._cleanup_device_connection(device_id)
                    continue
                
                # Get new attendance records since last check
                # We'll track the last attendance timestamp to only get new ones
                # For now, get all attendance and filter by timestamp
                try:
                    # Get attendance records
                    attendances = conn.get_attendance()
                    
                    # Filter for records from the last few minutes (real-time window)
                    from datetime import datetime, timedelta
                    cutoff_time = datetime.now() - timedelta(minutes=5)
                    
                    new_attendances = [
                        att for att in attendances 
                        if att.timestamp >= cutoff_time
                    ]
                    
                    # Process new attendance records
                    for att in new_attendances:
                        attendance_dict = {
                            'user_id': str(att.user_id),
                            'uid': getattr(att, 'uid', None),
                            'timestamp': att.timestamp,
                            'punch': getattr(att, 'punch', None),
                            'status': getattr(att, 'status', None)
                        }
                        
                        # Call the stored callback if available
                        if hasattr(conn, '_syncnext_callback'):
                            try:
                                conn._syncnext_callback(attendance_dict)
                            except Exception as e:
                                logger.error(f"Error in real-time callback for device {device_id}: {e}")
                        else:
                            # Fallback: process directly
                            self._process_realtime_attendance(device, attendance_dict)
                            
                except Exception as e:
                    logger.error(f"Error polling attendance from device {device_id}: {e}")
                    # Connection might be dead, remove it
                    self._cleanup_device_connection(device_id)
                    
            except Exception as e:
                logger.error(f"Error in real-time polling for device {device_id}: {e}")
                self._cleanup_device_connection(device_id)
    
    def _cleanup_device_connection(self, device_id: str):
        """Clean up a single device's real-time connection."""
        if device_id in self.realtime_connections:
            conn_info = self.realtime_connections[device_id]
            conn = conn_info.get('connection')
            device_manager = conn_info.get('device_manager')
            
            if conn and device_manager:
                try:
                    device_manager.disconnect_device(conn)
                except:
                    pass
            
            del self.realtime_connections[device_id]
            logger.info(f"Cleaned up real-time connection for device {device_id}")
            # Notify health monitor about updated connections
            self._update_health_monitor_connections()
    
    def _cleanup_realtime_connections(self):
        """Clean up all real-time event connections."""
        for device_id, conn_info in self.realtime_connections.items():
            try:
                conn = conn_info.get('connection')
                device_manager = conn_info.get('device_manager')
                if conn and device_manager:
                    device_manager.disconnect_device(conn)
                    logger.info(f"Disconnected real-time connection for device {device_id}")
            except Exception as e:
                logger.error(f"Error disconnecting real-time connection for device {device_id}: {e}")
        
        self.realtime_connections.clear()
        # Notify health monitor about updated connections
        self._update_health_monitor_connections()
    
    def _update_health_monitor_connections(self):
        """Update health monitor with current real-time connections."""
        # This will be set by main.py after health_monitor is created
        if hasattr(self, '_health_monitor_ref') and self._health_monitor_ref:
            self._health_monitor_ref.set_realtime_connections(self.realtime_connections)
    
    def set_health_monitor(self, health_monitor):
        """Set reference to health monitor for connection updates."""
        self._health_monitor_ref = health_monitor
        # Update immediately
        self._update_health_monitor_connections()
    
    def _perform_sync(self):
        """Perform sync operation."""
        try:
            logger.info("Starting background sync...")
            self.sync_started.emit()
            
            results = self.sync_service.sync_all_devices()
            
            logger.info(f"Sync completed: {results}")
            self.sync_completed.emit(results)
            
        except Exception as e:
            logger.error(f"Error during sync: {e}")
            self.error_occurred.emit(str(e))
    
    def sync_now(self):
        """Trigger immediate sync."""
        if self.running:
            logger.info("Manual sync requested")
            self._perform_sync()
        else:
            logger.warning("Cannot sync: service not running")
