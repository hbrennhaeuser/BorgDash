"""
API models for configuration management
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from pydantic import BaseModel


class ConfigResponse(BaseModel):
    """Response model for configuration data"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


class GlobalConfigRequest(BaseModel):
    """Request model for global configuration updates"""
    server: Optional[Dict[str, Any]] = None
    auth: Optional[Dict[str, Any]] = None


class JobConfigRequest(BaseModel):
    """Request model for job configuration"""
    job_id: str
    display_name: str
    backup_type: str = "borgmatic"
    max_age: str = "24h"
    tags: List[str] = []
    description: Optional[str] = None
    # api_keys are managed separately for security


class JobConfigResponse(BaseModel):
    """Response model for job configuration"""
    job_id: str
    display_name: str
    backup_type: str
    max_age: str
    tags: List[str]
    description: Optional[str]
    has_api_keys: bool
    api_key_count: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CreateJobRequest(BaseModel):
    """Request model for creating a new job"""
    job_id: str
    display_name: Optional[str] = None
    backup_type: str = "borgmatic"
    max_age: str = "24h"
    tags: List[str] = []
    description: Optional[str] = None
    api_keys: List[str] = []


class KickstartKeyRequest(BaseModel):
    """Request model for creating kickstart keys"""
    description: Optional[str] = None
    expire_hours: int = 24


class KickstartKeyResponse(BaseModel):
    """Response model for kickstart keys"""
    key: str
    created_at: datetime
    expires_at: datetime
    used: bool
    created_by: str
    description: Optional[str]


class KickstartCheckRequest(BaseModel):
    """Request model for checking job existence"""
    job_id: str


class KickstartCheckResponse(BaseModel):
    """Response model for job existence check"""
    exists: bool
    job_id: str
    message: str


class KickstartBootstrapRequest(BaseModel):
    """Request model for job bootstrap"""
    job_id: str
    display_name: Optional[str] = None
    backup_type: str = "borgmatic"
    tags: List[str] = []
    description: Optional[str] = None


class ReloadConfigResponse(BaseModel):
    """Response model for config reload"""
    success: bool
    message: str
    reloaded_at: datetime
    changes_detected: bool
