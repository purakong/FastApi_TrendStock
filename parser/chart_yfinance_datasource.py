import yfinance as yf
import yfinance as yf
import logging
import pandas as pd
import pickle
import os
import warnings
from tqdm import tqdm
from logger import setup_logger

# YFinance 및 관련 라이브러리의 모든 출력 숨기기
logging.getLogger('yfinance').setLevel(logging.CRITICAL)
logging.getLogger('peewee').setLevel(logging.CRITICAL)
logging.getLogger('urllib3').setLevel(logging.CRITICAL)
logging.getLogger('requests').setLevel(logging.CRITICAL)

# YFinance 경고 메시지들 필터링
warnings.filterwarnings('ignore', message='.*possibly delisted.*')
warnings.filterwarnings('ignore', message='.*No data found.*')
warnings.filterwarnings('ignore', message='.*Yahoo error.*')
warnings.filterwarnings('ignore', category=FutureWarning, module='yfinance')

try:
    from .datasource_base import DataSourceBase
except (ImportError, ValueError):
    from datasource_base import DataSourceBase


class YFinanceDataSource(DataSourceBase):
    def __init__(self, datasource=None):
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")

        #Look up table for stock list
        self.hit_symbol = dict()
        self.miss_symbol = dict()
        #Data storage variable
        self.chart_df = dict()
        self.financials_df = dict()
        
    def _check_has_key(self, dict, key):
        return key in dict
    
    def get_charts_from_ram(self):
        return self.chart_df

    def get_financials_from_ram(self):
        return self.financials_df            
    
    '''
        @brief: Request chart data from datasource
        @param symbols: list of stock symbols to request chart data for
        @param limit: optional limit on the number of symbols to process
        @param period: the period for which to retrieve chart data (e.g., '1y', '6mo', '1d' etc.)
        @param interval: the interval for the chart data (e.g., '1d', '1h', '5m' etc.)
        @return: dictionary of chart data for the requested symbols
        @note: If limit is not provided or exceeds the number of symbols, it defaults to the total number of symbols. The method uses tqdm for progress tracking.
    '''                            
    def request_chart(self, symbols:list, period=None, interval='1d', limit=None, start_date=None, end_date=None) -> dict :
        """
        차트 데이터를 요청하는 통합 메서드
        
        Parameters:
        symbols: list - 주식 코드 리스트
        period: str - 기간 ('1y', '5y' 등) - start_date가 있으면 무시됨
        interval: str - 간격 ('1d', '1h' 등)
        limit: int - 처리할 심볼 수 제한
        start_date: str - 시작 날짜 (YYYY-MM-DD 형식) - 있으면 period 무시
        end_date: str - 종료 날짜 (None이면 현재까지)
        
        Returns:
        dict - 차트 데이터 (주식코드: DataFrame)
        """
        if (not limit) or (len(symbols) < limit): limit = len(symbols)
        
        # 증분 데이터 요청인지 확인
        is_incremental = start_date is not None
        
        try:
            from contextlib import redirect_stdout, redirect_stderr
            from io import StringIO
            
            # 심볼들을 공백으로 구분하여 문자열로 변환
            symbol_string = ' '.join(symbols[:limit])
            
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                if is_incremental:
                    # 증분 데이터: start_date와 end_date 사용
                    data = yf.download(symbol_string, start=start_date, end=end_date, 
                                     interval=interval, group_by='ticker', auto_adjust=True, 
                                     prepost=True, threads=True, proxy=None)
                else:
                    # 기본 데이터: period 사용
                    data = yf.download(symbol_string, period=period, interval=interval, 
                                     group_by='ticker', auto_adjust=True, prepost=True, 
                                     threads=True, proxy=None)
            
            if not data.empty:
                # 단일 심볼인 경우 처리
                if len(symbols[:limit]) == 1:
                    symbol = symbols[0]
                    if not self._check_has_key(self.hit_symbol, symbol):
                        self.hit_symbol[symbol] = list()
                    
                    chart_type = 'incremental_chart' if is_incremental else 'chart'
                    if chart_type not in self.hit_symbol[symbol]:
                        self.hit_symbol[symbol].append(chart_type)
                    
                    # 단일 심볼의 경우 MultiIndex 컬럼을 일반 컬럼으로 변경
                    if hasattr(data.columns, 'levels') and len(data.columns.levels) > 1:
                        # MultiIndex 컬럼을 단순 컬럼으로 변경
                        data.columns = data.columns.droplevel(0)
                    
                    self.chart_df[symbol] = data
                else:
                    # 다중 심볼인 경우 각각 분리
                    for symbol in symbols[:limit]:
                        try:
                            # 다중 심볼 데이터에서 특정 심볼 추출
                            if hasattr(data.columns, 'levels') and len(data.columns.levels) > 1:
                                # MultiIndex 컬럼 구조인 경우
                                symbol_data = data[symbol] if symbol in data.columns.levels[0] else pd.DataFrame()
                            else:
                                # 단순 컬럼 구조인 경우 (단일 심볼이지만 MultiIndex가 아닌 경우)
                                symbol_data = data
                            
                            if not symbol_data.empty:
                                if not self._check_has_key(self.hit_symbol, symbol):
                                    self.hit_symbol[symbol] = list()
                                chart_type = 'incremental_chart' if is_incremental else 'chart'
                                if chart_type not in self.hit_symbol[symbol]:
                                    self.hit_symbol[symbol].append(chart_type)
                                self.chart_df[symbol] = symbol_data
                            else:
                                if not self._check_has_key(self.miss_symbol, symbol):
                                    self.miss_symbol[symbol] = list()
                                chart_type = 'incremental_chart' if is_incremental else 'chart'
                                if chart_type not in self.miss_symbol[symbol]:
                                    self.miss_symbol[symbol].append(chart_type)
                        except (KeyError, IndexError) as e:
                            if not self._check_has_key(self.miss_symbol, symbol):
                                self.miss_symbol[symbol] = list()
                            chart_type = 'incremental_chart' if is_incremental else 'chart'
                            if chart_type not in self.miss_symbol[symbol]:
                                self.miss_symbol[symbol].append(chart_type)
            else:
                # 데이터가 비어있는 경우 모든 심볼을 miss로 처리
                for symbol in symbols[:limit]:
                    if not self._check_has_key(self.miss_symbol, symbol):
                        self.miss_symbol[symbol] = list()
                    chart_type = 'incremental_chart' if is_incremental else 'chart'
                    if chart_type not in self.miss_symbol[symbol]:
                        self.miss_symbol[symbol].append(chart_type)
        except Exception as e:
            print(f"yfinance download 실패, 개별 요청으로 fallback: {e}")
            # fallback: 기존 방식
            if is_incremental:
                self._request_incremental_individual(symbols, start_date, interval, end_date, limit)
            else:
                self._request_chart_individual(symbols, period, interval, limit)
        
        return self.chart_df
    
    def _request_incremental_individual(self, symbols, start_date, interval, end_date, limit):
        """증분 데이터 개별 심볼 요청 방식 (fallback)"""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        
        def fetch_incremental_symbol(symbol):
            ticker = yf.Ticker(symbol)
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                try:
                    df = ticker.history(start=start_date, end=end_date, interval=interval)
                    return symbol, df, True
                except Exception as e:
                    return symbol, pd.DataFrame(), False
        
        # 병렬 처리로 속도 개선
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_incremental_symbol, symbols[idx]): idx 
                      for idx in range(0, limit)}
            
            for future in tqdm(as_completed(futures), total=limit, desc="증분 데이터 요청", disable=True):
                symbol, df, success = future.result()
                
                if success and not df.empty:
                    if not self._check_has_key(self.hit_symbol, symbol):
                        self.hit_symbol[symbol] = list()
                    if 'incremental_chart' not in self.hit_symbol[symbol]:
                        self.hit_symbol[symbol].append('incremental_chart')
                    self.chart_df[symbol] = df
                else:
                    if not self._check_has_key(self.miss_symbol, symbol):
                        self.miss_symbol[symbol] = list()
                    if 'incremental_chart' not in self.miss_symbol[symbol]:
                        self.miss_symbol[symbol].append('incremental_chart')
    
    def _request_chart_individual(self, symbols, period, interval, limit):
        """개별 심볼 요청 방식 (fallback)"""
        from concurrent.futures import ThreadPoolExecutor, as_completed
        from contextlib import redirect_stdout, redirect_stderr
        from io import StringIO
        
        def fetch_single_symbol(symbol):
            ticker = yf.Ticker(symbol)
            with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                try:
                    df = ticker.history(period=period, interval=interval)
                    return symbol, df, True
                except Exception as e:
                    return symbol, pd.DataFrame(), False
        
        # 병렬 처리로 속도 개선
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = {executor.submit(fetch_single_symbol, symbols[idx]): idx 
                      for idx in range(0, limit)}
            
            for future in tqdm(as_completed(futures), total=limit, desc="데이터 요청", disable=True):
                symbol, df, success = future.result()
                
                if success and not df.empty:
                    if not self._check_has_key(self.hit_symbol, symbol):
                        self.hit_symbol[symbol] = list()
                    self.hit_symbol[symbol].append('chart')
                    self.chart_df[symbol] = df
                else:
                    if not self._check_has_key(self.miss_symbol, symbol):
                        self.miss_symbol[symbol] = list()
                    self.miss_symbol[symbol].append('chart')
    
    def request_incremental_chart(self, symbols: list, start_date, interval, end_date=None) -> dict:
        """
        특정 날짜부터 최신까지의 증분 데이터를 요청하는 메서드
        (하위 호환성을 위해 유지, 내부적으로 최적화된 request_chart 호출)
        
        Parameters:
        symbols: list - 주식 코드 리스트
        start_date: str - 시작 날짜 (YYYY-MM-DD 형식)  
        interval: str - 간격 ('1d', '1h' 등)
        end_date: str - 종료 날짜 (None이면 현재까지)
        
        Returns:
        dict - 차트 데이터 (주식코드: DataFrame)
        """
        # 최적화된 request_chart 함수를 사용
        return self.request_chart(
            symbols=symbols,
            interval=interval,
            start_date=start_date,
            end_date=end_date
        )
    
    '''
        @brief: Request financial data from datasource
        @param symbols: list of stock symbols to request financial data for
        @param type: 'annual' or 'quarter' to specify the type of financial data
        @param limit: optional limit on the number of symbols to process
        @return: dictionary of financial data for the requested symbols
        @note: If limit is not provided or exceeds the number of symbols, it defaults to the total number of symbols. The method uses tqdm for progress tracking.
    '''
    def request_financial(self, symbols:list, type, limit=None) -> dict:
        if (not limit) or (len(symbols) < limit): limit = len(symbols)
        for idx in tqdm(range(0,limit), desc="재무 데이터 요청", disable=True):  # 진행률 바 숨김
            ticker = yf.Ticker(symbols[idx])
            try:
                if type == "annual":
                    df = ticker.financials
                elif type == "quarter":
                    df = ticker.quarterly_financials
                else:
                    self.logger.fatal("Please the correct type(annual, quarter)")
                    return None
            except Exception as e:
                self.logger.info(f"The {symbols[idx]} couldn't received the financials data ")
            
            if not df.empty:
                if not self._check_has_key(self.hit_symbol, symbols[idx]):
                    self.hit_symbol[symbols[idx]] = list()
                self.hit_symbol[symbols[idx]].append('financial')
                self.financials_df[symbols[idx]] = df
            else:
                if not self._check_has_key(self.miss_symbol, symbols[idx]):
                    self.miss_symbol[symbols[idx]] = list()
                self.miss_symbol[symbols[idx]].append('financial')                
        
        return self.financials_df        