"""
SQLite database operations for SyncNext application.
Handles database initialization, schema creation, and data operations.
"""
import sqlite3
import os
import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path


class Database:
    """Database manager for SyncNext application."""
    
    def __init__(self, db_path: str = "syncnext.db"):
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self._ensure_db_directory()
        self.connect()
        self.initialize_schema()
    
    def _ensure_db_directory(self):
        """Ensure database directory exists."""
        db_dir = os.path.dirname(os.path.abspath(self.db_path))
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
    
    def connect(self):
        """Establish database connection."""
        try:
            if self.conn:
                try:
                    self.conn.close()
                except:
                    pass
        except:
            pass
        
        self.conn = sqlite3.connect(
            self.db_path, 
            check_same_thread=False,
            timeout=10.0  # Add timeout for busy database
        )
        self.conn.row_factory = sqlite3.Row
        # Enable foreign keys
        self.conn.execute("PRAGMA foreign_keys = ON")
        # Enable WAL mode for better concurrency
        self.conn.execute("PRAGMA journal_mode = WAL")
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
    
    def initialize_schema(self):
        """Create database tables if they don't exist."""
        cursor = self.conn.cursor()
        
        # Config table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS config (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        """)
        
        # Devices table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS devices (
                id TEXT PRIMARY KEY,
                name TEXT,
                ip TEXT NOT NULL,
                port INTEGER DEFAULT 4370,
                latitude REAL,
                longitude REAL,
                punch_direction TEXT,
                clear_on_fetch BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Employees table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                user_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                name TEXT,
                uid INTEGER,
                last_seen TIMESTAMP,
                sync_enabled INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, device_id),
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            )
        """)
        
        # Add sync_enabled column if it doesn't exist (migration for existing databases)
        try:
            cursor.execute("ALTER TABLE employees ADD COLUMN sync_enabled INTEGER DEFAULT 1")
            self.conn.commit()
        except Exception:
            # Column already exists, ignore
            pass
        
        # Attendance logs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                device_id TEXT NOT NULL,
                timestamp TIMESTAMP NOT NULL,
                punch INTEGER,
                status INTEGER,
                sync_status TEXT DEFAULT 'pending',
                erpnext_record_id TEXT,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                synced_at TIMESTAMP,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            )
        """)
        
        # Sync status table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sync_status (
                device_id TEXT PRIMARY KEY,
                last_pull TIMESTAMP,
                last_push TIMESTAMP,
                last_success TIMESTAMP,
                error_count INTEGER DEFAULT 0,
                last_error TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
            )
        """)
        
        # Create indexes for better performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_attendance_user_device 
            ON attendance_logs(user_id, device_id)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_attendance_timestamp 
            ON attendance_logs(timestamp)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_attendance_sync_status 
            ON attendance_logs(sync_status)
        """)
        
        self.conn.commit()
    
    # Config operations
    def get_config(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get configuration value."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM config WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default
    
    def set_config(self, key: str, value: str):
        """Set configuration value."""
        try:
            # Check if connection is still valid
            if self.conn is None:
                self.connect()
            
            cursor = self.conn.cursor()
            cursor.execute(
                "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                (key, value)
            )
            self.conn.commit()
        except (sqlite3.Error, SystemError) as e:
            # If commit fails, try to reconnect and retry once
            try:
                if self.conn:
                    self.conn.close()
                self.connect()
                cursor = self.conn.cursor()
                cursor.execute(
                    "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                    (key, value)
                )
                self.conn.commit()
            except Exception as retry_error:
                print(f"Error setting config after retry: {retry_error}")
                raise
    
    def get_all_config(self) -> Dict[str, str]:
        """Get all configuration as dictionary."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT key, value FROM config")
        return {row[0]: row[1] for row in cursor.fetchall()}
    
    # Device operations
    def add_device(self, device: Dict[str, Any]) -> bool:
        """Add or update a device."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO devices 
                (id, name, ip, port, latitude, longitude, punch_direction, clear_on_fetch, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                device['id'],
                device.get('name'),
                device['ip'],
                device.get('port', 4370),
                device.get('latitude'),
                device.get('longitude'),
                device.get('punch_direction'),
                device.get('clear_on_fetch', False)
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error adding device: {e}")
            return False
    
    def get_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get device by ID."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM devices WHERE id = ?", (device_id,))
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None
    
    def get_all_devices(self) -> List[Dict[str, Any]]:
        """Get all devices."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM devices ORDER BY name, id")
        return [dict(row) for row in cursor.fetchall()]
    
    def delete_device(self, device_id: str) -> bool:
        """Delete a device and all related data."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM devices WHERE id = ?", (device_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error deleting device: {e}")
            return False
    
    # Employee operations
    def upsert_employee(self, employee: Dict[str, Any]) -> bool:
        """Add or update an employee."""
        try:
            cursor = self.conn.cursor()
            # Check if employee exists to preserve sync_enabled if not provided
            existing = self.get_employee(employee['user_id'], employee['device_id'])
            sync_enabled = employee.get('sync_enabled')
            if sync_enabled is None:
                # Preserve existing value or default to True
                sync_enabled = existing.get('sync_enabled', 1) if existing else 1
            
            cursor.execute("""
                INSERT OR REPLACE INTO employees 
                (user_id, device_id, name, uid, last_seen, sync_enabled, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                employee['user_id'],
                employee['device_id'],
                employee.get('name'),
                employee.get('uid'),
                employee.get('last_seen'),
                sync_enabled
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error upserting employee: {e}")
            return False
    
    def update_employee_sync_enabled(self, user_id: str, device_id: str, sync_enabled: bool) -> bool:
        """Update sync_enabled status for an employee."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE employees 
                SET sync_enabled = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ? AND device_id = ?
            """, (1 if sync_enabled else 0, user_id, device_id))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            print(f"Error updating employee sync_enabled: {e}")
            return False
    
    def get_employees(self, device_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get employees, optionally filtered by device."""
        cursor = self.conn.cursor()
        if device_id:
            cursor.execute(
                "SELECT * FROM employees WHERE device_id = ? ORDER BY name, user_id",
                (device_id,)
            )
        else:
            cursor.execute("SELECT * FROM employees ORDER BY device_id, name, user_id")
        return [dict(row) for row in cursor.fetchall()]
    
    def get_employee(self, user_id: str, device_id: str) -> Optional[Dict[str, Any]]:
        """Get specific employee."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM employees WHERE user_id = ? AND device_id = ?",
            (user_id, device_id)
        )
        row = cursor.fetchone()
        if row:
            return dict(row)
        return None
    
    # Attendance operations
    def add_attendance_log(self, log: Dict[str, Any]) -> int:
        """Add attendance log and return its ID."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                INSERT INTO attendance_logs 
                (user_id, device_id, timestamp, punch, status, sync_status)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                log['user_id'],
                log['device_id'],
                log['timestamp'],
                log.get('punch'),
                log.get('status'),
                log.get('sync_status', 'pending')
            ))
            self.conn.commit()
            return cursor.lastrowid
        except Exception as e:
            print(f"Error adding attendance log: {e}")
            return -1
    
    def update_attendance_sync_status(self, log_id: int, sync_status: str, 
                                     erpnext_record_id: Optional[str] = None,
                                     error_message: Optional[str] = None):
        """Update attendance log sync status."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                UPDATE attendance_logs 
                SET sync_status = ?, erpnext_record_id = ?, error_message = ?,
                    synced_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (sync_status, erpnext_record_id, error_message, log_id))
            self.conn.commit()
        except Exception as e:
            print(f"Error updating attendance sync status: {e}")
    
    def get_attendance_logs(self, device_id: Optional[str] = None,
                           user_id: Optional[str] = None,
                           start_date: Optional[datetime] = None,
                           end_date: Optional[datetime] = None,
                           sync_status: Optional[str] = None,
                           limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get attendance logs with optional filters."""
        cursor = self.conn.cursor()
        query = "SELECT * FROM attendance_logs WHERE 1=1"
        params = []
        
        if device_id:
            query += " AND device_id = ?"
            params.append(device_id)
        if user_id:
            query += " AND user_id = ?"
            params.append(user_id)
        if start_date:
            query += " AND timestamp >= ?"
            params.append(start_date.isoformat())
        if end_date:
            query += " AND timestamp <= ?"
            params.append(end_date.isoformat())
        if sync_status:
            query += " AND sync_status = ?"
            params.append(sync_status)
        
        query += " ORDER BY timestamp DESC"
        
        if limit:
            query += " LIMIT ?"
            params.append(limit)
        
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]
    
    def get_attendance_summary(self, user_id: str, device_id: str,
                               start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Get attendance summary for a user in date range."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT 
                COUNT(*) as total_logs,
                MIN(timestamp) as first_punch,
                MAX(timestamp) as last_punch,
                SUM(CASE WHEN sync_status = 'success' THEN 1 ELSE 0 END) as synced_count,
                SUM(CASE WHEN sync_status = 'failed' THEN 1 ELSE 0 END) as failed_count
            FROM attendance_logs
            WHERE user_id = ? AND device_id = ? 
            AND timestamp >= ? AND timestamp <= ?
        """, (user_id, device_id, start_date.isoformat(), end_date.isoformat()))
        
        row = cursor.fetchone()
        if row:
            return dict(row)
        return {}
    
    # Sync status operations
    def update_sync_status(self, device_id: str, last_pull: Optional[datetime] = None,
                          last_push: Optional[datetime] = None,
                          last_success: Optional[datetime] = None,
                          error_count: Optional[int] = None,
                          last_error: Optional[str] = None):
        """Update sync status for a device."""
        try:
            cursor = self.conn.cursor()
            # Check if record exists
            cursor.execute("SELECT device_id FROM sync_status WHERE device_id = ?", (device_id,))
            exists = cursor.fetchone()
            
            if exists:
                updates = []
                params = []
                if last_pull is not None:
                    updates.append("last_pull = ?")
                    params.append(last_pull.isoformat())
                if last_push is not None:
                    updates.append("last_push = ?")
                    params.append(last_push.isoformat())
                if last_success is not None:
                    updates.append("last_success = ?")
                    params.append(last_success.isoformat())
                if error_count is not None:
                    updates.append("error_count = ?")
                    params.append(error_count)
                if last_error is not None:
                    updates.append("last_error = ?")
                    params.append(last_error)
                
                updates.append("updated_at = CURRENT_TIMESTAMP")
                params.append(device_id)
                
                cursor.execute(
                    f"UPDATE sync_status SET {', '.join(updates)} WHERE device_id = ?",
                    params
                )
            else:
                cursor.execute("""
                    INSERT INTO sync_status 
                    (device_id, last_pull, last_push, last_success, error_count, last_error)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    device_id,
                    last_pull.isoformat() if last_pull else None,
                    last_push.isoformat() if last_push else None,
                    last_success.isoformat() if last_success else None,
                    error_count or 0,
                    last_error
                ))
            self.conn.commit()
        except Exception as e:
            print(f"Error updating sync status: {e}")
    
    def get_sync_status(self, device_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get sync status for device(s)."""
        cursor = self.conn.cursor()
        if device_id:
            cursor.execute("SELECT * FROM sync_status WHERE device_id = ?", (device_id,))
        else:
            cursor.execute("SELECT * FROM sync_status")
        return [dict(row) for row in cursor.fetchall()]
