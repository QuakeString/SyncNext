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
    
    def set_erpnext_client(self, client: ERPNextClient):
        """Set ERPNext client for server health checks."""
        self.erpnext_client = client
    
    def check_device_health(self, device_id: str, ip: str, port: int = 4370) -> str:
        """
        Check health status of a device.
        
        Args:
            device_id: Device identifier
            ip: Device IP address
            port: Device port
        
        Returns:
            Health status: 'online', 'offline', or 'error'
        """
        # Check cache first
        if device_id in self.device_cache:
            status, timestamp = self.device_cache[device_id]
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        
        # Perform health check
        try:
            # Quick connection test
            is_online = self.device_manager.test_connection(ip, port, timeout=5)
            status = self.STATUS_ONLINE if is_online else self.STATUS_OFFLINE
        except Exception as e:
            logger.error(f"Error checking device health for {device_id}: {e}")
            status = self.STATUS_ERROR
        
        # Update cache
        self.device_cache[device_id] = (status, datetime.now())
        return status
    
    def check_server_health(self) -> str:
        """
        Check health status of ERPNext server.
        
        Returns:
            Health status: 'online', 'offline', or 'error'
        """
        if not self.erpnext_client:
            return self.STATUS_UNKNOWN
        
        # Check cache first
        if self.server_cache:
            status, timestamp = self.server_cache
            if datetime.now() - timestamp < timedelta(seconds=self.cache_ttl):
                return status
        
        # Perform health check
        try:
            success, message = self.erpnext_client.test_connection()
            status = self.STATUS_ONLINE if success else self.STATUS_OFFLINE
        except Exception as e:
            logger.error(f"Error checking server health: {e}")
            status = self.STATUS_ERROR
        
        # Update cache
        self.server_cache = (status, datetime.now())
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
