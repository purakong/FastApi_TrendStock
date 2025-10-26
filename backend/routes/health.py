"""
Health check endpoints
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse
from datetime import datetime
import sys
import os

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return JSONResponse({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "python_version": sys.version,
        "environment": os.getenv("ENVIRONMENT", "development")
    })


@router.get("/health/ready")
async def readiness_check():
    """Readiness check endpoint"""
    # Check if required directories exist
    cache_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "cache")
    data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "datas")
    
    ready = os.path.exists(cache_dir) and os.path.exists(data_dir)
    
    return JSONResponse({
        "ready": ready,
        "cache_dir_exists": os.path.exists(cache_dir),
        "data_dir_exists": os.path.exists(data_dir),
        "timestamp": datetime.now().isoformat()
    }, status_code=200 if ready else 503)
