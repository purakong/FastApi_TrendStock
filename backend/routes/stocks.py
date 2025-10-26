"""
Stock routes
"""
from fastapi import APIRouter, HTTPException, Query, Body
from backend.services.stock_service import StockService
from backend.models.stock_models import IndicatorOptions, FilterOptions
from typing import Optional

router = APIRouter()
stock_service = StockService()


@router.get("/list/{country}")
def get_stocks_list(country: str):
    """Get list of stocks for a specific country"""
    stocks = stock_service.get_stocks_by_country(country)
    return {"country": country, "stocks": stocks, "total": len(stocks)}


@router.post("/data/{country}/{symbol}")
def get_stock_data(
    country: str,
    symbol: str,
    period: str = Query(default="1y", pattern="^(1mo|3mo|6mo|1y|2y|5y)$"),
    interval: str = Query(default="1d", pattern="^(1d|1h)$"),
    indicators: Optional[IndicatorOptions] = Body(default=None)
):
    """Get stock chart data with optional indicators"""
    
    # Default indicator options if not provided
    if indicators is None:
        indicator_opts = {
            "show_vwma": False,
            "show_sma": False,
            "show_supertrend": False,
            "show_squeeze": False,
            "show_new_high": False
        }
    else:
        indicator_opts = indicators.dict()
    
    data = stock_service.get_stock_data(
        country=country,
        symbol=symbol,
        period=period,
        interval=interval,
        apply_indicators=True,
        indicator_options=indicator_opts
    )
    
    if data is None:
        raise HTTPException(status_code=404, detail=f"Stock {symbol} not found")
    
    return data


@router.post("/refresh/{country}")
def refresh_data(country: str, force: bool = Query(default=False)):
    """Refresh stock data for a country"""
    result = stock_service.refresh_stock_data(country, force=force)
    
    if not result["success"]:
        raise HTTPException(status_code=500, detail=result["message"])
    
    return result


@router.post("/filter/{country}")
def filter_stocks(
    country: str,
    filter_options: FilterOptions = Body(...)
):
    """Apply filters to stocks and return filtered list"""
    filtered_stocks = stock_service.apply_filters(country, filter_options.dict())
    
    return {
        "country": country,
        "stocks": filtered_stocks,
        "total": len(filtered_stocks),
        "filters_applied": filter_options.dict()
    }
