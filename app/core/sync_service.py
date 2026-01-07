"""
Sync service for fetching attendance from devices and syncing to ERPNext.
Refactored from erpnext_sync.py with SQLite integration.
"""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Callable, Tuple
from .database import Database
from .device_manager import DeviceManager
from .erpnext_client import ERPNextClient


logger = logging.getLogger(__name__)


# Error messages that can be ignored
EMPLOYEE_NOT_FOUND_ERROR = "No Employee found for the given employee field value"
EMPLOYEE_INACTIVE_ERROR = "Transactions cannot be created for an Inactive Employee"
DUPLICATE_CHECKIN_ERROR = "This employee already has a log with the same timestamp"
LOCATION_REQUIRED_ERROR = "Latitude and longitude values are required for checking in"


class SyncService:
    """Service for syncing attendance data between devices and ERPNext."""
    
    def __init__(self, db: Database):
        """
        Initialize sync service.
        
        Args:
            db: Database instance
        """
        self.db = db
        self.device_manager = DeviceManager()
        self.erpnext_client: Optional[ERPNextClient] = None
        self.allowed_exceptions = [
            EMPLOYEE_NOT_FOUND_ERROR,
            EMPLOYEE_INACTIVE_ERROR,
            DUPLICATE_CHECKIN_ERROR,
            LOCATION_REQUIRED_ERROR
        ]
        self.device_punch_values_IN = [0, 4]
        self.device_punch_values_OUT = [1, 5]
        self.progress_callback: Optional[Callable] = None
    
    def set_erpnext_client(self, client: ERPNextClient):
        """Set ERPNext client."""
        self.erpnext_client = client
    
    def set_progress_callback(self, callback: Callable):
        """Set progress callback function."""
        self.progress_callback = callback
    
    def _report_progress(self, current: int, total: int, device_id: str):
        """Report progress if callback is set."""
        if self.progress_callback:
            self.progress_callback(current, total, device_id)
    
    def _is_allowed_error(self, error_message: str) -> bool:
        """Check if error message is in allowed exceptions list."""
        if not error_message:
            return False
        error_lower = error_message.lower()
        for allowed in self.allowed_exceptions:
            if allowed.lower() in error_lower:
                return True
        return False
    
    def fetch_attendance_from_device(self, device: Dict[str, Any],
                                   start_date: Optional[datetime] = None,
                                   end_date: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        Fetch attendance records from a device.
        
        Args:
            device: Device configuration dictionary
            start_date: Optional start date filter
            end_date: Optional end date filter
        
        Returns:
            List of attendance records
        """
        device_id = device['id']
        ip = device['ip']
        port = device.get('port', 4370)
        clear_on_fetch = device.get('clear_on_fetch', False)
        
        logger.info(f"Fetching attendance from device {device_id} at {ip}")
        
        # Convert datetime to date if needed
        start_date_obj = start_date.date() if start_date else None
        end_date_obj = end_date.date() if end_date else None
        
        attendances = self.device_manager.get_attendance(
            ip=ip,
            port=port,
            start_date=start_date_obj,
            end_date=end_date_obj,
            clear_from_device=clear_on_fetch
        )
        
        logger.info(f"Fetched {len(attendances)} attendance records from device {device_id}")
        
        # Update sync status
        self.db.update_sync_status(
            device_id=device_id,
            last_pull=datetime.now()
        )
        
        return attendances
    
    def sync_to_erpnext(self, user_id: str, timestamp: datetime,
                       device_id: str, punch_direction: Optional[str] = None,
                       latitude: Optional[float] = None,
                       longitude: Optional[float] = None) -> Tuple[int, str, Optional[str]]:
        """
        Sync a single attendance record to ERPNext.
        
        Args:
            user_id: Employee user ID
            timestamp: Attendance timestamp
            device_id: Device identifier
            punch_direction: 'IN', 'OUT', or None
            latitude: GPS latitude
            longitude: GPS longitude
        
        Returns:
            Tuple of (status_code, message, record_id)
        """
        if not self.erpnext_client:
            return 500, "ERPNext client not configured", None
        
        status_code, message, record_id = self.erpnext_client.send_checkin(
            employee_field_value=user_id,
            timestamp=timestamp,
            device_id=device_id,
            log_type=punch_direction,
            latitude=latitude,
            longitude=longitude
        )
        
        return status_code, message, record_id
    
    def process_and_sync_device(self, device: Dict[str, Any],
                               attendance_logs: Optional[List[Dict[str, Any]]] = None,
                               force_sync: bool = False) -> Dict[str, Any]:
        """
        Process and sync attendance for a device.
        
        Args:
            device: Device configuration
            attendance_logs: Pre-fetched attendance logs (optional)
            force_sync: Force sync even if already synced
        
        Returns:
            Dictionary with sync results: {success_count, failed_count, total}
        """
        device_id = device['id']
        logger.info(f"Processing device: {device_id}")
        
        # Fetch attendance if not provided
        if attendance_logs is None:
            # Get last sync timestamp from database
            sync_status = self.db.get_sync_status(device_id)
            last_success = None
            
            if sync_status and not force_sync:
                last_success_str = sync_status[0].get('last_success') if sync_status else None
                if last_success_str:
                    try:
                        last_success = datetime.fromisoformat(last_success_str)
                    except:
                        pass
            
            # Fetch attendance
            attendance_logs = self.fetch_attendance_from_device(device)
            
            # Filter out already synced records if we have last_success
            if last_success and not force_sync:
                attendance_logs = [
                    log for log in attendance_logs
                    if log['timestamp'] > last_success
                ]
        
        if not attendance_logs:
            logger.info(f"No new attendance records for device {device_id}")
            return {'success_count': 0, 'failed_count': 0, 'total': 0}
        
        total_records = len(attendance_logs)
        logger.info(f"Processing {total_records} attendance records from device {device_id}")
        
        success_count = 0
        failed_count = 0
        
        # Get device configuration
        punch_direction = device.get('punch_direction')
        latitude = device.get('latitude')
        longitude = device.get('longitude')
        
        for idx, log in enumerate(attendance_logs):
            user_id = str(log['user_id'])
            
            # Check if employee sync is enabled
            employee = self.db.get_employee(user_id, device_id)
            if employee and employee.get('sync_enabled', 1) == 0:
                # Skip syncing for disabled employees, but still log the attendance
                logger.debug(f"Skipping sync for employee {user_id} (sync disabled)")
                self.db.add_attendance_log({
                    'user_id': user_id,
                    'device_id': device_id,
                    'timestamp': log['timestamp'],
                    'punch': log.get('punch'),
                    'status': log.get('status'),
                    'sync_status': 'skipped'  # Mark as skipped instead of pending
                })
                continue
            
            # Determine punch direction
            log_punch_direction = punch_direction
            if punch_direction == 'AUTO':
                if log.get('punch') in self.device_punch_values_OUT:
                    log_punch_direction = 'OUT'
                elif log.get('punch') in self.device_punch_values_IN:
                    log_punch_direction = 'IN'
                else:
                    log_punch_direction = None
            
            # Add attendance log to database
            log_id = self.db.add_attendance_log({
                'user_id': user_id,
                'device_id': device_id,
                'timestamp': log['timestamp'],
                'punch': log.get('punch'),
                'status': log.get('status'),
                'sync_status': 'pending'
            })
            
            # Sync to ERPNext
            status_code, message, record_id = self.sync_to_erpnext(
                user_id=user_id,
                timestamp=log['timestamp'],
                device_id=device_id,
                punch_direction=log_punch_direction,
                latitude=latitude,
                longitude=longitude
            )
            
            # Update database with sync result
            if status_code == 200:
                success_count += 1
                self.db.update_attendance_sync_status(
                    log_id=log_id,
                    sync_status='success',
                    erpnext_record_id=record_id
                )
            else:
                # Check if error is allowed
                if self._is_allowed_error(message):
                    # Mark as success but log the error
                    success_count += 1
                    self.db.update_attendance_sync_status(
                        log_id=log_id,
                        sync_status='ignored',
                        error_message=message
                    )
                    logger.warning(f"Allowed error for {log['user_id']}: {message}")
                else:
                    failed_count += 1
                    self.db.update_attendance_sync_status(
                        log_id=log_id,
                        sync_status='failed',
                        error_message=message
                    )
                    logger.error(f"Failed to sync {log['user_id']}: {message}")
            
            # Report progress
            self._report_progress(idx + 1, total_records, device_id)
        
        # Update sync status
        if success_count > 0:
            self.db.update_sync_status(
                device_id=device_id,
                last_push=datetime.now(),
                last_success=datetime.now(),
                error_count=0
            )
        else:
            self.db.update_sync_status(
                device_id=device_id,
                last_push=datetime.now(),
                error_count=failed_count
            )
        
        logger.info(
            f"Completed processing device {device_id}: "
            f"{success_count} succeeded, {failed_count} failed out of {total_records} total"
        )
        
        return {
            'success_count': success_count,
            'failed_count': failed_count,
            'total': total_records
        }
    
    def sync_all_devices(self, force: bool = False) -> Dict[str, Any]:
        """
        Sync all configured devices.
        
        Args:
            force: Force sync even if already synced
        
        Returns:
            Dictionary with overall sync results
        """
        devices = self.db.get_all_devices()
        if not devices:
            logger.warning("No devices configured")
            return {'success_count': 0, 'failed_count': 0, 'total': 0, 'devices': []}
        
        total_success = 0
        total_failed = 0
        total_records = 0
        device_results = []
        
        for device in devices:
            result = self.process_and_sync_device(device, force_sync=force)
            total_success += result['success_count']
            total_failed += result['failed_count']
            total_records += result['total']
            device_results.append({
                'device_id': device['id'],
                **result
            })
        
        return {
            'success_count': total_success,
            'failed_count': total_failed,
            'total': total_records,
            'devices': device_results
        }
