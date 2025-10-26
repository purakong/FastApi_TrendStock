"""
Filter-related Pydantic models
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class FilterApplyRequest(BaseModel):
    """Request model for applying filters"""
    country: str = Field(..., description="Country code")
    filters: List[str] = Field(..., description="List of filter names to apply")
    params: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Filter parameters")
    
    class Config:
        json_schema_extra = {
            "example": {
                "country": "usa",
                "filters": ["volume_filter", "price_filter"],
                "params": {
                    "min_volume": 1000000,
                    "min_price": 10.0
                }
            }
        }


class FilterResponse(BaseModel):
    """Response model for filter application"""
    country: str
    filters_applied: List[str]
    stocks: List[str]
    total: int
    original_total: int
