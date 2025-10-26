"""
Filter management endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import List
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.services.filter_service import FilterService
from backend.models.filter_models import FilterResponse, FilterApplyRequest

router = APIRouter()
filter_service = FilterService()


@router.get("/filters/available", response_model=List[str])
async def get_available_filters():
    """Get list of available filters"""
    try:
        filters = await filter_service.get_available_filters()
        return filters
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/filters/apply", response_model=FilterResponse)
async def apply_filters(request: FilterApplyRequest):
    """
    Apply filters to stock list
    
    - **country**: Country code
    - **filters**: List of filter names to apply
    - **params**: Optional parameters for filters
    """
    try:
        result = await filter_service.apply_filters(
            request.country,
            request.filters,
            request.params
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
