"""
ZKT device manager for connecting and fetching data from biometric devices.
"""
from zk import ZK
try:
    from zk import const
except ImportError:
    const = None
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime, date, timedelta
import logging


logger = logging.getLogger(__name__)


class DeviceManager:
    """Manager for ZKT biometric device operations."""
    
    def __init__(self):
        """Initialize device manager."""
        self.connections = {}  # Cache connections by device_id
    
    def connect_device(self, ip: str, port: int = 4370, timeout: int = 30, 
                      password: int = 0) -> Optional[Any]:
        """
        Connect to a ZKT device.
        
        Args:
            ip: Device IP address
            port: Device port (default 4370)
            timeout: Connection timeout in seconds
            password: Device password (default 0)
        
        Returns:
            ZK connection object or None if failed
        """
        try:
            zk = ZK(ip, port=port, timeout=timeout, password=password)
            conn = zk.connect()
            if conn:
                logger.info(f"Successfully connected to device at {ip}:{port}")
                return conn
            else:
                logger.error(f"Failed to connect to device at {ip}:{port}")
                return None
        except Exception as e:
            logger.error(f"Error connecting to device at {ip}:{port}: {e}")
            return None
    
    def disconnect_device(self, conn):
        """Disconnect from a device."""
        try:
            if conn:
                conn.disconnect()
                logger.info("Device disconnected")
        except Exception as e:
            logger.error(f"Error disconnecting device: {e}")
    
    def test_connection(self, ip: str, port: int = 4370, timeout: int = 10) -> bool:
        """
        Test connection to a device.
        
        Args:
            ip: Device IP address
            port: Device port
            timeout: Connection timeout
        
        Returns:
            True if connection successful, False otherwise
        """
        conn = None
        try:
            conn = self.connect_device(ip, port, timeout)
            if conn:
                # Try to get device name as a test
                try:
                    device_name = conn.get_device_name()
                    logger.info(f"Device test successful: {device_name}")
                    return True
                except:
                    # Even if get_device_name fails, connection is established
                    return True
            return False
        except Exception as e:
            logger.error(f"Device connection test failed: {e}")
            return False
        finally:
            if conn:
                self.disconnect_device(conn)
    
    def get_users(self, ip: str, port: int = 4370, timeout: int = 30) -> List[Dict[str, Any]]:
        """
        Get all users from a device.
        
        Args:
            ip: Device IP address
            port: Device port
            timeout: Connection timeout
        
        Returns:
            List of user dictionaries with keys: user_id, name, uid, privilege
        """
        conn = None
        try:
            conn = self.connect_device(ip, port, timeout)
            if not conn:
                return []
            
            # Disable device during fetch
            conn.disable_device()
            
            users = conn.get_users()
            logger.info(f"Fetched {len(users)} users from device at {ip}")
            
            # Re-enable device
            conn.enable_device()
            
            # Convert to dictionaries
            user_list = []
            for user in users:
                user_dict = {
                    'user_id': str(user.user_id),
                    'name': user.name or '',
                    'uid': user.uid,
                    'privilege': user.privilege if hasattr(user, 'privilege') else None
                }
                user_list.append(user_dict)
            
            return user_list
        except Exception as e:
            logger.error(f"Error fetching users from device at {ip}:{port}: {e}")
            return []
        finally:
            if conn:
                self.disconnect_device(conn)
    
    def get_attendance(self, ip: str, port: int = 4370, timeout: int = 30,
                      start_date: Optional[date] = None,
                      end_date: Optional[date] = None,
                      clear_from_device: bool = False) -> List[Dict[str, Any]]:
        """
        Get attendance records from a device.
        
        Args:
            ip: Device IP address
            port: Device port
            timeout: Connection timeout
            start_date: Optional start date filter (inclusive)
            end_date: Optional end date filter (inclusive)
            clear_from_device: Whether to clear attendance after fetch
        
        Returns:
            List of attendance dictionaries with keys: user_id, uid, timestamp, punch, status
        """
        conn = None
        try:
            conn = self.connect_device(ip, port, timeout)
            if not conn:
                return []
            
            # Disable device during fetch
            conn.disable_device()
            
            # Get all attendance records
            attendances = conn.get_attendance()
            logger.info(f"Fetched {len(attendances)} attendance records from device at {ip}")
            
            # Convert to dictionaries and filter by date if needed
            attendance_list = []
            for att in attendances:
                att_dict = {
                    'user_id': str(att.user_id),
                    'uid': att.uid,
                    'timestamp': att.timestamp,
                    'punch': att.punch,
                    'status': att.status
                }
                
                # Apply date filter if specified
                if start_date or end_date:
                    att_date = att.timestamp.date()
                    if start_date and att_date < start_date:
                        continue
                    if end_date and att_date > end_date:
                        continue
                
                attendance_list.append(att_dict)
            
            # Clear attendance if requested
            if clear_from_device and len(attendance_list) > 0:
                try:
                    conn.clear_attendance()
                    logger.info("Cleared attendance from device")
                except Exception as e:
                    logger.error(f"Error clearing attendance: {e}")
            
            # Re-enable device
            conn.enable_device()
            
            return attendance_list
        except Exception as e:
            logger.error(f"Error fetching attendance from device at {ip}:{port}: {e}")
            return []
        finally:
            if conn:
                self.disconnect_device(conn)
    
    def get_device_info(self, ip: str, port: int = 4370, timeout: int = 30) -> Dict[str, Any]:
        """
        Get device information.
        
        Args:
            ip: Device IP address
            port: Device port
            timeout: Connection timeout
        
        Returns:
            Dictionary with device information
        """
        conn = None
        try:
            conn = self.connect_device(ip, port, timeout)
            if not conn:
                return {}
            
            info = {}
            try:
                info['name'] = conn.get_device_name()
            except:
                info['name'] = None
            
            try:
                info['serial'] = conn.get_serialnumber()
            except:
                info['serial'] = None
            
            try:
                info['firmware'] = conn.get_firmware_version()
            except:
                info['firmware'] = None
            
            try:
                info['platform'] = conn.get_platform()
            except:
                info['platform'] = None
            
            try:
                info['mac'] = conn.get_mac()
            except:
                info['mac'] = None
            
            try:
                info['time'] = conn.get_time()
            except:
                info['time'] = None
            
            return info
        except Exception as e:
            logger.error(f"Error getting device info from {ip}:{port}: {e}")
            return {}
        finally:
            if conn:
                self.disconnect_device(conn)
    
    def register_realtime_events(self, ip: str, port: int = 4370, timeout: int = 30,
                                callback: Optional[Callable] = None) -> Optional[Any]:
        """
        Register for real-time attendance events from a device.
        
        Args:
            ip: Device IP address
            port: Device port
            timeout: Connection timeout
            callback: Callback function to handle events (receives attendance dict)
        
        Returns:
            ZK connection object with event registration or None if failed
        """
        conn = None
        try:
            conn = self.connect_device(ip, port, timeout)
            if not conn:
                return None
            
            # Register for real-time events
            # pyzk's reg_event() only accepts a flags parameter (integer)
            # Event flags: 0xFFFFFFFF = all events, or use const.EF_ATTLOG if available
            try:
                if const and hasattr(const, 'EF_ATTLOG'):
                    # Use attendance log event flag from const module
                    event_flag = const.EF_ATTLOG
                elif const and hasattr(const, 'EF_ALL'):
                    # Use all events flag
                    event_flag = const.EF_ALL
                else:
                    # Fallback: use 0xFFFFFFFF for all events (common in ZKTeco devices)
                    # This registers for attendance log events
                    event_flag = 0xFFFFFFFF
                
                # Register for events (this enables the device to send events)
                conn.reg_event(event_flag)
                logger.info(f"Registered for real-time events from device at {ip}:{port} with flag {hex(event_flag)}")
                
                # Store callback in connection object for later use
                # Note: pyzk doesn't support callbacks directly, but we'll store it
                # and the background service will need to poll for events or handle them differently
                if callback:
                    # Store callback as an attribute on the connection object
                    # The background service will need to check for events periodically
                    conn._syncnext_callback = callback
                    conn._syncnext_ip = ip
                    conn._syncnext_port = port
                
                # Keep connection alive - don't disconnect
                # The background service will manage this connection
                return conn
                
            except Exception as reg_error:
                logger.error(f"Error calling reg_event() on device at {ip}:{port}: {reg_error}")
                if conn:
                    self.disconnect_device(conn)
                return None
        except Exception as e:
            logger.error(f"Error registering for real-time events from {ip}:{port}: {e}")
            if conn:
                self.disconnect_device(conn)
            return None