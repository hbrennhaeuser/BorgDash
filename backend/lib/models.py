"""
Pydantic models for BorgDash API
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# Configuration Models

class ServerConfig(BaseModel):
    """Server configuration"""
    host: str = Field(default="127.0.0.1", description="Server host address")
    port: int = Field(default=8000, description="Server port")
    debug: bool = Field(default=False, description="Debug mode enabled")
    data_dir: str = Field(default="./data", description="Data directory path")
    config_dir: str = Field(default="./config", description="Configuration directory path")


class AuthConfig(BaseModel):
    """Authentication configuration"""
    username: str = Field(default="admin", description="Admin username")
    password: str = Field(default="admin", description="Admin password (plaintext for now)")
    jwt_secret: str = Field(default="your-jwt-secret-change-this", description="JWT signing secret")
    jwt_expire_hours: int = Field(default=24, description="JWT token expiration hours")
    api_tokens: List[str] = Field(default=["your-api-token-change-this"], description="API tokens for push endpoints")


class KickstartKey(BaseModel):
    """Kickstart key for auto job creation"""
    key: str = Field(..., description="Unique kickstart key")
    created_at: datetime = Field(..., description="Key creation timestamp")
    expires_at: datetime = Field(..., description="Key expiration timestamp")
    used: bool = Field(default=False, description="Whether key has been used")
    created_by: str = Field(..., description="User who created the key")
    description: Optional[str] = Field(None, description="Optional key description")


class JobConfig(BaseModel):
    """Job configuration model"""
    job_id: str = Field(..., description="Unique job identifier")
    display_name: str = Field(..., description="Human-readable job name")
    backup_type: str = Field(default="borgmatic", description="Backup type (borg/borgmatic)")
    max_age: str = Field(default="24h", description="Maximum age before considered overdue")
    api_keys: List[str] = Field(..., description="API keys for this job")
    tags: List[str] = Field(default_factory=list, description="Job tags")
    description: Optional[str] = Field(None, description="Job description")
    
    class Config:
        extra = "allow"  # Allow additional fields for extensibility


class Config(BaseModel):
    """Main application configuration"""
    server: ServerConfig = Field(default_factory=ServerConfig, description="Server configuration")
    auth: AuthConfig = Field(default_factory=AuthConfig, description="Authentication configuration")


# API Request/Response Models

class ConfigResponse(BaseModel):
    """Response model for configuration data"""
    success: bool = Field(..., description="Operation success status")
    message: str = Field(..., description="Response message")
    data: Optional[Dict[str, Any]] = Field(default=None, description="Response data")


class GlobalConfigRequest(BaseModel):
    """Request model for global configuration updates"""
    server: Optional[Dict[str, Any]] = Field(None, description="Server configuration updates")
    auth: Optional[Dict[str, Any]] = Field(None, description="Auth configuration updates")


class JobConfigRequest(BaseModel):
    """Request model for job configuration"""
    job_id: str = Field(..., description="Job identifier")
    display_name: str = Field(..., description="Job display name")
    backup_type: str = Field(default="borgmatic", description="Backup type")
    max_age: str = Field(default="24h", description="Maximum backup age")
    tags: List[str] = Field(default_factory=list, description="Job tags")
    description: Optional[str] = Field(None, description="Job description")


class JobConfigResponse(BaseModel):
    """Response model for job configuration"""
    job_id: str = Field(..., description="Job identifier")
    display_name: str = Field(..., description="Job display name")
    backup_type: str = Field(..., description="Backup type")
    max_age: str = Field(..., description="Maximum backup age")
    tags: List[str] = Field(..., description="Job tags")
    description: Optional[str] = Field(None, description="Job description")
    has_api_keys: bool = Field(..., description="Whether job has API keys")
    api_key_count: int = Field(..., description="Number of API keys")
    created_at: Optional[datetime] = Field(default=None, description="Job creation timestamp")
    updated_at: Optional[datetime] = Field(default=None, description="Job last update timestamp")


class CreateJobRequest(BaseModel):
    """Request model for creating a new job"""
    job_id: str = Field(..., description="Job identifier")
    display_name: Optional[str] = Field(None, description="Job display name")
    backup_type: str = Field(default="borgmatic", description="Backup type")
    max_age: str = Field(default="24h", description="Maximum backup age")
    tags: List[str] = Field(default_factory=list, description="Job tags")
    description: Optional[str] = Field(None, description="Job description")


class KickstartKeyRequest(BaseModel):
    """Request model for creating kickstart keys"""
    description: Optional[str] = Field(None, description="Key description")
    expire_hours: int = Field(default=24, description="Key expiration hours")


class KickstartKeyResponse(BaseModel):
    """Response model for kickstart keys"""
    key: str = Field(..., description="Kickstart key")
    created_at: datetime = Field(..., description="Key creation timestamp")
    expires_at: datetime = Field(..., description="Key expiration timestamp")
    used: bool = Field(..., description="Whether key has been used")
    created_by: str = Field(..., description="User who created the key")
    description: Optional[str] = Field(None, description="Key description")


class KickstartCheckRequest(BaseModel):
    """Request model for checking job existence"""
    job_id: str = Field(..., description="Job identifier to check")


class KickstartCheckResponse(BaseModel):
    """Response model for job existence check"""
    exists: bool = Field(..., description="Whether job exists")
    job_id: str = Field(..., description="Job identifier")
    message: str = Field(..., description="Status message")


class KickstartBootstrapRequest(BaseModel):
    """Request model for job bootstrap"""
    job_id: str = Field(..., description="Job identifier")
    display_name: Optional[str] = Field(None, description="Job display name")
    backup_type: str = Field(default="borgmatic", description="Backup type")
    tags: List[str] = Field(default_factory=list, description="Job tags")
    description: Optional[str] = Field(None, description="Job description")


class ReloadConfigResponse(BaseModel):
    """Response model for config reload"""
    success: bool = Field(..., description="Reload success status")
    message: str = Field(..., description="Reload message")
    reloaded_at: datetime = Field(..., description="Reload timestamp")
    changes_detected: bool = Field(..., description="Whether changes were detected")


# Data Models


class Archive(BaseModel):
    """Backup archive model"""
    name: str = Field(..., description="Archive name")
    createdAt: datetime = Field(..., description="Archive creation timestamp")
    originalSize: str = Field(..., description="Original data size")
    compressedSize: str = Field(..., description="Compressed size")
    deduplicatedSize: str = Field(..., description="Deduplicated size")


class BackupRun(BaseModel):
    """Backup run model"""
    id: str = Field(..., description="Unique run identifier")
    status: str = Field(..., description="Run status (success, warning, error)")
    timestamp: datetime = Field(..., description="Run start timestamp")
    timestampRelative: Optional[str] = Field(None, description="Run timestamp relative time (e.g., '2 hours ago')")
    duration: Optional[str] = Field(None, description="Run duration")
    endTimestamp: Optional[datetime] = Field(None, description="Run end timestamp")


class JobStats(BaseModel):
    """Job statistics model"""
    archiveCount: int = Field(default=0, description="Total number of archives")
    fullSize: str = Field(default="0 B", description="Total original data size")
    compressedSize: str = Field(default="0 B", description="Total compressed size")
    deduplicatedSize: str = Field(default="0 B", description="Total deduplicated size")
    compressionRatio: str = Field(default="0%", description="Compression efficiency")


class JobSummary(BaseModel):
    """Job summary for dashboard list"""
    jobId: str = Field(..., description="Unique job identifier")
    name: str = Field(..., description="Job display name")
    status: str = Field(..., description="Current job status")
    scheduleStatus: str = Field(..., description="Schedule compliance status")
    lastBackup: Optional[datetime] = Field(None, description="Last backup timestamp")
    lastBackupRelative: Optional[str] = Field(None, description="Last backup relative time (e.g., '2 days ago')")
    lastSuccessfulBackup: Optional[datetime] = Field(None, description="Last successful backup timestamp")
    lastSuccessfulBackupRelative: Optional[str] = Field(None, description="Last successful backup relative time")
    tags: List[str] = Field(default_factory=list, description="Job tags")
    stats: JobStats = Field(default=JobStats(), description="Job statistics")


class BackupEvent(BaseModel):
    """Backup event model"""
    id: str = Field(..., description="Unique event identifier")
    type: str = Field(..., description="Event type (start, stop, success, failed, log, info)")
    timestamp: datetime = Field(..., description="Event timestamp")
    timestampRelative: Optional[str] = Field(None, description="Event timestamp relative time")
    message: str = Field(..., description="Event message/summary")
    hasInfo: bool = Field(False, description="Whether this event has expandable info")
    extra: Optional[Dict[str, Any]] = Field(None, description="Additional event data")


class PushEventRequest(BaseModel):
    """Request model for pushing events"""
    job_id: str = Field(..., description="Job identifier")
    type: str = Field(..., description="Event type")
    message: str = Field(..., description="Event message/summary")
    info: Optional[str] = Field(None, description="Optional detailed info/log content")
    extra: Optional[Dict[str, Any]] = Field(None, description="Additional event data")


class Job(JobSummary):
    """Detailed job model"""
    description: Optional[str] = Field(None, description="Job description")
    backupType: str = Field("borgmatic", description="Backup type (borg/borgmatic)")
    maxAge: str = Field("24h", description="Maximum age before considered overdue")
    config: Optional[Dict[str, Any]] = Field(None, description="Additional configuration")
