#!/usr/bin/env python3
# BorgDash Backend Server
# A FastAPI-based backup monitoring dashboard for Borg/Borgmatic systems.

import os
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse, FileResponse
from lib.models import (
    # JSend response models
    JSendResponse, success_response, fail_response, error_response,
    # Data models
    Job, BackupRun, JobSummary, PushEventRequest,
    JobConfigData, KickstartKeyData, JobExistsData, ConfigReloadData,
    HealthData, DetailedHealthData, AuthTokenData, PaginatedData, ChartData,
    # Configuration models
    Config, JobConfig, ServerConfig, AuthConfig, KickstartKey,
    # Request models
    GlobalConfigRequest, JobConfigRequest, CreateJobRequest,
    KickstartKeyRequest, KickstartBootstrapRequest
)
from lib.config import (
    load_config, save_config,
    get_all_job_configs, get_job_config, save_job_config, delete_job_config,
    create_default_job_config, create_kickstart_key, verify_kickstart_key, 
    use_kickstart_key, get_all_kickstart_keys, cleanup_expired_kickstart_keys,
    get_config_errors, get_system_health
)
from lib.storage import DataStorage
from lib.auth import AuthManager, LoginRequest, LoginResponse
from lib.push_models import (
    PushStatusRequest, BorgInfoRequest, BorgmaticInfoRequest, 
    BorgmaticRinfoRequest, PushResponse
)


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global variables
config: Config
storage: DataStorage
auth_manager: AuthManager


async def get_api_token(credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> str:
    """Dependency to get API token for job validation"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not auth_manager.verify_api_token(credentials.credentials):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return credentials.credentials


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> str:
    """Dependency to get current authenticated user"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    username = auth_manager.verify_token(credentials.credentials)
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return username


async def get_kickstart_token(credentials: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> str:
    """Dependency to validate kickstart key for job bootstrapping"""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kickstart key required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    kickstart_key = verify_kickstart_key(credentials.credentials)
    if kickstart_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired kickstart key",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return credentials.credentials


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global config, storage, auth_manager
    
    # Startup
    logger.info("Starting BorgDash Backend...")
    
    # Config path detection with debugging
    config_path = os.environ.get("BORGDASH_CONFIG", "/config/config.toml")
    logger.info(f"Config path: {config_path}")
    logger.info(f"Config path exists: {Path(config_path).exists()}")
    logger.info(f"Config path absolute: {Path(config_path).absolute()}")
    
    config = load_config(config_path)
    storage = DataStorage(config)
    auth_manager = AuthManager(config)
    
    # Ensure data directories exist
    storage.ensure_directories()
    
    # Debug config directory contents
    config_dir_path = Path(config.server.config_dir)
    logger.info(f"Config directory: {config_dir_path.absolute()}")
    logger.info(f"Config directory exists: {config_dir_path.exists()}")
    
    if config_dir_path.exists():
        try:
            config_files = list(config_dir_path.glob("*.toml"))
            logger.info(f"Config files found: {[str(f) for f in config_files]}")
            
            # List all files in config directory for debugging
            all_files = list(config_dir_path.iterdir())
            logger.info(f"All files in config directory: {[str(f) for f in all_files]}")
        except Exception as e:
            logger.warning(f"Could not list config directory contents: {e}")
    else:
        logger.warning(f"Config directory does not exist: {config_dir_path}")
    
    logger.info(f"Server configured on port {config.server.port}")
    logger.info(f"Data directory: {config.server.data_dir}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down BorgDash Backend...")


app = FastAPI(
    title="BorgDash API",
    description="Backup monitoring dashboard for Borg/Borgmatic systems",
    version="0.1.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Authentication endpoints
@app.post("/api/v1/auth/login", response_model=LoginResponse)
async def login(request: LoginRequest):
    """Authenticate user and return JWT token"""
    if not auth_manager.verify_credentials(request.username, request.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token, expires_at = auth_manager.create_access_token(request.username)
    return LoginResponse(
        access_token=token,
        expires_at=expires_at
    )


@app.post("/api/v1/auth/verify", response_model=JSendResponse)
async def verify_token(current_user: str = Depends(get_current_user)):
    """Verify the current token is valid and return user info"""
    return success_response(AuthTokenData(valid=True, user=current_user))


# API Routes

@app.get("/")
async def root():
    """Redirect root to UI"""
    return RedirectResponse(url="/ui/", status_code=302)


@app.get("/health", response_model=JSendResponse)
async def health_check():
    """Health check endpoint"""
    return success_response(HealthData(
        status="healthy",
        timestamp=datetime.now(),
        version="0.1.0"
    ))


@app.get("/api/v1/ping", response_model=JSendResponse)
async def ping():
    """Simple ping endpoint for connectivity checks"""
    return success_response({
        "message": "pong",
        "timestamp": datetime.now()
    })


@app.get("/api/v1/health/public", response_model=JSendResponse)
async def public_health_check():
    """Public health check endpoint (no authentication required)"""
    try:
        # Get system health information
        health_info = get_system_health()
        
        # Determine overall status
        overall_status = "healthy"
        if health_info["has_config_errors"]:
            overall_status = "degraded"
        
        # Return limited health information without sensitive details
        public_health = {
            "status": overall_status,
            "timestamp": datetime.now(),
            "has_config_errors": health_info["has_config_errors"],
            "config_error_count": health_info["config_error_count"]
        }
        
        return success_response(public_health)
        
    except Exception as e:
        logger.error(f"Error in public health check: {e}")
        return error_response("Health check failed", 500)


@app.get("/api/v1/health", response_model=JSendResponse)
async def detailed_health_check(current_user: str = Depends(get_current_user)):
    """Detailed health check endpoint (authenticated)"""
    try:
        # Get system health information
        health_info = get_system_health()
        
        # Determine overall status
        overall_status = "healthy"
        if health_info["has_config_errors"]:
            overall_status = "degraded"
        
        detailed_health = DetailedHealthData(
            status=overall_status,
            timestamp=datetime.now(),
            version="0.1.0",
            config_errors=health_info["config_errors"],
            config_error_count=health_info["config_error_count"],
            has_config_errors=health_info["has_config_errors"],
            system_info={
                "total_jobs": len(get_all_job_configs(config.server.config_dir)),
                "config_directory": config.server.config_dir,
                "data_directory": config.server.data_dir
            }
        )
        
        return success_response(detailed_health)
    
    except Exception as e:
        logger.error(f"Error in detailed health check: {e}")
        return error_response(f"Health check failed: {str(e)}")


# Configuration Management Endpoints

@app.get("/api/v1/config/global", response_model=JSendResponse)
async def get_global_config(current_user: str = Depends(get_current_user)):
    """Get global configuration (server and auth settings)"""
    try:
        config_data = {
            "server": config.server.model_dump(),
            "auth": {
                # Don't expose sensitive data
                "username": config.auth.username,
                "jwt_expire_hours": config.auth.jwt_expire_hours,
                "api_token_count": len(config.auth.api_tokens)
            }
        }
        return success_response(config_data)
    except Exception as e:
        logger.error(f"Error getting global config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/config/global", response_model=JSendResponse)
async def update_global_config(
    request: GlobalConfigRequest, 
    current_user: str = Depends(get_current_user)
):
    """Update global configuration"""
    try:
        # Update server config if provided
        if request.server:
            for key, value in request.server.items():
                if hasattr(config.server, key):
                    setattr(config.server, key, value)
        
        # Update auth config if provided (excluding sensitive fields)
        if request.auth:
            for key, value in request.auth.items():
                if key in ["username", "jwt_expire_hours"] and hasattr(config.auth, key):
                    setattr(config.auth, key, value)
        
        # Save the updated configuration
        config_path = os.environ.get("BORGDASH_CONFIG", "./config/config.toml")
        if save_config(config, config_path):
            return success_response({"updated": True})
        else:
            raise HTTPException(status_code=500, detail="Failed to save configuration")
    
    except Exception as e:
        logger.error(f"Error updating global config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/config/reload", response_model=JSendResponse)
async def reload_config(current_user: str = Depends(get_current_user)):
    """Reload configuration from file"""
    global config, storage, auth_manager
    try:
        config_path = os.environ.get("BORGDASH_CONFIG", "./config/config.toml")
        old_config = config.model_dump()
        
        # Reload configuration
        config = load_config(config_path)
        
        # Reinitialize components if needed
        storage = DataStorage(config)
        auth_manager = AuthManager(config)
        
        new_config = config.model_dump()
        changes_detected = old_config != new_config
        
        # Cleanup expired kickstart keys
        cleanup_expired_kickstart_keys()
        
        return success_response(ConfigReloadData(
            reloaded_at=datetime.now(),
            changes_detected=changes_detected
        ))
    
    except Exception as e:
        logger.error(f"Error reloading config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/config/job", response_model=JSendResponse)
async def get_all_job_configs_endpoint(current_user: str = Depends(get_current_user)):
    """Get all job configurations"""
    try:
        job_configs = get_all_job_configs(config.server.config_dir)
        
        # Convert to response format (remove sensitive data)
        safe_configs = {}
        for job_id, job_config in job_configs.items():
            safe_config = job_config.copy()
            if 'api_keys' in safe_config:
                safe_config['has_api_keys'] = len(safe_config['api_keys']) > 0
                safe_config['api_key_count'] = len(safe_config['api_keys'])
                del safe_config['api_keys']  # Don't expose API keys
            safe_configs[job_id] = safe_config
        
        return success_response(safe_configs)
    
    except Exception as e:
        logger.error(f"Error getting job configs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/config/job/{job_id}", response_model=JSendResponse)
async def get_job_config_endpoint(job_id: str, current_user: str = Depends(get_current_user)):
    """Get a specific job configuration"""
    try:
        job_config = get_job_config(config.server.config_dir, job_id)
        if not job_config:
            raise HTTPException(status_code=404, detail=f"Job configuration '{job_id}' not found")
        
        job_data = JobConfigData(
            job_id=job_config.job_id,
            display_name=job_config.display_name,
            backup_type=job_config.backup_type,
            max_age=job_config.max_age,
            tags=job_config.tags,
            description=job_config.description,
            has_api_keys=len(job_config.api_keys) > 0,
            api_key_count=len(job_config.api_keys)
        )
        return success_response(job_data)
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job config for {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/v1/config/job/{job_id}", response_model=JSendResponse)
async def update_job_config_endpoint(
    job_id: str, 
    request: JobConfigRequest, 
    current_user: str = Depends(get_current_user)
):
    """Update a specific job configuration"""
    try:
        # Get existing config
        existing_config = get_job_config(config.server.config_dir, job_id)
        if not existing_config:
            raise HTTPException(status_code=404, detail=f"Job configuration '{job_id}' not found")
        
        # Update fields
        existing_config.display_name = request.display_name
        existing_config.backup_type = request.backup_type
        existing_config.max_age = request.max_age
        existing_config.tags = request.tags
        existing_config.description = request.description
        
        # Save updated config
        if save_job_config(config.server.config_dir, existing_config):
            return success_response({"updated": True, "job_id": job_id})
        else:
            raise HTTPException(status_code=500, detail="Failed to save job configuration")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating job config for {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/config/job", response_model=JSendResponse)
async def create_job_config_endpoint(
    request: CreateJobRequest, 
    current_user: str = Depends(get_current_user)
):
    """Create a new job configuration"""
    try:
        # Check if job already exists
        existing_config = get_job_config(config.server.config_dir, request.job_id)
        if existing_config:
            raise HTTPException(
                status_code=409, 
                detail=f"Job configuration '{request.job_id}' already exists"
            )
        
        # Create new job config
        new_job_config = create_default_job_config(
            job_id=request.job_id,
            display_name=request.display_name
        )
        
        # Update with request data
        new_job_config.backup_type = request.backup_type
        new_job_config.max_age = request.max_age
        new_job_config.tags = request.tags
        new_job_config.description = request.description
        
        # Use provided API keys or keep the generated one
        if request.api_keys:
            new_job_config.api_keys = request.api_keys
        
        # Save new config
        if save_job_config(config.server.config_dir, new_job_config):
            return success_response({
                "created": True,
                "job_id": request.job_id, 
                "api_key_generated": True
            })
        else:
            raise HTTPException(status_code=500, detail="Failed to save job configuration")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating job config: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/config/job/{job_id}", response_model=JSendResponse)
async def delete_job_config_endpoint(job_id: str, current_user: str = Depends(get_current_user)):
    """Delete a job configuration"""
    try:
        # Check if job exists
        existing_config = get_job_config(config.server.config_dir, job_id)
        if not existing_config:
            raise HTTPException(status_code=404, detail=f"Job configuration '{job_id}' not found")
        
        # Delete the configuration
        if delete_job_config(config.server.config_dir, job_id):
            return success_response({"deleted": True, "job_id": job_id})
        else:
            raise HTTPException(status_code=500, detail="Failed to delete job configuration")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting job config for {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Kickstart Key Management Endpoints

@app.post("/api/v1/kickstart/keys", response_model=JSendResponse)
async def create_kickstart_key_endpoint(
    request: KickstartKeyRequest, 
    current_user: str = Depends(get_current_user)
):
    """Create a new kickstart key for auto job creation"""
    try:
        kickstart_key = create_kickstart_key(
            created_by=current_user,
            description=request.description,
            expire_hours=request.expire_hours
        )
        
        key_data = KickstartKeyData(
            key=kickstart_key.key,
            created_at=kickstart_key.created_at,
            expires_at=kickstart_key.expires_at,
            used=kickstart_key.used,
            created_by=kickstart_key.created_by,
            description=kickstart_key.description
        )
        return success_response(key_data)
    
    except Exception as e:
        logger.error(f"Error creating kickstart key: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/kickstart/keys", response_model=JSendResponse)
async def get_kickstart_keys_endpoint(current_user: str = Depends(get_current_user)):
    """Get all kickstart keys (admin only)"""
    try:
        keys = get_all_kickstart_keys()
        key_data = [
            KickstartKeyData(
                key=key.key,
                created_at=key.created_at,
                expires_at=key.expires_at,
                used=key.used,
                created_by=key.created_by,
                description=key.description
            )
            for key in keys
        ]
        return success_response(key_data)
    
    except Exception as e:
        logger.error(f"Error getting kickstart keys: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/kickstart/check/{job_id}", response_model=JSendResponse)
async def check_job_exists(job_id: str, kickstart_key: str = Depends(get_kickstart_token)):
    """Check if a job configuration exists (requires kickstart key)"""
    try:
        existing_config = get_job_config(config.server.config_dir, job_id)
        exists = existing_config is not None
        
        job_exists_data = JobExistsData(
            exists=exists,
            job_id=job_id
        )
        return success_response(job_exists_data)
    
    except Exception as e:
        logger.error(f"Error checking job existence for {job_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/kickstart/bootstrap", response_model=JSendResponse)
async def bootstrap_job(
    request: KickstartBootstrapRequest, 
    kickstart_key: str = Depends(get_kickstart_token)
):
    """Bootstrap a new job configuration using kickstart key"""
    try:
        # Check if job already exists
        existing_config = get_job_config(config.server.config_dir, request.job_id)
        if existing_config:
            raise HTTPException(
                status_code=409,
                detail=f"Job configuration '{request.job_id}' already exists"
            )
        
        # Create new job config
        new_job_config = create_default_job_config(
            job_id=request.job_id,
            display_name=request.display_name
        )
        
        # Update with request data
        new_job_config.backup_type = request.backup_type
        new_job_config.tags = request.tags
        new_job_config.description = request.description or f"Auto-created via kickstart key"
        
        # Save new config
        if save_job_config(config.server.config_dir, new_job_config):
            # Mark kickstart key as used
            use_kickstart_key(kickstart_key)
            
            return success_response({
                "bootstrapped": True,
                "job_id": request.job_id,
                "api_key": new_job_config.api_keys[0],  # Return the generated API key
                "kickstart_key_consumed": True
            })
        else:
            raise HTTPException(status_code=500, detail="Failed to save job configuration")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error bootstrapping job: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/jobs", response_model=List[JobSummary])
async def get_jobs(current_user: str = Depends(get_current_user)):
    """Get all backup jobs with summary information"""
    try:
        jobs = storage.get_all_jobs()
        return jobs
    except Exception as e:
        logger.error(f"Error getting jobs: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/job/{job_id}", response_model=Job)
async def get_job(job_id: str, current_user: str = Depends(get_current_user)):
    """Get detailed information for a specific job"""
    try:
        job = storage.get_job_details(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        return job
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except Exception as e:
        logger.error(f"Error getting job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/job/{job_id}/archives", response_model=Dict[str, Any])
async def get_job_archives(
    job_id: str,
    current_user: str = Depends(get_current_user),
    offset: int = Query(0, ge=0),
    limit: int = Query(15, ge=1, le=100),
    sort_by: str = Query("date", regex="^(date|name|originalSize|compressedSize|deduplicatedSize)$"),
    sort_order: str = Query("desc", regex="^(asc|desc)$")
):
    """Get archives for a specific job with pagination and sorting"""
    try:
        result = storage.get_job_archives(job_id, offset, limit, sort_by, sort_order)
        if not result:
            raise HTTPException(status_code=404, detail="Job not found")
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except Exception as e:
        logger.error(f"Error getting archives for job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/job/{job_id}/runs", response_model=List[BackupRun])
async def get_job_runs(
    job_id: str,
    current_user: str = Depends(get_current_user),
    limit: int = Query(15, ge=1, le=50)
):
    """Get recent backup runs for a specific job"""
    try:
        runs = storage.get_job_runs(job_id, limit)
        if runs is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return runs
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Job not found")
    except Exception as e:
        logger.error(f"Error getting runs for job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/job/{job_id}/run/{run_id}", response_model=Dict[str, Any])
async def get_job_run_details(
    job_id: str,
    run_id: str,
    current_user: str = Depends(get_current_user),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200)
):
    """Get detailed information for a specific backup run including logs"""
    try:
        result = storage.get_run_details(job_id, run_id, offset, limit)
        if not result:
            raise HTTPException(status_code=404, detail="Run not found")
        return result
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Run not found")
    except Exception as e:
        logger.error(f"Error getting run details {job_id}/{run_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


# Event API Endpoints
@app.get("/api/v1/job/{job_id}/events", response_model=Dict[str, Any])
async def get_job_events(
    job_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(15, ge=1, le=100),
    current_user: str = Depends(get_current_user)
):
    """Get events for a specific job with pagination (sorted by timestamp desc)"""
    try:
        result = storage.get_job_events(job_id, offset, limit)
        if result is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return result
    except Exception as e:
        logger.error(f"Error getting events for job {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/api/v1/job/{job_id}/event/{event_id}/info", response_model=Dict[str, Any])
async def get_event_info(
    job_id: str,
    event_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: str = Depends(get_current_user)
):
    """Get info content for a specific event with pagination"""
    try:
        result = storage.get_event_info(job_id, event_id, offset, limit)
        if result is None:
            raise HTTPException(status_code=404, detail="Event info not found")
        return result
    except Exception as e:
        logger.error(f"Error getting event info for {job_id}/{event_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/job/{job_id}/sync", response_model=Dict[str, Any])
async def sync_job_summary(
    job_id: str,
    current_user: str = Depends(get_current_user)
):
    """Sync job summary by processing all events chronologically"""
    try:
        # Verify job exists in configuration
        job_configs = storage.get_all_job_configs()
        if job_id not in job_configs:
            raise HTTPException(status_code=404, detail="Job not found")
        
        result = storage.sync_job_summary_from_events(job_id)
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result["message"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error syncing job summary for {job_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.get("/ui/chart", response_model=JSendResponse)
async def get_chart_data(
    type: str = Query(..., regex="^(backup-status|backup-overdue)$"),
    tags: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: str = Depends(get_current_user)
):
    """Get chart data for dashboard visualization"""
    try:
        logger.info(f"Chart data request: type={type}, tags={tags}, search={search}")
        
        # Parse tags if provided
        tag_list = []
        if tags:
            tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        
        # Get all jobs
        jobs = storage.get_all_jobs()
        logger.info(f"Retrieved {len(jobs)} jobs from storage")
        
        # Apply search filter if provided
        if search:
            search_lower = search.lower()
            jobs = [job for job in jobs if search_lower in job.name.lower()]
            logger.info(f"After search filter: {len(jobs)} jobs")
        
        # Apply tag filter if provided
        if tag_list:
            jobs = [job for job in jobs if job.tags and any(tag in job.tags for tag in tag_list)]
            logger.info(f"After tag filter: {len(jobs)} jobs")
        
        chart_data = []
        
        if type == "backup-status":
            # Count jobs by backup status
            status_counts = {}
            for job in jobs:
                status = job.status or "unknown"
                status_counts[status] = status_counts.get(status, 0) + 1
            
            logger.info(f"Status counts: {status_counts}")
            
            # Convert to chart data format
            chart_data = [
                {"name": status.capitalize(), "value": count}
                for status, count in status_counts.items()
            ]
            
        elif type == "backup-overdue":
            # Count jobs by schedule status
            schedule_counts = {}
            for job in jobs:
                schedule_status = job.scheduleStatus or "no-schedule"
                schedule_counts[schedule_status] = schedule_counts.get(schedule_status, 0) + 1
            
            logger.info(f"Schedule counts: {schedule_counts}")
            
            # Convert to chart data format
            chart_data = [
                {"name": status.replace("-", " ").title(), "value": count}
                for status, count in schedule_counts.items()
            ]
        
        chart_result = {
            "type": type,
            "data": chart_data,
            "total_jobs": len(jobs)
        }
        
        logger.info(f"Chart data response: {chart_result}")
        return success_response(chart_result)
        
    except Exception as e:
        logger.error(f"Error getting chart data: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@app.post("/api/v1/push/event", response_model=PushResponse)
async def push_event(request: PushEventRequest, api_token: str = Depends(get_api_token)):
    """Push a new event for a job"""
    # Verify API token has permission for this job
    if not auth_manager.verify_api_token_for_job(api_token, request.job_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    
    try:
        storage.store_event(
            job_id=request.job_id,
            event_type=request.type,
            message=request.message,
            info=request.info,
            extra=request.extra
        )
        
        return PushResponse(
            success=True,
            message="Event stored successfully",
            job_id=request.job_id,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Error storing event for job {request.job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to store event")


# Push API Endpoints for Backup Data
@app.post("/api/v1/push/status", response_model=PushResponse)
async def push_status(request: PushStatusRequest, api_token: str = Depends(get_api_token)):
    """Push backup run status and logs"""
    # Verify API token has permission for this job
    if not auth_manager.verify_api_token_for_job(api_token, request.job_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    
    try:
        # Store the backup run status and logs
        storage.store_backup_run(
            job_id=request.job_id,
            run_data={
                'run_id': request.run_id,
                'status': request.status,
                'start_time': request.start_time,
                'end_time': request.end_time,
                'exit_code': request.exit_code,
                'log_lines': request.log_lines,
                'error_message': request.error_message
            }
        )
        
        return PushResponse(
            success=True,
            message="Status and logs stored successfully",
            job_id=request.job_id,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Error storing backup run status: {e}")
        raise HTTPException(status_code=500, detail="Failed to store backup status")


@app.post("/api/v1/push/borg/info", response_model=PushResponse)
async def push_borg_info(request: BorgInfoRequest, api_token: str = Depends(get_api_token)):
    """Push Borg repository info and archive list"""
    # Verify API token has permission for this job
    if not auth_manager.verify_api_token_for_job(api_token, request.job_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    
    try:
        # Store repository info and archive list
        storage.store_borg_info(
            job_id=request.job_id,
            repository_info=request.repository_info,
            archive_list=request.archive_list
        )
        
        return PushResponse(
            success=True,
            message="Borg repository info and archives stored successfully",
            job_id=request.job_id,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Error storing Borg info for job {request.job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to store Borg info")


@app.post("/api/v1/push/borgmatic/info", response_model=PushResponse)
async def push_borgmatic_info(request: BorgmaticInfoRequest, api_token: str = Depends(get_api_token)):
    """Push Borgmatic repository info"""
    # Verify API token has permission for this job
    if not auth_manager.verify_api_token_for_job(api_token, request.job_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    
    try:
        # Handle repository label filtering for multi-repo borgmatic setups
        filtered_data = request.info_data
        
        # If data is a list (multiple repositories)
        if isinstance(request.info_data, list):
            if len(request.info_data) > 1 and not request.repository_label:
                # Multiple repositories without a label - return error
                raise HTTPException(
                    status_code=400, 
                    detail="Multiple repositories found in borgmatic data. Please specify repository_label to select which one to use."
                )
            elif request.repository_label:
                # Filter by repository label
                filtered_data = storage.filter_borgmatic_data(request.info_data, request.repository_label)
                if not filtered_data:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Repository with label '{request.repository_label}' not found in borgmatic data"
                    )
            else:
                # Single repository or no label specified - use first one
                filtered_data = request.info_data[0] if request.info_data else {}
        
        storage.store_borgmatic_info(
            job_id=request.job_id,
            info_data=filtered_data
        )
        
        return PushResponse(
            success=True,
            message="Borgmatic repository info stored successfully",
            job_id=request.job_id,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Error storing Borgmatic info for job {request.job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to store Borgmatic info")


@app.post("/api/v1/push/borgmatic/rinfo", response_model=PushResponse)
async def push_borgmatic_rinfo(request: BorgmaticRinfoRequest, api_token: str = Depends(get_api_token)):
    """Push Borgmatic repository and archive info"""
    # Verify API token has permission for this job
    if not auth_manager.verify_api_token_for_job(api_token, request.job_id):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized"
        )
    
    try:
        # Handle repository label filtering for multi-repo borgmatic setups
        filtered_data = request.rinfo_data
        
        # If data is a list (multiple repositories)
        if isinstance(request.rinfo_data, list):
            if len(request.rinfo_data) > 1 and not request.repository_label:
                # Multiple repositories without a label - return error
                raise HTTPException(
                    status_code=400, 
                    detail="Multiple repositories found in borgmatic data. Please specify repository_label to select which one to use."
                )
            elif request.repository_label:
                # Filter by repository label
                filtered_data = storage.filter_borgmatic_data(request.rinfo_data, request.repository_label)
                if not filtered_data:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Repository with label '{request.repository_label}' not found in borgmatic data"
                    )
            else:
                # Single repository or no label specified - use first one
                filtered_data = request.rinfo_data[0] if request.rinfo_data else {}
        
        storage.store_borgmatic_rinfo(
            job_id=request.job_id,
            rinfo_data=filtered_data
        )
        
        return PushResponse(
            success=True,
            message="Borgmatic repository and archive info stored successfully",
            job_id=request.job_id,
            timestamp=datetime.now()
        )
    except Exception as e:
        logger.error(f"Error storing Borgmatic rinfo for job {request.job_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to store Borgmatic rinfo")


# Serve static frontend (Vue build output) under /ui
# Note: This must be after all API routes to avoid conflicts
frontend_dist = Path(__file__).parent / "static"
frontend_dist_dev = Path(__file__).parent.parent / "frontend" / "dist"

# Determine which directory to use
ui_directory = None
if frontend_dist.exists():
    ui_directory = frontend_dist
elif frontend_dist_dev.exists():
    ui_directory = frontend_dist_dev

if ui_directory:
    # Mount static files for assets (JS, CSS, images, etc.)
    if (ui_directory / "assets").exists():
        app.mount("/ui/assets", StaticFiles(directory=str(ui_directory / "assets")), name="ui-assets")
    
    # Serve index.html for the root UI path
    @app.get("/ui")
    @app.get("/ui/")
    async def serve_ui_root():
        """Serve the main UI page"""
        if ui_directory is None:
            raise HTTPException(status_code=404, detail="Frontend not found")
        index_file = ui_directory / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        else:
            raise HTTPException(status_code=404, detail="Frontend not found")
    
    # Catch-all route for SPA routing - handles all other /ui/* paths
    @app.get("/ui/{path:path}")
    async def spa_catchall(path: str):
        """Catch-all route for SPA client-side routing"""
        if ui_directory is None:
            raise HTTPException(status_code=404, detail="Frontend not found")
            
        # Check if it's a request for a static file first
        requested_file = ui_directory / path
        if requested_file.exists() and requested_file.is_file():
            return FileResponse(requested_file)
        
        # Otherwise, serve index.html for client-side routing
        index_file = ui_directory / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        else:
            raise HTTPException(status_code=404, detail="Frontend not found")


if __name__ == "__main__":
    import uvicorn
    
    # Load config for uvicorn
    config_path = os.environ.get("BORGDASH_CONFIG", "/config/config.toml")
    cfg = load_config(config_path)
    
    uvicorn.run(
        "main:app",
        host=cfg.server.host,
        port=cfg.server.port,
        reload=cfg.server.debug,
        log_level="info" if not cfg.server.debug else "debug"
    )
