"""
Configuration management for BorgDash
"""

import toml
import uuid
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from .models import Config, ServerConfig, AuthConfig, JobConfig, KickstartKey
from .validation import validate_configs, ConfigValidator


# Global variables for configuration management
_config_errors: List[str] = []
_job_file_mapping: Dict[str, str] = {}  # job_id -> file_path
_last_scan_time: Optional[datetime] = None
_config_cache: Dict[str, Dict[str, Any]] = {}


def get_config_errors() -> List[str]:
    """Get current configuration errors"""
    return _config_errors.copy()


def force_config_refresh(config_dir: str) -> None:
    """Force a refresh of the configuration cache"""
    global _last_scan_time
    _last_scan_time = None  # This will force a refresh on next access
    _update_config_cache(config_dir)


def get_job_file_mapping() -> Dict[str, str]:
    """Get a copy of the current job_id -> file_path mapping"""
    return _job_file_mapping.copy()


def _scan_config_directory(config_dir: str) -> Dict[str, str]:
    """
    Scan config directory and build job_id -> file_path mapping
    Returns: Dict mapping job_id to full file path
    """
    config_path = Path(config_dir)
    if not config_path.exists():
        return {}
    
    job_file_mapping = {}
    
    # Only scan primary config files, exclude backup/deleted files
    for config_file in config_path.glob("*.toml"):
        # Skip backup and deleted files
        if any(pattern in config_file.name for pattern in ['.backup.', '.deleted.', '.bak.']):
            continue
            
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config_data = toml.load(f)
            
            job_id = config_data.get('job_id')
            if job_id:
                if job_id in job_file_mapping:
                    # Duplicate job_id found - this will be handled in validation
                    print(f"Warning: Duplicate job_id '{job_id}' found in {config_file} and {job_file_mapping[job_id]}")
                else:
                    job_file_mapping[job_id] = str(config_file)
                    
        except Exception as e:
            print(f"Error scanning config file {config_file}: {e}")
    
    return job_file_mapping


def _update_config_cache(config_dir: str) -> None:
    """Update the global config cache and file mapping"""
    global _job_file_mapping, _last_scan_time, _config_cache, _config_errors
    
    # Update file mapping
    _job_file_mapping = _scan_config_directory(config_dir)
    _last_scan_time = datetime.now()
    
    # Update config cache
    configs, errors = validate_configs(config_dir)
    _config_cache = configs
    _config_errors = errors


def clear_config_errors() -> None:
    """Clear configuration errors"""
    global _config_errors
    _config_errors = []


def get_system_health() -> Dict[str, Any]:
    """Get comprehensive system health information"""
    health_info = {
        "config_errors": _config_errors.copy(),
        "config_error_count": len(_config_errors),
        "has_config_errors": len(_config_errors) > 0,
        "timestamp": datetime.now().isoformat(),
    }
    
    # Add additional health checks as needed
    return health_info


def load_config(config_path: str) -> Config:
    """Load configuration from TOML file"""
    config_file = Path(config_path)
    
    if config_file.exists():
        try:
            with open(config_file, 'r') as f:
                config_data = toml.load(f)
            return Config(**config_data)
        except Exception as e:
            print(f"Error loading config from {config_path}: {e}")
            print("Using default configuration")
    else:
        print(f"Config file {config_path} not found, using defaults")
    
    return Config()


def save_config(config: Config, config_path: str, backup: bool = True) -> bool:
    """Save configuration to TOML file with optional backup"""
    try:
        config_file = Path(config_path)
        
        # Create backup if requested and file exists
        if backup and config_file.exists():
            backup_path = config_file.with_suffix(f'.{datetime.now().strftime("%Y%m%d_%H%M%S")}.toml.backup')
            shutil.copy2(config_file, backup_path)
        
        # Ensure parent directory exists
        config_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Convert config to dict and save
        config_dict = config.model_dump()
        with open(config_file, 'w') as f:
            toml.dump(config_dict, f)
        
        return True
    except Exception as e:
        print(f"Error saving config to {config_path}: {e}")
        return False


def get_all_job_configs(config_dir: str) -> Dict[str, Dict[str, Any]]:
    """Load and validate all job configurations"""
    try:
        _update_config_cache(config_dir)
        return _config_cache.copy()
    except Exception as e:
        error_msg = f"Configuration loading failed: {e}"
        global _config_errors
        _config_errors = [error_msg]
        print(error_msg)
        return {}


def get_job_config(config_dir: str, job_id: str) -> Optional[JobConfig]:
    """Load a specific job configuration using the file mapping"""
    try:
        # Update cache if needed
        if job_id not in _job_file_mapping:
            _update_config_cache(config_dir)
        
        # Get file path from mapping
        config_file_path = _job_file_mapping.get(job_id)
        if not config_file_path:
            return None
        
        config_file = Path(config_file_path)
        if not config_file.exists():
            # File was deleted, update cache
            _update_config_cache(config_dir)
            return None
        
        with open(config_file, 'r') as f:
            config_data = toml.load(f)
        
        return JobConfig(**config_data)
    except Exception as e:
        print(f"Error loading job config for {job_id}: {e}")
        return None


def save_job_config(config_dir: str, job_config: JobConfig, backup: bool = True) -> bool:
    """Save a job configuration to file and update mapping"""
    try:
        config_path = Path(config_dir)
        config_path.mkdir(parents=True, exist_ok=True)
        
        # Use a clean filename based on job_id (this is still reasonable for new files)
        config_file = config_path / f"{job_config.job_id}.toml"
        
        # Convert to dict and save
        config_dict = job_config.model_dump(exclude_none=True)
        with open(config_file, 'w') as f:
            toml.dump(config_dict, f)
        
        # Update the file mapping
        global _job_file_mapping
        _job_file_mapping[job_config.job_id] = str(config_file)
        
        return True
    except Exception as e:
        print(f"Error saving job config for {job_config.job_id}: {e}")
        return False


def delete_job_config(config_dir: str, job_id: str, backup: bool = True) -> bool:
    """Delete a job configuration file and all its backup files using the mapping"""
    try:
        config_path = Path(config_dir)
        deleted_any = False
        
        # Get the actual file path from mapping
        global _job_file_mapping
        if job_id not in _job_file_mapping:
            _update_config_cache(config_dir)
        
        config_file_path = _job_file_mapping.get(job_id)
        if config_file_path:
            main_config_file = Path(config_file_path)
            if main_config_file.exists():
                main_config_file.unlink()
                deleted_any = True
                print(f"Deleted main config file: {main_config_file}")
        
        # Also delete any backup files that might exist with the old naming convention
        # This is for cleanup of legacy files
        patterns_to_delete = [
            f"{job_id}.toml",  # Standard filename
            f"{job_id}.backup.toml",
            f"{job_id}.bak.toml", 
            f"{job_id}.deleted.*.toml"
        ]
        
        # Use glob to find all related files
        for pattern in patterns_to_delete:
            for backup_file in config_path.glob(pattern):
                if backup_file.exists():
                    backup_file.unlink()
                    deleted_any = True
                    print(f"Deleted backup file: {backup_file}")
        
        # Also find any files that start with job_id and contain backup patterns
        for backup_file in config_path.glob(f"{job_id}.*"):
            if any(backup_pattern in backup_file.name for backup_pattern in ['.backup.', '.deleted.', '.bak.']):
                backup_file.unlink()
                deleted_any = True
                print(f"Deleted related backup file: {backup_file}")
        
        # Remove from mapping
        if job_id in _job_file_mapping:
            del _job_file_mapping[job_id]
        
        return deleted_any
    except Exception as e:
        print(f"Error deleting job config for {job_id}: {e}")
        return False


def create_default_job_config(job_id: str, display_name: Optional[str] = None) -> JobConfig:
    """Create a default job configuration"""
    if not ConfigValidator.validate_job_id(job_id):
        raise ValueError(f"Invalid job_id: {job_id}")
    
    # Generate API key
    api_key = ConfigValidator.generate_api_key()
    
    # Use provided display name or generate from job_id
    if not display_name:
        display_name = job_id.replace('-', ' ').replace('_', ' ').title()
    
    return JobConfig(
        job_id=job_id,
        display_name=display_name,
        backup_type="borgmatic",
        max_age="24h",
        api_keys=[api_key],
        tags=[],
        description=f"Auto-created job configuration for {job_id}"
    )


# Kickstart Key Management
_kickstart_keys: Dict[str, KickstartKey] = {}


def create_kickstart_key(created_by: str, description: Optional[str] = None, 
                        expire_hours: int = 24) -> KickstartKey:
    """Create a new kickstart key for auto job creation"""
    key = f"kickstart_{uuid.uuid4().hex}"
    now = datetime.now()
    expires_at = now + timedelta(hours=expire_hours)
    
    kickstart_key = KickstartKey(
        key=key,
        created_at=now,
        expires_at=expires_at,
        created_by=created_by,
        description=description
    )
    
    _kickstart_keys[key] = kickstart_key
    return kickstart_key


def verify_kickstart_key(key: str) -> Optional[KickstartKey]:
    """Verify and return a kickstart key if valid"""
    kickstart_key = _kickstart_keys.get(key)
    if not kickstart_key:
        return None
    
    # Check if expired
    if datetime.now() > kickstart_key.expires_at:
        return None
    
    # Check if already used
    if kickstart_key.used:
        return None
    
    return kickstart_key


def use_kickstart_key(key: str) -> bool:
    """Mark a kickstart key as used"""
    kickstart_key = _kickstart_keys.get(key)
    if not kickstart_key:
        return False
    
    kickstart_key.used = True
    return True


def cleanup_backup_files(config_dir: str) -> int:
    """Clean up all backup/deleted config files in the config directory"""
    try:
        config_path = Path(config_dir)
        if not config_path.exists():
            return 0
            
        deleted_count = 0
        
        # Find and delete all backup files
        for config_file in config_path.glob("*.toml"):
            # Delete files with backup patterns in their names
            if any(pattern in config_file.name for pattern in ['.backup.', '.deleted.', '.bak.']):
                config_file.unlink()
                deleted_count += 1
                print(f"Cleaned up backup file: {config_file}")
        
        return deleted_count
    except Exception as e:
        print(f"Error cleaning up backup files: {e}")
        return 0


def get_all_kickstart_keys() -> List[KickstartKey]:
    """Get all kickstart keys (admin only)"""
    return list(_kickstart_keys.values())


def cleanup_expired_kickstart_keys() -> int:
    """Remove expired kickstart keys and return count removed"""
    now = datetime.now()
    expired_keys = [
        key for key, kickstart_key in _kickstart_keys.items()
        if now > kickstart_key.expires_at
    ]
    
    for key in expired_keys:
        del _kickstart_keys[key]
    
    return len(expired_keys)
