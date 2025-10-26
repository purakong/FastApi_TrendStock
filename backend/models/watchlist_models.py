"""
Watchlist-related Pydantic models
"""
from pydantic import BaseModel, Field
from typing import List, Optional


class WatchlistResponse(BaseModel):
    """Response model for watchlist"""
    name: str = Field(..., description="Watchlist name")
    stocks: List[str] = Field(..., description="List of stock symbols")
    total: int = Field(..., description="Total number of stocks")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "My Watchlist",
                "stocks": ["AAPL", "GOOGL", "MSFT"],
                "total": 3
            }
        }


class WatchlistCreateRequest(BaseModel):
    """Request model for creating a watchlist"""
    name: str = Field(..., description="Watchlist name")
    stocks: List[str] = Field(default_factory=list, description="List of stock symbols")


class WatchlistUpdateRequest(BaseModel):
    """Request model for updating a watchlist"""
    stocks: List[str] = Field(..., description="Updated list of stock symbols")
