"""
Configuration validation for BorgDash
"""

import re
import secrets
import string
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Tuple, List
import toml


class ConfigValidationError(Exception):
    """Configuration validation error"""
    pass


class ConfigValidator:
    """Validates job configurations"""
    
    JOB_ID_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')
    MAX_AGE_PATTERN = re.compile(r'^(\d+)([mhd])$')
    
    @staticmethod
    def generate_api_key() -> str:
        """Generate a secure API key"""
        # Generate a 32-character key with URL-safe characters
        alphabet = string.ascii_letters + string.digits + '-_'
        return ''.join(secrets.choice(alphabet) for _ in range(32))
    
    @staticmethod
    def validate_job_id(job_id: str) -> bool:
        """Validate job ID format"""
        if not job_id:
            return False
        return bool(ConfigValidator.JOB_ID_PATTERN.match(job_id))
    
    @staticmethod
    def validate_max_age(max_age: str) -> bool:
        """Validate max_age format (e.g., 1d, 24h, 1440m)"""
        if not max_age:
            return False
        return bool(ConfigValidator.MAX_AGE_PATTERN.match(max_age))
    
    @staticmethod
    def parse_max_age_to_seconds(max_age: str) -> int:
        """Parse max_age string to seconds"""
        match = ConfigValidator.MAX_AGE_PATTERN.match(max_age)
        if not match:
            raise ValueError(f"Invalid max_age format: {max_age}")
        
        value, unit = match.groups()
        value = int(value)
        
        if unit == 'm':  # minutes
            return value * 60
        elif unit == 'h':  # hours
            return value * 3600
        elif unit == 'd':  # days
            return value * 86400
        else:
            raise ValueError(f"Invalid max_age unit: {unit}")
    
    @staticmethod
    def is_backup_overdue(last_backup: datetime, max_age: str) -> bool:
        """Check if backup is overdue based on max_age"""
        try:
            max_age_seconds = ConfigValidator.parse_max_age_to_seconds(max_age)
            cutoff_time = datetime.now() - timedelta(seconds=max_age_seconds)
            return last_backup < cutoff_time
        except (ValueError, TypeError):
            return False
    
    @staticmethod
    def validate_backup_type(backup_type: str) -> bool:
        """Validate backup type"""
        return backup_type in ['borg', 'borgmatic']
    
    @staticmethod
    def validate_job_config(config_data: Dict[str, Any], config_file: str) -> bool:
        """
        Validate job configuration without fixing
        Returns: True if valid, False if invalid
        """
        # Validate job_id
        job_id = config_data.get('job_id', '')
        if not ConfigValidator.validate_job_id(job_id):
            print(f"Invalid job_id '{job_id}' in {config_file}. Must contain only a-zA-Z, 0-9, _, -")
            return False
        
        # Validate backup_type
        backup_type = config_data.get('backup_type', 'borgmatic')
        if not ConfigValidator.validate_backup_type(backup_type):
            print(f"Invalid backup_type '{backup_type}' in {config_file}. Must be 'borg' or 'borgmatic'")
            return False
        
        # Validate max_age
        max_age = config_data.get('max_age', '24h')
        if not ConfigValidator.validate_max_age(max_age):
            print(f"Invalid max_age '{max_age}' in {config_file}. Must match pattern like '24h', '2d', '1w'")
            return False
        
        # Validate API keys exist
        api_keys = config_data.get('api_keys', [])
        if not api_keys:
            print(f"No API keys found in {config_file}. At least one API key is required")
            return False
        
        # Validate API keys format
        for key in api_keys:
            if not isinstance(key, str) or len(key) < 16:
                print(f"Invalid API key format in {config_file}. Keys must be strings with at least 16 characters")
                return False
        
        # Validate required fields
        if 'display_name' not in config_data or not config_data['display_name']:
            print(f"Missing or empty display_name in {config_file}")
            return False
        
        return True
    
    @staticmethod
    def validate_all_configs(config_dir: Path) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
        """
        Validate all job configurations without fixing them
        Returns: Tuple of (valid_configurations, error_messages)
        """
        if not config_dir.exists():
            config_dir.mkdir(parents=True, exist_ok=True)
            return {}, []
        
        valid_configs = {}
        seen_job_ids = {}  # Track job_id -> list of files
        errors = []
        
        # First pass: collect all configs and track duplicates
        all_configs = {}  # filename -> (job_id, config_data)
        
        # Only load primary config files, exclude backup/deleted files
        for config_file in config_dir.glob("*.toml"):
            # Skip backup and deleted files
            if any(pattern in config_file.name for pattern in ['.backup.', '.deleted.', '.bak.']):
                continue
                
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config_data = toml.load(f)
                
                # Validate configuration
                if not ConfigValidator.validate_job_config(config_data, config_file.name):
                    errors.append(f"Validation failed for {config_file.name}")
                    continue
                
                job_id = config_data['job_id']
                
                # Track which files contain which job_id
                if job_id not in seen_job_ids:
                    seen_job_ids[job_id] = []
                seen_job_ids[job_id].append(config_file.name)
                
                all_configs[config_file.name] = (job_id, config_data)
                
            except (toml.TomlDecodeError, KeyError, ValueError, OSError) as e:
                error_msg = f"Error loading {config_file.name}: {str(e)}"
                errors.append(error_msg)
                print(error_msg)
        
        # Second pass: only add configs that don't have duplicates
        for config_file, (job_id, config_data) in all_configs.items():
            if len(seen_job_ids[job_id]) > 1:
                # This job_id appears in multiple files - reject ALL of them
                files_list = ", ".join(seen_job_ids[job_id])
                error_msg = f"Duplicate job_id '{job_id}' found in multiple files: {files_list}. None will be loaded until duplicates are resolved."
                errors.append(error_msg)
                print(error_msg)
            else:
                # Only one file contains this job_id - it's safe to load
                valid_configs[job_id] = config_data
        
        return valid_configs, errors


def validate_configs(config_dir: str) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    """
    Main function to validate all configurations
    Returns: Tuple of (valid_configurations, error_messages)
    """
    config_path = Path(config_dir)
    validator = ConfigValidator()
    return validator.validate_all_configs(config_path)
