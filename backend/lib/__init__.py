"""
BorgDash library package
"""

# Configuration models and functions
from .models import (
    Config, ServerConfig, AuthConfig, JobConfig, KickstartKey,
    ConfigResponse, GlobalConfigRequest, JobConfigRequest, JobConfigResponse,
    CreateJobRequest, KickstartKeyRequest, KickstartKeyResponse,
    KickstartCheckRequest, KickstartCheckResponse, KickstartBootstrapRequest,
    ReloadConfigResponse,
    Job, JobSummary, BackupRun, Archive, JobStats, BackupEvent, PushEventRequest
)
from .config import (
    load_config, save_config,
    get_all_job_configs, get_job_config, save_job_config, delete_job_config,
    create_default_job_config,
    create_kickstart_key, verify_kickstart_key, use_kickstart_key,
    get_all_kickstart_keys, cleanup_expired_kickstart_keys
)

__all__ = [
    # Config models
    'Config', 'ServerConfig', 'AuthConfig', 'JobConfig', 'KickstartKey',
    # API models
    'ConfigResponse', 'GlobalConfigRequest', 'JobConfigRequest', 'JobConfigResponse',
    'CreateJobRequest', 'KickstartKeyRequest', 'KickstartKeyResponse',
    'KickstartCheckRequest', 'KickstartCheckResponse', 'KickstartBootstrapRequest',
    'ReloadConfigResponse',
    # Data models
    'Job', 'JobSummary', 'BackupRun', 'Archive', 'JobStats', 'BackupEvent', 'PushEventRequest',
    # Config functions
    'load_config', 'save_config',
    'get_all_job_configs', 'get_job_config', 'save_job_config', 'delete_job_config',
    'create_default_job_config',
    # Kickstart functions
    'create_kickstart_key', 'verify_kickstart_key', 'use_kickstart_key',
    'get_all_kickstart_keys', 'cleanup_expired_kickstart_keys',
]
