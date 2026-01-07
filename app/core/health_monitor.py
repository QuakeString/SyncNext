"""
Health monitoring for devices and ERPNext server.
"""
import time
import logging
from typing import Dict, Optional, Tuple
from datetime import datetime, timedelta
from .device_manager import DeviceManager
from .erpnext_client import ERPNextClient


logger = logging.getLogger(__name__)


class HealthMonitor:
    """Monitor health status of devices and ERPNext server."""
    
    # Status constants
    STATUS_ONLINE = "online"
    STATUS_OFFLINE = "offline"
    STATUS_ERROR = "error"
    STATUS_UNKNOWN = "unknown"
    
    def __init__(self, cache_ttl: int = 30):
        """
        Initialize health monitor.
        
        Args:
            cache_ttl: Cache TTL in seconds (default 30)
        """
        self.cache_ttl = cache_ttl
        self.device_cache: Dict[str, Tuple[str, datetime]] = {}  # device_id -> (status, timestamp)
        self.server_cache: Optional[Tuple[str, datetime]] = None  # (status, timestamp)
        self.device_manager = DeviceManager()
        self.erpnext_client: Optional[ERPNextClient] = None
        
        # Reference to background service's real-time connections (if available)
        # This allows us to check connection status without creating new connections
        self.realtime_connections: Optional[Dict] = None
        
        # Exponential backoff tracking: device_id -> (backoff_interval_seconds, last_check_time, consecutive_failures)
        self.device_backoff: Dict[str, Tuple[int, datetime, int]] = {}
        self.server_backoff: Optional[Tuple[int, datetime, int]] = None
        self.MIN_BACKOFF = 15  # Start with 15 seconds
        self.MAX_BACKOFF = 3600  # Max 1 hour (3600 seconds)
    
    def set_erpnext_client(self, client: ERPNextClient):
        """Set ERPNext client for server health checks."""
        self.erpnext_client = client
    
    def set_realtime_connections(self, connections: Dict):
        """
        Set reference to background service's real-time connections.
        
        Args:
            connections: Dictionary of real-time connections from background service
        """
        self.realtime_connections = connections
    
    def check_device_health(self, device_id: str, ip: str, port: int = 4370) -> str:
        """
        Check health status of a device with exponential backoff.
        
        Args:
            device_id: Device identifier
            ip: Device IP address
            port: Device port
        
        Returns:
            Health status: 'online', 'offline', or 'error'
        """
        now = datetime.now()
        
        # Check if we should skip due to backoff
        if device_id in self.device_backoff:
            backoff_interval, last_check, failures = self.device_backoff[device_id]
            time_since_check = (now - last_check).total_seconds()
            if time_since_check < backoff_interval:
                # Still in backoff period, return cached status
                if device_id in self.device_cache:
                    status, timestamp = self.device_cache[device_id]
                    return status
                return self.STATUS_UNKNOWN
        
        # Check if device has an active real-time connection
        # If it does, we can assume it's online without creating a new connection
        # The background service will detect dead connections during its polling
        if self.realtime_connections and device_id in self.realtime_connections:
            conn_info = self.realtime_connections[device_id]
            conn = conn_info.get('connection')
            if conn:
                # Real-time connection exists - assume device is online
                # No need to create a new connection just for health check
                status = self.STATUS_ONLINE
                # Update cache - use longer TTL since we have persistent connection
                # Cache for 5 minutes instead of default 30 seconds
                self.device_cache[device_id] = (status, now)
                self.device_backoff[device_id] = (self.MIN_BACKOFF, now, 0)
                return status
        
        # Check cache first (if not in backoff)
        if device_id in self.device_cache:
            status, timestamp = self.device_cache[device_id]
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        
        # Perform health check
        try:
            # Quick connection test
            is_online = self.device_manager.test_connection(ip, port, timeout=5)
            status = self.STATUS_ONLINE if is_online else self.STATUS_OFFLINE
            
            # Update backoff: reset on success, increase on failure
            if is_online:
                # Success - reset backoff
                self.device_backoff[device_id] = (self.MIN_BACKOFF, now, 0)
            else:
                # Failure - increase backoff exponentially
                if device_id in self.device_backoff:
                    current_backoff, _, failures = self.device_backoff[device_id]
                    new_failures = failures + 1
                    # Exponential backoff: MIN_BACKOFF * 2^failures, capped at MAX_BACKOFF
                    new_backoff = min(self.MIN_BACKOFF * (2 ** new_failures), self.MAX_BACKOFF)
                    self.device_backoff[device_id] = (new_backoff, now, new_failures)
                    logger.info(f"Device {device_id} health check failed, backoff increased to {new_backoff}s")
                else:
                    # First failure
                    self.device_backoff[device_id] = (self.MIN_BACKOFF, now, 1)
        except Exception as e:
            logger.error(f"Error checking device health for {device_id}: {e}")
            status = self.STATUS_ERROR
            
            # Update backoff on error
            if device_id in self.device_backoff:
                current_backoff, _, failures = self.device_backoff[device_id]
                new_failures = failures + 1
                new_backoff = min(self.MIN_BACKOFF * (2 ** new_failures), self.MAX_BACKOFF)
                self.device_backoff[device_id] = (new_backoff, now, new_failures)
                logger.info(f"Device {device_id} health check error, backoff increased to {new_backoff}s")
            else:
                self.device_backoff[device_id] = (self.MIN_BACKOFF, now, 1)
        
        # Update cache
        self.device_cache[device_id] = (status, now)
        return status
    
    def check_server_health(self) -> str:
        """
        Check health status of ERPNext server with exponential backoff.
        
        Returns:
            Health status: 'online', 'offline', or 'error'
        """
        if not self.erpnext_client:
            return self.STATUS_UNKNOWN
        
        now = datetime.now()
        
        # Check if we should skip due to backoff
        if self.server_backoff:
            backoff_interval, last_check, failures = self.server_backoff
            time_since_check = (now - last_check).total_seconds()
            if time_since_check < backoff_interval:
                # Still in backoff period, return cached status
                if self.server_cache:
                    status, timestamp = self.server_cache
                    return status
                return self.STATUS_UNKNOWN
        
        # Check cache first (if not in backoff)
        if self.server_cache:
            status, timestamp = self.server_cache
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        
        # Perform health check
        try:
            success, message = self.erpnext_client.test_connection()
            status = self.STATUS_ONLINE if success else self.STATUS_OFFLINE
            
            # Update backoff: reset on success, increase on failure
            if success:
                # Success - reset backoff
                self.server_backoff = (self.MIN_BACKOFF, now, 0)
            else:
                # Failure - increase backoff exponentially
                if self.server_backoff:
                    current_backoff, _, failures = self.server_backoff
                    new_failures = failures + 1
                    new_backoff = min(self.MIN_BACKOFF * (2 ** new_failures), self.MAX_BACKOFF)
                    self.server_backoff = (new_backoff, now, new_failures)
                    logger.info(f"Server health check failed, backoff increased to {new_backoff}s")
                else:
                    # First failure
                    self.server_backoff = (self.MIN_BACKOFF, now, 1)
        except Exception as e:
            logger.error(f"Error checking server health: {e}")
            status = self.STATUS_ERROR
            
            # Update backoff on error
            if self.server_backoff:
                current_backoff, _, failures = self.server_backoff
                new_failures = failures + 1
                new_backoff = min(self.MIN_BACKOFF * (2 ** new_failures), self.MAX_BACKOFF)
                self.server_backoff = (new_backoff, now, new_failures)
                logger.info(f"Server health check error, backoff increased to {new_backoff}s")
            else:
                self.server_backoff = (self.MIN_BACKOFF, now, 1)
        
        # Update cache
        self.server_cache = (status, now)
        return status
    
    def get_device_status(self, device_id: str) -> str:
        """Get cached device status without performing check."""
        if device_id in self.device_cache:
            status, timestamp = self.device_cache[device_id]
            # Check if cache is still valid
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        return self.STATUS_UNKNOWN
    
    def get_server_status(self) -> str:
        """Get cached server status without performing check."""
        if self.server_cache:
            status, timestamp = self.server_cache
            # Check if cache is still valid
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        return self.STATUS_UNKNOWN
    
    def clear_cache(self, device_id: Optional[str] = None):
        """
        Clear health check cache.
        
        Args:
            device_id: Specific device to clear, or None to clear all
        """
        if device_id:
            self.device_cache.pop(device_id, None)
        else:
            self.device_cache.clear()
            self.server_cache = None
    
    def refresh_all(self, devices: list):
        """
        Refresh health status for all devices and server.
        
        Args:
            devices: List of device dictionaries with 'id', 'ip', and optionally 'port'
        """
        # Refresh server
        self.check_server_health()
        
        # Refresh all devices
        for device in devices:
            device_id = device.get('id')
            ip = device.get('ip')
            port = device.get('port', 4370)
            if device_id and ip:
                self.check_device_health(device_id, ip, port)
