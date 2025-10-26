"""
Watchlist management endpoints
"""
from fastapi import APIRouter, HTTPException
from typing import List
import sys
import os

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from backend.services.watchlist_service import WatchlistService
from backend.models.watchlist_models import (
    WatchlistResponse,
    WatchlistCreateRequest,
    WatchlistUpdateRequest
)

router = APIRouter()
watchlist_service = WatchlistService()


@router.get("/watchlists", response_model=List[WatchlistResponse])
async def get_all_watchlists():
    """Get all watchlists"""
    try:
        watchlists = await watchlist_service.get_all_watchlists()
        return watchlists
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/watchlists/{name}", response_model=WatchlistResponse)
async def get_watchlist(name: str):
    """Get a specific watchlist by name"""
    try:
        watchlist = await watchlist_service.get_watchlist(name)
        if watchlist is None:
            raise HTTPException(status_code=404, detail=f"Watchlist '{name}' not found")
        return watchlist
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/watchlists", response_model=WatchlistResponse)
async def create_watchlist(request: WatchlistCreateRequest):
    """Create a new watchlist"""
    try:
        watchlist = await watchlist_service.create_watchlist(
            request.name,
            request.stocks
        )
        return watchlist
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/watchlists/{name}", response_model=WatchlistResponse)
async def update_watchlist(name: str, request: WatchlistUpdateRequest):
    """Update an existing watchlist"""
    try:
        watchlist = await watchlist_service.update_watchlist(
            name,
            request.stocks
        )
        if watchlist is None:
            raise HTTPException(status_code=404, detail=f"Watchlist '{name}' not found")
        return watchlist
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/watchlists/{name}")
async def delete_watchlist(name: str):
    """Delete a watchlist"""
    try:
        success = await watchlist_service.delete_watchlist(name)
        if not success:
            raise HTTPException(status_code=404, detail=f"Watchlist '{name}' not found")
        return {"message": f"Watchlist '{name}' deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
