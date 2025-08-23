"""
BorgDash library package
"""

# JSend response models and helpers
from .models import (
    JSendSuccessResponse, JSendFailResponse, JSendErrorResponse, JSendResponse,
    ApiRequest, success_response, fail_response, error_response,
    # Configuration models
    Config, ServerConfig, AuthConfig, JobConfig, KickstartKey,
    # Request models
    GlobalConfigRequest, JobConfigRequest, CreateJobRequest, 
    KickstartKeyRequest, KickstartBootstrapRequest,
    # Data models for JSend responses
    # JSend Data Models
    JobConfigData,
    KickstartKeyData,
    JobExistsData,
    ConfigReloadData,
    HealthData, AuthTokenData, PaginatedData, ChartData,
    # Legacy data models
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
    # JSend response models
    'JSendSuccessResponse', 'JSendFailResponse', 'JSendErrorResponse', 'JSendResponse',
    'ApiRequest', 'success_response', 'fail_response', 'error_response',
    # Config models
    'Config', 'ServerConfig', 'AuthConfig', 'JobConfig', 'KickstartKey',
    # Request models
    'GlobalConfigRequest', 'JobConfigRequest', 'CreateJobRequest',
    'KickstartKeyRequest', 'KickstartBootstrapRequest',
    # Data models for JSend responses
    'JobConfigData', 'KickstartKeyData', 'JobExistsData', 'ConfigReloadData',
    'HealthData', 'AuthTokenData', 'PaginatedData', 'ChartData',
    # Legacy data models
    'Job', 'JobSummary', 'BackupRun', 'Archive', 'JobStats', 'BackupEvent', 'PushEventRequest',
    # Config functions
    'load_config', 'save_config',
    'get_all_job_configs', 'get_job_config', 'save_job_config', 'delete_job_config',
    'create_default_job_config',
    # Kickstart functions
    'create_kickstart_key', 'verify_kickstart_key', 'use_kickstart_key',
    'get_all_kickstart_keys', 'cleanup_expired_kickstart_keys',
]
