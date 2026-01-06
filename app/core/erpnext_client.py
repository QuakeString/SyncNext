"""
ERPNext API client for sending attendance data and testing connections.
"""
import requests
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, Tuple


logger = logging.getLogger(__name__)


class ERPNextClient:
    """Client for ERPNext API operations."""
    
    def __init__(self, api_key: str, api_secret: str, url: str, version: int = 15):
        """
        Initialize ERPNext client.
        
        Args:
            api_key: ERPNext API key
            api_secret: ERPNext API secret
            url: ERPNext server URL (with trailing slash)
            version: ERPNext version (default 15)
        """
        self.api_key = api_key
        self.api_secret = api_secret
        self.url = url.rstrip('/') + '/'  # Ensure trailing slash
        self.version = version
        self.endpoint_app = "hrms" if version > 13 else "erpnext"
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication."""
        return {
            'Authorization': f"token {self.api_key}:{self.api_secret}",
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        Test ERPNext API connection.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            # Try to access a simple API endpoint
            url = f"{self.url}api/method/frappe.auth.get_logged_user"
            response = requests.get(
                url,
                headers=self._get_headers(),
                timeout=10
            )
            
            if response.status_code == 200:
                return True, "Connection successful"
            elif response.status_code == 401:
                return False, "Authentication failed. Please check API key and secret."
            elif response.status_code == 403:
                return False, "Access forbidden. Please check API permissions."
            else:
                return False, f"Connection failed with status {response.status_code}"
        except requests.exceptions.Timeout:
            return False, "Connection timeout. Please check server URL and network."
        except requests.exceptions.ConnectionError:
            return False, "Connection error. Please check server URL and network."
        except Exception as e:
            return False, f"Error: {str(e)}"
    
    def send_checkin(self, employee_field_value: str, timestamp: datetime,
                    device_id: Optional[str] = None,
                    log_type: Optional[str] = None,
                    latitude: Optional[float] = None,
                    longitude: Optional[float] = None) -> Tuple[int, str, Optional[str]]:
        """
        Send employee check-in record to ERPNext.
        
        Args:
            employee_field_value: Employee user ID or field value
            timestamp: Check-in timestamp
            device_id: Device identifier
            log_type: 'IN', 'OUT', or None
            latitude: GPS latitude
            longitude: GPS longitude
        
        Returns:
            Tuple of (status_code: int, message: str, record_id: Optional[str])
        """
        url = f"{self.url}api/method/{self.endpoint_app}.hr.doctype.employee_checkin.employee_checkin.add_log_based_on_employee_field"
        
        data = {
            'employee_field_value': employee_field_value,
            'timestamp': timestamp.isoformat(),
            'device_id': device_id,
            'log_type': log_type
        }
        
        # Add latitude and longitude if provided
        if latitude is not None:
            data['latitude'] = float(latitude)
        if longitude is not None:
            data['longitude'] = float(longitude)
        
        try:
            response = requests.post(
                url,
                headers=self._get_headers(),
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    record_id = result.get('message', {}).get('name')
                    return 200, "Success", record_id
                except:
                    return 200, "Success", None
            else:
                error_str = self._extract_error_message(response)
                logger.error(f"ERPNext API error: {error_str}")
                return response.status_code, error_str, None
        except requests.exceptions.Timeout:
            error_msg = "Request timeout"
            logger.error(error_msg)
            return 504, error_msg, None
        except requests.exceptions.ConnectionError:
            error_msg = "Connection error"
            logger.error(error_msg)
            return 0, error_msg, None
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            logger.error(error_msg)
            return 500, error_msg, None
    
    def _extract_error_message(self, response: requests.Response) -> str:
        """Extract error message from ERPNext response."""
        try:
            # Try to parse JSON response
            result = response.json()
            message = result.get('message', {})
            
            # Handle different error formats
            if isinstance(message, dict):
                exc_type = message.get('exc_type', '')
                exc_message = message.get('exc_message', '')
                
                # Clean HTML tags if present
                if '<' in exc_message:
                    import re
                    exc_message = re.sub('<[^<]+?>', '', exc_message)
                
                return f"{exc_type}: {exc_message}" if exc_type else exc_message
            elif isinstance(message, str):
                return message
            else:
                return str(message)
        except:
            # Fallback to text response
            try:
                text = response.text
                # Remove HTML tags
                import re
                text = re.sub('<[^<]+?>', '', text)
                return text[:200]  # Limit length
            except:
                return f"Error {response.status_code}"
    
    def get_employee_info(self, employee_field_value: str) -> Optional[Dict[str, Any]]:
        """
        Get employee information from ERPNext.
        
        Args:
            employee_field_value: Employee user ID or field value
        
        Returns:
            Employee dictionary or None
        """
        # This is optional - implement if needed
        # For now, return None as it's not in the core requirements
        return None
