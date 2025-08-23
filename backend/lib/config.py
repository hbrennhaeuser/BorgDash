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


# Global error tracking
_config_errors: List[str] = []


def get_config_errors() -> List[str]:
    """Get current configuration errors"""
    return _config_errors.copy()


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
    global _config_errors
    try:
        configs, errors = validate_configs(config_dir)
        _config_errors = errors  # Store errors globally
        return configs
    except Exception as e:
        error_msg = f"Configuration loading failed: {e}"
        _config_errors = [error_msg]
        print(error_msg)
        # Return empty dict if loading completely fails
        return {}


def get_job_config(config_dir: str, job_id: str) -> Optional[JobConfig]:
    """Load a specific job configuration"""
    try:
        config_file = Path(config_dir) / f"{job_id}.toml"
        if not config_file.exists():
            return None
        
        with open(config_file, 'r') as f:
            config_data = toml.load(f)
        
        return JobConfig(**config_data)
    except Exception as e:
        print(f"Error loading job config for {job_id}: {e}")
        return None


def save_job_config(config_dir: str, job_config: JobConfig, backup: bool = True) -> bool:
    """Save a job configuration to file"""
    try:
        config_path = Path(config_dir)
        config_path.mkdir(parents=True, exist_ok=True)
        
        config_file = config_path / f"{job_config.job_id}.toml"
        
        # Create backup if requested and file exists
        if backup and config_file.exists():
            backup_file = config_file.with_suffix(f'.{datetime.now().strftime("%Y%m%d_%H%M%S")}.toml.backup')
            shutil.copy2(config_file, backup_file)
        
        # Convert to dict and save
        config_dict = job_config.model_dump(exclude_none=True)
        with open(config_file, 'w') as f:
            toml.dump(config_dict, f)
        
        return True
    except Exception as e:
        print(f"Error saving job config for {job_config.job_id}: {e}")
        return False


def delete_job_config(config_dir: str, job_id: str, backup: bool = True) -> bool:
    """Delete a job configuration file"""
    try:
        config_file = Path(config_dir) / f"{job_id}.toml"
        if not config_file.exists():
            return False
        
        # Create backup if requested
        if backup:
            backup_file = config_file.with_suffix(f'.deleted.{datetime.now().strftime("%Y%m%d_%H%M%S")}.toml')
            shutil.move(config_file, backup_file)
        else:
            config_file.unlink()
        
        return True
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
