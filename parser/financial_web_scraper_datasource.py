import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
from typing import Dict, Optional, List
import logging
try:
    from .datasource_base import DataSourceBase
except (ImportError, ValueError):
    from datasource_base import DataSourceBase

class StockAnalysisDataSource(DataSourceBase):
    def __init__(self):
        # Logger setup
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(self.__class__.__name__)
        
        self.base_url = "https://stockanalysis.com"
        self.session = requests.Session()
        
        # User-Agent 설정으로 차단 방지
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        self.logger.info("StockAnalysisDataSource initialized successfully")
    
    def request_charts(self, symbols: list, period, interval, limit=None) -> dict:
        """
        Base class 메서드 구현 - 차트 데이터 요청
        StockAnalysis.com에서는 차트 데이터 직접 제공하지 않으므로 yfinance 폴백 사용
        """
        results = {}
        
        try:
            import yfinance as yf
            
            for symbol in symbols[:limit] if limit else symbols:
                self.logger.info(f"Getting chart data for {symbol}")
                try:
                    ticker = yf.Ticker(symbol)
                    chart_data = ticker.history(period=period, interval=interval)
                    results[symbol] = chart_data
                    
                    if not chart_data.empty:
                        self.logger.info(f"✓ Chart data for {symbol}: {len(chart_data)} records")
                    else:
                        self.logger.warning(f"✗ No chart data for {symbol}")
                        
                except Exception as e:
                    self.logger.error(f"Error getting chart data for {symbol}: {e}")
                    results[symbol] = pd.DataFrame()
                
                time.sleep(1)  # Rate limiting
                
        except ImportError:
            self.logger.error("yfinance not installed. Chart data unavailable.")
            for symbol in symbols:
                results[symbol] = pd.DataFrame()
        
        return results
    
    def request_financials(self, symbols: list, type, limit=None) -> dict:
        """
        Base class 메서드 구현 - 재무 데이터 요청
        type: "annual" 또는 "quarter"
        """
        results = {}
        
        # Type validation and mapping
        if type.lower() in ["quarter", "quarterly"]:
            data_type = "quarterly"
        elif type.lower() in ["annual", "yearly"]:
            data_type = "annual"
        else:
            self.logger.error(f"Invalid type: {type}. Must be 'annual' or 'quarter'")
            return {}
        
        for symbol in symbols[:limit] if limit else symbols:
            self.logger.info(f"Getting {data_type} financial data for {symbol}")
            
            try:
                financial_data = self.get_financial_data(symbol, data_type)
                results[symbol] = financial_data
                
                if financial_data:
                    total_records = sum(len(df) for df in financial_data.values() if not df.empty)
                    self.logger.info(f"✓ Financial data for {symbol}: {total_records} total records")
                else:
                    self.logger.warning(f"✗ No financial data for {symbol}")
                    
            except Exception as e:
                self.logger.error(f"Error getting financial data for {symbol}: {e}")
                results[symbol] = {}
            
            time.sleep(2)  # Rate limiting for web scraping
        
        return results
    
    def get_financial_data(self, symbol: str, data_type: str = "annual") -> Dict[str, pd.DataFrame]:
        """
        Financial 데이터 스크래핑
        data_type: "annual" 또는 "quarterly"
        """
        financial_statements = {
            'income_statement': 'financials',
            'balance_sheet': 'financials/balance-sheet', 
            'cash_flow': 'financials/cash-flow-statement',
            'ratios': 'financials/ratios'
        }
        
        all_data = {}
        
        for statement_name, statement_path in financial_statements.items():
            self.logger.debug(f"Scraping {statement_name} ({data_type}) for {symbol}")
            
            if data_type == "quarterly":
                url = f"{self.base_url}/stocks/{symbol.lower()}/{statement_path}/?p=quarterly"
            else:
                url = f"{self.base_url}/stocks/{symbol.lower()}/{statement_path}"
            
            try:
                response = self.session.get(url, timeout=15)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                df = self._extract_financial_table(soup, statement_name)
                
                if not df.empty:
                    # Clean and standardize data
                    df = self._clean_financial_data(df)
                    all_data[statement_name] = df
                    self.logger.debug(f"✓ {statement_name}: {len(df)} rows, {len(df.columns)} columns")
                else:
                    self.logger.debug(f"✗ {statement_name}: No data found")
                    all_data[statement_name] = pd.DataFrame()
                    
                time.sleep(1)  # Rate limiting
                
            except requests.RequestException as e:
                self.logger.error(f"Network error ({statement_name}): {e}")
                all_data[statement_name] = pd.DataFrame()
            except Exception as e:
                self.logger.error(f"Scraping error ({statement_name}): {e}")
                all_data[statement_name] = pd.DataFrame()
        
        return all_data
    
    def _extract_financial_table(self, soup, statement_type: str) -> pd.DataFrame:
        """재무제표 테이블 추출"""
        try:
            # 테이블 찾기 - 여러 가능한 셀렉터 시도
            table_selectors = [
                'table.whitespace-nowrap',
                'table[data-table]',
                'table.w-full',
                'table.financials',
                'table'
            ]
            
            table = None
            for selector in table_selectors:
                tables = soup.select(selector)
                if tables:
                    # 가장 큰 테이블 선택 (데이터가 많은 것)
                    table = max(tables, key=lambda t: len(t.find_all('tr')))
                    break
            
            if not table:
                self.logger.debug("No table found")
                return pd.DataFrame()
            
            # 헤더 추출
            headers = []
            thead = table.find('thead')
            if thead:
                header_row = thead.find('tr')
                if header_row:
                    for th in header_row.find_all(['th', 'td']):
                        header_text = th.get_text().strip()
                        headers.append(header_text if header_text else 'Unknown')
            
            # 헤더가 없으면 첫 번째 행을 헤더로 사용
            if not headers:
                first_row = table.find('tr')
                if first_row:
                    for cell in first_row.find_all(['th', 'td']):
                        header_text = cell.get_text().strip()
                        headers.append(header_text if header_text else 'Unknown')
            
            # 데이터 행 추출
            data_rows = []
            tbody = table.find('tbody')
            rows = tbody.find_all('tr') if tbody else table.find_all('tr')[1:]  # 첫 번째 행 제외
            
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if cells:
                    row_data = []
                    for cell in cells:
                        cell_text = cell.get_text().strip()
                        # 숫자 데이터 정리
                        cell_text = self._clean_financial_value(cell_text)
                        row_data.append(cell_text)
                    
                    # 헤더 수와 맞추기
                    while len(row_data) < len(headers):
                        row_data.append('')
                    
                    data_rows.append(row_data[:len(headers)])
            
            if not data_rows or not headers:
                return pd.DataFrame()
            
            # DataFrame 생성
            df = pd.DataFrame(data_rows, columns=headers)
            
            # 첫 번째 열이 metric names인 경우 인덱스로 설정
            if len(df.columns) > 1:
                df.set_index(df.columns[0], inplace=True)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Table extraction error: {e}")
            return pd.DataFrame()
    
    def _clean_financial_value(self, value: str) -> str:
        """재무 데이터 값 정리"""
        if not value:
            return ''
        
        # 공통 정리
        value = value.replace(',', '').replace('$', '').strip()
        
        # 특수 문자 처리
        if value in ['-', '—', 'n/a', 'N/A', '']:
            return '0'
        
        # 괄호 안의 음수 처리 (123) -> -123
        if value.startswith('(') and value.endswith(')'):
            value = '-' + value[1:-1]
        
        return value
    
    def _clean_financial_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """재무 데이터 정리 및 표준화"""
        try:
            if df is None or df.empty:
                return df
            
            # Remove rows and columns with all NaN/empty values
            df = df.dropna(how='all')
            df = df.dropna(axis=1, how='all')
            
            # 수치 데이터 변환 시도
            for col in df.columns:
                if df[col].dtype == 'object':
                    try:
                        # 숫자로 변환 가능한 데이터 변환
                        df[col] = pd.to_numeric(df[col], errors='ignore')
                    except:
                        pass
            
            return df
            
        except Exception as e:
            self.logger.error(f"Error cleaning financial data: {e}")
            return df
    
    def get_stock_overview(self, symbol: str) -> Dict:
        """주식 기본 정보 스크래핑 (기존 기능 유지)"""
        url = f"{self.base_url}/stocks/{symbol.lower()}/"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            data = {
                'symbol': symbol.upper(),
                'company_name': self._extract_company_name(soup),
                'current_price': self._extract_current_price(soup),
                'price_change': self._extract_price_change(soup),
                'volume': self._extract_volume(soup),
                'market_cap': self._extract_market_cap(soup),
                'pe_ratio': self._extract_pe_ratio(soup),
                'dividend_yield': self._extract_dividend_yield(soup),
                'day_range': self._extract_day_range(soup),
                'year_range': self._extract_52week_range(soup),
                'beta': self._extract_beta(soup),
                'revenue_ttm': self._extract_revenue_ttm(soup),
                'description': self._extract_description(soup)
            }
            
            return data
            
        except requests.RequestException as e:
            self.logger.error(f"Network error: {e}")
            return {}
        except Exception as e:
            self.logger.error(f"Scraping error: {e}")
            return {}
    
    
    def save_financial_data_to_excel(self, symbol: str, data: Dict, filename: str = None):
        """재무 데이터를 Excel 파일로 저장 (기존 기능 유지)"""
        if not filename:
            filename = f"{symbol.upper()}_financial_data.xlsx"
        
        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                # 연간 데이터
                for statement_name, df in data['annual_data'].items():
                    if not df.empty:
                        sheet_name = f"Annual_{statement_name}"[:31]
                        df.to_excel(writer, sheet_name=sheet_name)
                
                # 분기별 데이터
                for statement_name, df in data['quarterly_data'].items():
                    if not df.empty:
                        sheet_name = f"Quarterly_{statement_name}"[:31]
                        df.to_excel(writer, sheet_name=sheet_name)
            
            self.logger.info(f"Data saved to {filename}")
            
        except Exception as e:
            self.logger.error(f"Excel save error: {e}")
    
    # 기존 helper 메서드들 유지
    def _extract_company_name(self, soup) -> str:
        try:
            h1_tag = soup.find('h1')
            if h1_tag:
                text = h1_tag.get_text().strip()
                match = re.match(r'^(.+?)\s*\([A-Z]+\)', text)
                if match:
                    return match.group(1).strip()
                return text
            return "N/A"
        except:
            return "N/A"
    
    def _extract_current_price(self, soup) -> str:
        try:
            selectors = [
                '[data-field="price"]',
                '.text-4xl',
                '.text-3xl',
                'div[class*="price"]'
            ]
            
            for selector in selectors:
                price_elem = soup.select_one(selector)
                if price_elem:
                    price_text = price_elem.get_text().strip()
                    price_match = re.search(r'\$?([0-9,]+\.?[0-9]*)', price_text)
                    if price_match:
                        return f"${price_match.group(1)}"
            
            return "N/A"
        except:
            return "N/A"
    
    def _extract_price_change(self, soup) -> str:
        try:
            change_selectors = [
                '[data-field="change"]',
                '.text-green-600',
                '.text-red-600',
                'span[class*="change"]'
            ]
            
            for selector in change_selectors:
                change_elem = soup.select_one(selector)
                if change_elem:
                    return change_elem.get_text().strip()
            
            return "N/A"
        except:
            return "N/A"
    
    def _extract_table_value(self, soup, label: str) -> str:
        try:
            rows = soup.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    if label.lower() in cells[0].get_text().lower():
                        return cells[1].get_text().strip()
            return "N/A"
        except:
            return "N/A"
    
    def _extract_volume(self, soup) -> str:
        return self._extract_table_value(soup, "volume")
    
    def _extract_market_cap(self, soup) -> str:
        return self._extract_table_value(soup, "market cap")
    
    def _extract_pe_ratio(self, soup) -> str:
        return self._extract_table_value(soup, "pe ratio")
    
    def _extract_dividend_yield(self, soup) -> str:
        return self._extract_table_value(soup, "dividend yield")
    
    def _extract_day_range(self, soup) -> str:
        return self._extract_table_value(soup, "day's range")
    
    def _extract_52week_range(self, soup) -> str:
        return self._extract_table_value(soup, "52-week range")
    
    def _extract_beta(self, soup) -> str:
        return self._extract_table_value(soup, "beta")
    
    def _extract_revenue_ttm(self, soup) -> str:
        return self._extract_table_value(soup, "revenue")
    
    def _extract_description(self, soup) -> str:
        try:
            about_section = soup.find(text=re.compile(r"About\s+[A-Z]+"))
            if about_section:
                parent = about_section.parent
                next_p = parent.find_next('p')
                if next_p:
                    description = next_p.get_text().strip()
                    if len(description) > 200:
                        description = description[:200] + "..."
                    return description
            return "N/A"
        except:
            return "N/A"

if __name__ == "__main__":
    """사용 예시"""
    # DataSource 초기화
    datasource = StockAnalysisDataSource()
    
    # Base class 메서드 사용 예시
    symbols = ["AAPL", "MSFT", "GOOGL"]
    
    print("=== Base Class Methods Test ===")
    
    # 1. Charts 요청 (yfinance 폴백 사용)
    print("\n1. Chart Data Request:")
    charts = datasource.request_charts(symbols, period="1y", interval="1d", limit=2)
    for symbol, data in charts.items():
        print(f"  {symbol}: {len(data)} records")
    
    # 2. Financials 요청
    print("\n2. Financial Data Request (Annual):")
    financials = datasource.request_financials(symbols[:1], type="annual")
    for symbol, data in financials.items():
        print(f"  {symbol}: {len(data)} statements")
        for stmt_name, df in data.items():
            if not df.empty:
                print(f"    - {stmt_name}: {len(df)} rows, {len(df.columns)} cols")
                
    # 3. Financials 요청
    print("\n3. Financial Data Request (Quarterly):")
    financials = datasource.request_financials(symbols[:1], type="quarterly")
    for symbol, data in financials.items():
        print(f"  {symbol}: {len(data)} statements")
        for stmt_name, df in data.items():
            if not df.empty:
                print(f"    - {stmt_name}: {len(df)} rows, {len(df.columns)} cols")                
    
    # 3. 기존 기능들도 사용 가능
    print("\n3. Stock Overview:")
    overview = datasource.get_stock_overview("AAPL")
    for key, value in list(overview.items())[:5]:  # 처음 5개만 출력
        print(f"  {key}: {value}")
    
    # 4. 파일 시스템 저장/로드 (Base class 메서드)
    if charts and "AAPL" in charts and not charts["AAPL"].empty:
        print("\n4. File System Operations:")
        datasource.write_data_to_fs(charts["AAPL"], "aapl_chart_data.pkl")
        loaded_data = datasource.read_data_from_fs("aapl_chart_data.pkl")
        print(f"  Saved and loaded chart data: {len(loaded_data)} records")