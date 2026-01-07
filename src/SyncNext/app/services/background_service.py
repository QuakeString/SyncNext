"""
Background sync service running in a separate thread.
"""
from PyQt6.QtCore import QThread, pyqtSignal
import logging
import time
from datetime import datetime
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
        self.wait(5000)  # Wait up to 5 seconds for thread to finish
    
    def run(self):
        """Main service loop."""
        logger.info("Background sync service thread started")
        
        while self.running:
            try:
                # Check if auto sync is enabled
                if not self.auto_sync_enabled:
                    time.sleep(10)  # Check every 10 seconds
                    continue
                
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
                time.sleep(60)  # Wait before retrying
    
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
