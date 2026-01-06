"""
Migration script to import existing local_config.py and status.json into SQLite database.
This script is self-contained and can be run from anywhere.
"""
import sys
import os
import json
import argparse
from pathlib import Path
from datetime import datetime
import importlib.util

# Add current directory to path (for app imports)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import Database


def migrate_from_local_config(config_path: str, db: Database):
    """
    Migrate configuration from local_config.py to database.
    
    Args:
        config_path: Path to local_config.py
        db: Database instance
    """
    print(f"Migrating from {config_path}...")
    
    try:
        # Load local_config as module
        spec = importlib.util.spec_from_file_location("local_config", config_path)
        if spec is None or spec.loader is None:
            print(f"Error: Could not load {config_path}")
            return False
        
        config_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(config_module)
        
        # Migrate ERPNext settings
        if hasattr(config_module, 'ERPNEXT_API_KEY'):
            db.set_config('erpnext_api_key', config_module.ERPNEXT_API_KEY)
        if hasattr(config_module, 'ERPNEXT_API_SECRET'):
            db.set_config('erpnext_api_secret', config_module.ERPNEXT_API_SECRET)
        if hasattr(config_module, 'ERPNEXT_URL'):
            db.set_config('erpnext_url', config_module.ERPNEXT_URL)
        if hasattr(config_module, 'ERPNEXT_VERSION'):
            db.set_config('erpnext_version', str(config_module.ERPNEXT_VERSION))
        
        # Migrate sync settings
        if hasattr(config_module, 'PULL_FREQUENCY'):
            db.set_config('sync_frequency', str(config_module.PULL_FREQUENCY))
        if hasattr(config_module, 'IMPORT_START_DATE'):
            import_date = config_module.IMPORT_START_DATE
            if import_date:
                db.set_config('import_start_date', str(import_date))
        if hasattr(config_module, 'LOGS_DIRECTORY'):
            db.set_config('log_directory', config_module.LOGS_DIRECTORY)
        
        # Migrate allowed exceptions
        if hasattr(config_module, 'allowed_exceptions'):
            exceptions = config_module.allowed_exceptions
            if isinstance(exceptions, list):
                db.set_config('allowed_exceptions', ','.join(map(str, exceptions)))
        
        # Migrate devices
        if hasattr(config_module, 'devices'):
            devices = config_module.devices
            for device in devices:
                device_dict = {
                    'id': device.get('device_id', ''),
                    'name': device.get('name'),
                    'ip': device.get('ip', ''),
                    'port': device.get('port', 4370),
                    'latitude': device.get('latitude'),
                    'longitude': device.get('longitude'),
                    'punch_direction': device.get('punch_direction'),
                    'clear_on_fetch': device.get('clear_from_device_on_fetch', False)
                }
                if device_dict['id'] and device_dict['ip']:
                    db.add_device(device_dict)
                    print(f"  Migrated device: {device_dict['id']}")
        
        print("Migration from local_config.py completed successfully")
        return True
        
    except Exception as e:
        print(f"Error migrating from local_config.py: {e}")
        import traceback
        traceback.print_exc()
        return False


def migrate_from_status_json(status_path: str, db: Database):
    """
    Migrate status from status.json to database.
    
    Args:
        status_path: Path to status.json
        db: Database instance
    """
    print(f"Migrating from {status_path}...")
    
    try:
        import pickledb
        
        # Try to load status.json
        if hasattr(pickledb, 'PickleDB'):
            status_db = pickledb.PickleDB(status_path, auto_dump=False)
        elif hasattr(pickledb, 'load'):
            status_db = pickledb.load(status_path, True)
        else:
            print("Error: Could not load pickledb")
            return False
        
        # Migrate sync timestamps
        devices = db.get_all_devices()
        for device in devices:
            device_id = device.get('id')
            
            # Get pull timestamp
            pull_key = f'{device_id}_pull_timestamp'
            if hasattr(status_db, 'get'):
                pull_timestamp = status_db.get(pull_key)
            else:
                pull_timestamp = None
            
            # Get push timestamp
            push_key = f'{device_id}_push_timestamp'
            if hasattr(status_db, 'get'):
                push_timestamp = status_db.get(push_key)
            else:
                push_timestamp = None
            
            # Convert to datetime if string
            if pull_timestamp and isinstance(pull_timestamp, str):
                try:
                    pull_timestamp = datetime.fromisoformat(pull_timestamp.replace(' ', 'T'))
                except:
                    try:
                        pull_timestamp = datetime.strptime(pull_timestamp, "%Y-%m-%d %H:%M:%S.%f")
                    except:
                        pull_timestamp = None
            
            if push_timestamp and isinstance(push_timestamp, str):
                try:
                    push_timestamp = datetime.fromisoformat(push_timestamp.replace(' ', 'T'))
                except:
                    try:
                        push_timestamp = datetime.strptime(push_timestamp, "%Y-%m-%d %H:%M:%S.%f")
                    except:
                        push_timestamp = None
            
            # Update sync status
            if pull_timestamp or push_timestamp:
                db.update_sync_status(
                    device_id=device_id,
                    last_pull=pull_timestamp,
                    last_push=push_timestamp,
                    last_success=push_timestamp  # Assume push means success
                )
                print(f"  Migrated status for device: {device_id}")
        
        print("Migration from status.json completed successfully")
        return True
        
    except Exception as e:
        print(f"Error migrating from status.json: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main migration function."""
    parser = argparse.ArgumentParser(
        description="SyncNext Migration Script - Import existing configuration into SQLite database"
    )
    parser.add_argument(
        '--config',
        type=str,
        help='Path to local_config.py file (optional, will search common locations if not provided)'
    )
    parser.add_argument(
        '--status',
        type=str,
        help='Path to status.json file (optional, will search common locations if not provided)'
    )
    parser.add_argument(
        '--search-parent',
        action='store_true',
        help='Search parent directory for config files (for backward compatibility)'
    )
    
    args = parser.parse_args()
    
    print("SyncNext Migration Script")
    print("=" * 50)
    
    # Initialize database
    db_path = os.path.join(os.path.expanduser("~"), ".syncnext", "syncnext.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    db = Database(db_path)
    
    success = True
    
    # Determine config path
    config_path = None
    if args.config:
        config_path = Path(args.config)
    elif args.search_parent:
        # Backward compatibility: search parent directory
        base_dir = Path(__file__).parent.parent
        config_path = base_dir / "local_config.py"
    else:
        # Search common locations
        search_paths = [
            Path(__file__).parent.parent / "local_config.py",  # Parent directory
            Path.cwd() / "local_config.py",  # Current working directory
            Path.home() / "local_config.py",  # Home directory
        ]
        for path in search_paths:
            if path.exists():
                config_path = path
                break
    
    # Migrate from local_config.py
    if config_path and config_path.exists():
        if not migrate_from_local_config(str(config_path), db):
            success = False
    else:
        if args.config:
            print(f"Warning: {config_path} not found, skipping...")
        else:
            print("Info: local_config.py not found in common locations, skipping...")
            print("  Use --config <path> to specify the path manually")
    
    # Determine status path
    status_path = None
    if args.status:
        status_path = Path(args.status)
    elif args.search_parent:
        # Backward compatibility: search parent directory
        base_dir = Path(__file__).parent.parent
        status_path = base_dir / "logs" / "status.json"
    else:
        # Search common locations
        search_paths = [
            Path(__file__).parent.parent / "logs" / "status.json",  # Parent directory
            Path.cwd() / "logs" / "status.json",  # Current working directory
            Path.cwd() / "status.json",  # Current working directory (root)
        ]
        for path in search_paths:
            if path.exists():
                status_path = path
                break
    
    # Migrate from status.json
    if status_path and status_path.exists():
        if not migrate_from_status_json(str(status_path), db):
            success = False
    else:
        if args.status:
            print(f"Warning: {status_path} not found, skipping...")
        else:
            print("Info: status.json not found in common locations, skipping...")
            print("  Use --status <path> to specify the path manually")
    
    # Close database
    db.close()
    
    if success:
        print("\nMigration completed successfully!")
        print(f"Database created at: {db_path}")
    else:
        print("\nMigration completed with errors. Please check the output above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
