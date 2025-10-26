"""
Stock data models
"""
from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class Stock(BaseModel):
    symbol: str
    name: str


class StockListResponse(BaseModel):
    country: str
    stocks: List[Stock]
    total: int


class StockDataResponse(BaseModel):
    symbol: str
    name: str
    data: List[Dict[str, Any]]
    metadata: Dict[str, Any]


class IndicatorOptions(BaseModel):
    """Technical indicator options"""
    show_vwma: bool = False
    vwma_periods: List[int] = [50, 150, 200]
    show_sma: bool = False
    sma_periods: List[int] = [50, 150, 200]
    show_supertrend: bool = False
    supertrend_period: int = 14
    supertrend_multiplier: float = 3.0
    show_squeeze: bool = False
    bb_period: int = 20
    bb_multiplier: float = 2.0
    kc_period: int = 20
    kc_multiplier: float = 1.5
    show_new_high: bool = False
    new_high_periods: List[int] = [20, 60, 120]


class FilterOptions(BaseModel):
    """Stock filter options"""
    check_new_high: bool = False
    new_high_period: int = 20
    check_52week_high: bool = False
    week_52_threshold: int = 25
    check_volume_spike: bool = False
    volume_multiplier: float = 1.5
    check_vwma_sorted: bool = False
    check_sma_sorted: bool = False
