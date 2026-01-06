"""
Autostart service manager for Linux (systemd) and Windows.
"""
import os
import sys
import platform
from pathlib import Path
from typing import Tuple


class AutostartService:
    """Manager for autostart service installation."""
    
    def __init__(self, app_name: str = "syncnext", app_path: str = None):
        """
        Initialize autostart service manager.
        
        Args:
            app_name: Application name
            app_path: Path to application executable or script
        """
        self.app_name = app_name
        self.app_path = app_path or sys.executable
        self.system = platform.system()
    
    def is_service_installed(self) -> bool:
        """Check if service is installed."""
        if self.system == "Linux":
            return self._is_systemd_service_installed()
        elif self.system == "Windows":
            return self._is_windows_service_installed()
        return False
    
    def install_service(self) -> Tuple[bool, str]:
        """
        Install autostart service.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        if self.system == "Linux":
            return self._install_systemd_service()
        elif self.system == "Windows":
            return self._install_windows_service()
        else:
            return False, f"Autostart not supported on {self.system}"
    
    def uninstall_service(self) -> Tuple[bool, str]:
        """
        Uninstall autostart service.
        
        Returns:
            Tuple of (success: bool, message: str)
        """
        if self.system == "Linux":
            return self._uninstall_systemd_service()
        elif self.system == "Windows":
            return self._uninstall_windows_service()
        else:
            return False, f"Autostart not supported on {self.system}"
    
    def _is_systemd_service_installed(self) -> bool:
        """Check if systemd user service is installed."""
        service_file = Path.home() / ".config" / "systemd" / "user" / f"{self.app_name}.service"
        return service_file.exists()
    
    def _install_systemd_service(self) -> Tuple[bool, str]:
        """Install systemd user service."""
        try:
            # Create systemd user directory
            systemd_dir = Path.home() / ".config" / "systemd" / "user"
            systemd_dir.mkdir(parents=True, exist_ok=True)
            
            # Determine script path
            if self.app_path.endswith('.py'):
                # Python script
                script_path = self.app_path
                exec_start = f"{sys.executable} {script_path}"
            else:
                # Executable
                exec_start = self.app_path
            
            # Create service file
            service_file = systemd_dir / f"{self.app_name}.service"
            service_content = f"""[Unit]
Description=SyncNext Biometric Attendance Sync Service
After=network.target

[Service]
Type=simple
ExecStart={exec_start}
Restart=always
RestartSec=10

[Install]
WantedBy=default.target
"""
            service_file.write_text(service_content)
            
            # Enable service
            import subprocess
            result = subprocess.run(
                ["systemctl", "--user", "enable", f"{self.app_name}.service"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return True, "Service installed and enabled successfully"
            else:
                return False, f"Failed to enable service: {result.stderr}"
                
        except Exception as e:
            return False, f"Error installing service: {str(e)}"
    
    def _uninstall_systemd_service(self) -> Tuple[bool, str]:
        """Uninstall systemd user service."""
        try:
            import subprocess
            
            # Disable service
            subprocess.run(
                ["systemctl", "--user", "disable", f"{self.app_name}.service"],
                capture_output=True
            )
            
            # Remove service file
            service_file = Path.home() / ".config" / "systemd" / "user" / f"{self.app_name}.service"
            if service_file.exists():
                service_file.unlink()
            
            return True, "Service uninstalled successfully"
            
        except Exception as e:
            return False, f"Error uninstalling service: {str(e)}"
    
    def _is_windows_service_installed(self) -> bool:
        """Check if Windows service is installed."""
        # For Windows, we could use task scheduler or Windows service
        # For simplicity, check task scheduler
        try:
            import subprocess
            result = subprocess.run(
                ["schtasks", "/query", "/tn", f"SyncNext_{self.app_name}"],
                capture_output=True
            )
            return result.returncode == 0
        except:
            return False
    
    def _install_windows_service(self) -> Tuple[bool, str]:
        """Install Windows service using task scheduler."""
        try:
            import subprocess
            
            # Determine script path
            if self.app_path.endswith('.py'):
                script_path = self.app_path
                command = f'"{sys.executable}" "{script_path}"'
            else:
                command = f'"{self.app_path}"'
            
            # Create scheduled task
            task_name = f"SyncNext_{self.app_name}"
            result = subprocess.run(
                [
                    "schtasks", "/create", "/tn", task_name,
                    "/tr", command,
                    "/sc", "onlogon",
                    "/rl", "highest",
                    "/f"
                ],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return True, "Service installed successfully"
            else:
                return False, f"Failed to install service: {result.stderr}"
                
        except Exception as e:
            return False, f"Error installing service: {str(e)}"
    
    def _uninstall_windows_service(self) -> Tuple[bool, str]:
        """Uninstall Windows service."""
        try:
            import subprocess
            task_name = f"SyncNext_{self.app_name}"
            result = subprocess.run(
                ["schtasks", "/delete", "/tn", task_name, "/f"],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return True, "Service uninstalled successfully"
            else:
                return False, f"Failed to uninstall service: {result.stderr}"
                
        except Exception as e:
            return False, f"Error uninstalling service: {str(e)}"
