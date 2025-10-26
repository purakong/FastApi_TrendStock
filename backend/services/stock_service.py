"""
Stock service for handling stock data operations
기존 simple_chart_viewer.py의 DataService와 100% 동일한 로직
"""
from parser.scan import Scanner
from parser.chart_yfinance_datasource import YFinanceDataSource
from strategy.technical_indicator import T_Indicator
from strategy.filter import Filter
from typing import Optional, Dict, List
import pandas as pd
import os


class StockService:
    def __init__(self):
        self.scanner = Scanner()
        self.yf_datasource = YFinanceDataSource()
        self.indicator = T_Indicator()
        self.filter = Filter()
    
    def get_stocks_by_country(self, country: str) -> List[Dict]:
        """Get list of stocks for a specific country"""
        try:
            if country == "usa":
                symbols = self.scanner.get_usa_stocks_list(with_suffix=False)
            elif country == "kor":
                symbols = self.scanner.get_kor_stocks_list(with_suffix=True)
            elif country == "jap":
                symbols = self.scanner.get_jap_stocks_list(with_suffix=True)
            elif country == "germany":
                symbols = self.scanner.get_ger_stocks_list(with_suffix=True)
            else:
                return []
            
            # Get stock names
            stock_dict = self.scanner.get_stocks_code_and_name()
            
            return [
                {
                    "symbol": symbol,
                    "name": stock_dict.get(symbol, symbol)
                }
                for symbol in symbols
            ]
        except Exception as e:
            print(f"Error getting stocks for {country}: {e}")
            return []
    
    def get_stock_data(
        self, 
        country: str, 
        symbol: str, 
        period: str = "1y", 
        interval: str = "1d",
        apply_indicators: bool = True,
        indicator_options: Optional[Dict] = None
    ) -> Optional[Dict]:
        """
        Get stock chart data with indicators
        기존 DataService.load_stock_data와 IndicatorService.calculate_indicators 통합
        """
        try:
            # Get stock list for the country
            stock_list = self._get_stock_list_by_country(country)
            
            # Check if symbol exists
            if symbol not in stock_list:
                return None
            
            # Always load 5y data for smart caching (기존 로직과 동일)
            base_period = "5y"
            base_interval = "1d"
            
            # File path for caching
            file_name = f"datas/{country}_{base_period}_{base_interval}_chart_data.pkl"
            abs_file_name = os.path.abspath(file_name)
            
            # Load chart data with smart caching (기존 get_smart_chart_data 사용)
            chart_data = self.yf_datasource.get_smart_chart_data(
                stock_list,
                base_period,
                base_interval,
                file_name=abs_file_name,
                limit=None,
                read_from_fs=True
            )
            
            if chart_data is None or symbol not in chart_data:
                return None
            
            df = chart_data[symbol].copy()
            
            # Apply indicators if requested (기존 IndicatorService 로직)
            if apply_indicators and indicator_options:
                df = self._calculate_indicators(df, indicator_options)
            
            # Trim data by requested period (기존 trim_data_by_period 로직)
            df = self._trim_data_by_period(df, period)
            
            # Get stock name
            stock_dict = self.scanner.get_stocks_code_and_name()
            stock_name = stock_dict.get(symbol, symbol)
            
            # Convert to dict format
            return {
                "symbol": symbol,
                "name": stock_name,
                "data": df.reset_index().to_dict(orient="records"),
                "metadata": {
                    "period": period,
                    "interval": interval,
                    "total_rows": len(df),
                    "indicators_applied": apply_indicators
                }
            }
            
        except Exception as e:
            print(f"Error getting stock data: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _calculate_indicators(self, df: pd.DataFrame, options: Dict) -> pd.DataFrame:
        """
        Calculate technical indicators
        기존 IndicatorService.calculate_indicators와 동일
        """
        result_df = df.copy()
        
        try:
            # VWMA 추가
            if options.get('show_vwma', False):
                vwma_periods = options.get('vwma_periods', [50, 150, 200])
                result_df = self.indicator.add_vwma(result_df, periods=vwma_periods)
            
            # SMA 추가
            if options.get('show_sma', False):
                sma_periods = options.get('sma_periods', [50, 150, 200])
                result_df = self.indicator.add_sma(result_df, periods=sma_periods)
            
            # SuperTrend 추가
            if options.get('show_supertrend', False):
                st_period = options.get('supertrend_period', 14)
                st_multiplier = options.get('supertrend_multiplier', 3.0)
                result_df = self.indicator.add_supertrend(
                    result_df, 
                    period=st_period, 
                    multiplier=st_multiplier
                )
            
            # Squeeze Momentum 추가
            if options.get('show_squeeze', False):
                bb_period = options.get('bb_period', 20)
                bb_mult = options.get('bb_multiplier', 2.0)
                kc_period = options.get('kc_period', 20)
                kc_mult = options.get('kc_multiplier', 1.5)
                result_df = self.indicator.add_squeeze_momentum(
                    result_df,
                    bb_period=bb_period,
                    bb_multiplier=bb_mult,
                    kc_period=kc_period,
                    kc_multiplier=kc_mult
                )
            
            # New High 추가
            if options.get('show_new_high', False):
                nh_periods = options.get('new_high_periods', [20, 60, 120])
                result_df = self.indicator.add_new_high(result_df, periods=nh_periods)
                
        except Exception as e:
            print(f"Error calculating indicators: {e}")
            import traceback
            traceback.print_exc()
        
        return result_df
    
    def refresh_stock_data(self, country: str, force: bool = False) -> Dict:
        """
        Refresh stock data for a country
        캐시를 무시하고 최신 데이터를 가져옴
        """
        try:
            stock_list = self._get_stock_list_by_country(country)
            
            if not stock_list:
                return {"success": False, "message": "No stocks found for country"}
            
            base_period = "5y"
            base_interval = "1d"
            
            file_name = f"datas/{country}_{base_period}_{base_interval}_chart_data.pkl"
            abs_file_name = os.path.abspath(file_name)
            
            # Force refresh by not reading from file system
            chart_data = self.yf_datasource.get_smart_chart_data(
                stock_list,
                base_period,
                base_interval,
                file_name=abs_file_name,
                limit=None,
                read_from_fs=not force  # force가 True면 파일 읽지 않음
            )
            
            if chart_data:
                return {
                    "success": True,
                    "message": f"Refreshed {len(chart_data)} stocks for {country}",
                    "count": len(chart_data)
                }
            else:
                return {
                    "success": False,
                    "message": "Failed to refresh data"
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"Error refreshing data: {str(e)}"
            }
    
    def apply_filters(self, country: str, filter_options: Dict) -> List[Dict]:
        """
        Apply filters to stocks
        기존 Filter 클래스 사용
        """
        try:
            stock_list = self._get_stock_list_by_country(country)
            
            if not stock_list:
                return []
            
            # Load all stock data
            base_period = "5y"
            base_interval = "1d"
            file_name = f"datas/{country}_{base_period}_{base_interval}_chart_data.pkl"
            abs_file_name = os.path.abspath(file_name)
            
            chart_data = self.yf_datasource.get_smart_chart_data(
                stock_list,
                base_period,
                base_interval,
                file_name=abs_file_name,
                limit=None,
                read_from_fs=True
            )
            
            if not chart_data:
                return []
            
            filtered_stocks = []
            
            for symbol, df in chart_data.items():
                if df is None or df.empty:
                    continue
                
                passes_filter = True
                filter_results = {}
                
                # Check new high filter
                if filter_options.get('check_new_high', False):
                    period_val = filter_options.get('new_high_period', 20)
                    result = self.filter.check_new_high(df, period_val)
                    filter_results['new_high'] = result
                    if not result:
                        passes_filter = False
                
                # Check 52-week high filter
                if filter_options.get('check_52week_high', False):
                    threshold = filter_options.get('week_52_threshold', 25)
                    result = self.filter.check_near_52week_high(df, threshold)
                    filter_results['near_52week_high'] = result
                    if not result:
                        passes_filter = False
                
                # Check volume spike filter
                if filter_options.get('check_volume_spike', False):
                    multiplier = filter_options.get('volume_multiplier', 1.5)
                    result = self.filter.check_volume_spike(df, multiplier)
                    filter_results['volume_spike'] = result
                    if not result:
                        passes_filter = False
                
                # Check VWMA sorted filter
                if filter_options.get('check_vwma_sorted', False):
                    # First add VWMA indicators
                    df_with_vwma = self.indicator.add_vwma(df, periods=[50, 150, 200])
                    result = self.filter.check_vwma_sorted(df_with_vwma)
                    filter_results['vwma_sorted'] = result
                    if not result:
                        passes_filter = False
                
                # Check SMA sorted filter
                if filter_options.get('check_sma_sorted', False):
                    # First add SMA indicators
                    df_with_sma = self.indicator.add_sma(df, periods=[50, 150, 200])
                    result = self.filter.check_sma_sorted(df_with_sma)
                    filter_results['sma_sorted'] = result
                    if not result:
                        passes_filter = False
                
                if passes_filter:
                    stock_dict = self.scanner.get_stocks_code_and_name()
                    volume_ratio = self.filter.calculate_volume_ratio(df)
                    
                    filtered_stocks.append({
                        "symbol": symbol,
                        "name": stock_dict.get(symbol, symbol),
                        "current_price": float(df['Close'].iloc[-1]),
                        "volume_ratio": float(volume_ratio),
                        "filter_results": filter_results
                    })
            
            # Sort by volume ratio descending
            filtered_stocks.sort(key=lambda x: x['volume_ratio'], reverse=True)
            
            return filtered_stocks
            
        except Exception as e:
            print(f"Error applying filters: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _get_stock_list_by_country(self, country: str) -> List[str]:
        """Get stock list by country"""
        if country == "usa":
            return self.scanner.get_usa_stocks_list(with_suffix=False)
        elif country == "kor":
            return self.scanner.get_kor_stocks_list(with_suffix=True)
        elif country == "jap":
            return self.scanner.get_jap_stocks_list(with_suffix=True)
        elif country == "germany":
            return self.scanner.get_ger_stocks_list(with_suffix=True)
        else:
            return []
    
    def _trim_data_by_period(self, df: pd.DataFrame, period: str) -> pd.DataFrame:
        """
        Trim data by period
        기존 DataService.trim_data_by_period와 동일
        """
        if df is None or df.empty:
            return df
        
        period_days = {
            "1mo": 30,
            "3mo": 90,
            "6mo": 180,
            "1y": 365,
            "2y": 730,
            "5y": 1825
        }
        
        days_to_show = period_days.get(period, len(df))
        
        if len(df) > days_to_show:
            filtered_df = df.tail(days_to_show)
            print(f"📊 {period} 기간으로 필터링: {len(df)} → {len(filtered_df)} 데이터")
            return filtered_df
        
        return df
