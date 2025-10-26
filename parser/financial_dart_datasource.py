import yfinance as yf
import yfinance as yf
import logging
import pandas as pd
import pickle
import os
import requests
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import xml.etree.ElementTree as ET
import zipfile
import io
from tqdm import tqdm
from logger import setup_logger
try:
    from .datasource_base import DataSourceBase
except (ImportError, ValueError):
    from datasource_base import DataSourceBase
from dotenv import load_dotenv

load_dotenv()

class DartDataSource(DataSourceBase):
    """
    DART(전자공시시스템) API를 사용한 한국 주식 재무제표 DataSource
    """
    
    def __init__(self, dart_api_key=None):
        dart_api_key = os.getenv("DART_API_KEY")
        if not dart_api_key:
            raise ValueError("DART API key is required. Get it from https://opendart.fss.or.kr/")
        
        
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")
        self.dart_api_key = dart_api_key
        self.dart_base_url = "https://opendart.fss.or.kr/api"
        
        # Session setup
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # 종목코드 -> 고유번호 매핑 캐시
        self.corp_code_cache = {}
        
        # DART 보고서 코드 매핑
        self.report_codes = {
            'annual': '11011',      # 사업보고서
            '1q': '11013',         # 1분기 보고서  
            '2q': '11012',         # 반기 보고서
            '3q': '11014',         # 3분기 보고서
            '4q': '11011'          # 사업보고서 (연간)
        }
        
        # 재무제표 구분 코드
        self.fs_div_codes = {
            'CFS': '연결재무제표',
            'OFS': '별도재무제표'
        }
        
        self.logger.info("DartFinancialDataSource initialized")
    
    # There is no need to override the abstract methods from DataSourceBase. Because the dart API does not support chart data.
    def request_chart(self, symbols:list, period=None, interval='1d', limit=None, start_date=None, end_date=None) -> dict :
        pass
    
    def request_financial(self, symbols: list, type, limit=None) -> dict:
        """
        재무제표 데이터 요청
        Args:
            symbols: 종목코드 리스트 (예: ['005930', '000660'])  
            type: 'annual' 또는 'quarter'
            limit: 제한할 종목 수
        """
        results = {}
        
        # Type validation
        if type.lower() in ["quarter", "quarterly"]:
            report_type = "quarter"
        elif type.lower() in ["annual", "yearly"]:
            report_type = "annual"
        else:
            self.logger.error(f"Invalid type: {type}. Must be 'annual' or 'quarter'")
            return {}
        
        for symbol in symbols[:limit] if limit else symbols:
            self.logger.info(f"Getting {report_type} financial data for {symbol}")
            
            try:
                financial_data = self._get_dart_financial(symbol, report_type)
                results[symbol] = financial_data
                
                if financial_data:
                    total_records = sum(len(df) for df in financial_data.values() if not df.empty)
                    self.logger.info(f"✓ {symbol}: {total_records} financial records")
                else:
                    self.logger.warning(f"✗ {symbol}: No financial data found")
                    
            except Exception as e:
                self.logger.error(f"Error getting financial data for {symbol}: {e}")
                results[symbol] = {
                    'income_statement': pd.DataFrame(),
                    'balance_sheet': pd.DataFrame(),
                    'cash_flow': pd.DataFrame()
                }
            
            time.sleep(1)  # API 호출 제한 (초당 1회)
        
        return results
    
    def _get_dart_financial(self, symbol: str, report_type: str) -> Dict[str, pd.DataFrame]:
        """DART API를 통한 재무제표 수집"""
        try:
            # 1. 고유번호 조회
            corp_code = self._get_corp_code(symbol)
            if not corp_code:
                self.logger.warning(f"Corp code not found for {symbol}")
                return {}
            
            # 2. 재무제표 데이터 수집
            current_year = datetime.now().year
            years = list(range(current_year - 2, current_year + 1))  # 최근 3년
            
            all_financial_data = []
            
            for year in years:
                self.logger.debug(f"Collecting data for {symbol} - {year}")
                
                if report_type == "quarter":
                    # 분기별 데이터 수집
                    quarters = ['1q', '2q', '3q', '4q']
                    for quarter in quarters:
                        data = self._fetch_dart_financial_statements(
                            corp_code, str(year), self.report_codes[quarter], f"{year}Q{quarters.index(quarter)+1}"
                        )
                        if data:
                            all_financial_data.extend(data)
                else:
                    # 연간 데이터 수집
                    data = self._fetch_dart_financial_statements(
                        corp_code, str(year), self.report_codes['annual'], str(year)
                    )
                    if data:
                        all_financial_data.extend(data)
                
                time.sleep(0.5)  # API 호출 간격
            
            # 3. DataFrame으로 변환 및 정리
            processed_data = self._process_dart_data(all_financial_data)
            return processed_data
            
        except Exception as e:
            self.logger.error(f"DART API error for {symbol}: {e}")
            return {}
    
    def _get_corp_code(self, symbol: str) -> str:
        """종목코드로 DART 고유번호 조회 (캐싱 포함)"""
        try:
            clean_symbol = symbol.replace('.KS', '').replace('.KQ', '').zfill(6)
            
            # 캐시에서 먼저 확인
            if clean_symbol in self.corp_code_cache:
                return self.corp_code_cache[clean_symbol]
            
            # API로 전체 고유번호 목록 다운로드
            self.logger.info("Downloading corp code list from DART...")
            url = f"{self.dart_base_url}/corpCode.xml"
            params = {'crtfc_key': self.dart_api_key}
            
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # ZIP 파일 압축 해제
            with zipfile.ZipFile(io.BytesIO(response.content)) as zip_file:
                xml_content = zip_file.read('CORPCODE.xml')
            
            # XML 파싱
            root = ET.fromstring(xml_content)
            found_count = 0
            
            for item in root.findall('.//list'):
                stock_code_elem = item.find('stock_code')
                corp_code_elem = item.find('corp_code')
                corp_name_elem = item.find('corp_name')
                
                if (stock_code_elem is not None and 
                    corp_code_elem is not None and 
                    stock_code_elem.text):
                    
                    stock_code = stock_code_elem.text.zfill(6)
                    corp_code = corp_code_elem.text
                    corp_name = corp_name_elem.text if corp_name_elem is not None else ''
                    
                    # 캐시에 저장
                    self.corp_code_cache[stock_code] = corp_code
                    found_count += 1
            
            self.logger.info(f"Loaded {found_count} corp codes")
            
            return self.corp_code_cache.get(clean_symbol)
            
        except Exception as e:
            self.logger.error(f"Error getting corp_code for {symbol}: {e}")
            return None
    
    def _fetch_dart_financial_statements(self, corp_code: str, year: str, report_code: str, period_label: str) -> List[Dict]:
        """DART API로 재무제표 상세 데이터 조회"""
        try:
            statements_data = []
            
            # 연결재무제표 우선, 없으면 별도재무제표
            for fs_div in ['CFS', 'OFS']:
                self.logger.debug(f"Fetching {fs_div} for {year} {report_code}")
                
                url = f"{self.dart_base_url}/fnlttSinglAcntAll.json"
                params = {
                    'crtfc_key': self.dart_api_key,
                    'corp_code': corp_code,
                    'bsns_year': year,
                    'reprt_code': report_code,
                    'fs_div': fs_div
                }
                
                response = self.session.get(url, params=params, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get('status') == '000':
                        # 성공
                        items = data.get('list', [])
                        for item in items:
                            item['period'] = period_label
                            item['fs_div'] = fs_div
                            statements_data.append(item)
                        
                        if statements_data:
                            self.logger.debug(f"✓ Found {len(items)} accounts for {period_label} ({fs_div})")
                            break  # 연결재무제표 있으면 별도재무제표는 skip
                        
                    elif data.get('status') == '013':
                        # 데이터 없음
                        self.logger.debug(f"No data for {year} {report_code} {fs_div}")
                        continue
                    else:
                        # 기타 오류
                        self.logger.warning(f"DART API error: {data.get('message', 'Unknown error')}")
                        continue
                else:
                    self.logger.warning(f"HTTP error {response.status_code} for {year} {report_code}")
                
                time.sleep(0.2)  # API 호출 간격
            
            return statements_data
            
        except Exception as e:
            self.logger.error(f"Error fetching DART statements: {e}")
            return []
    
    def _process_dart_data(self, financial_data: List[Dict]) -> Dict[str, pd.DataFrame]:
        """DART 원시 데이터를 표준 재무제표 형태로 변환"""
        try:
            # 재무제표별로 데이터 분류
            categorized_data = {
                'income_statement': {},  # 손익계산서
                'balance_sheet': {},     # 재무상태표
                'cash_flow': {}          # 현금흐름표
            }
            
            for item in financial_data:
                account_nm = item.get('account_nm', '').strip()
                sj_nm = item.get('sj_nm', '').strip()  # 재무제표명
                thstrm_amount = item.get('thstrm_amount', '0')
                period = item.get('period', '')
                
                if not account_nm or not period:
                    continue
                
                # 재무제표 분류
                statement_type = self._classify_account(account_nm, sj_nm)
                if not statement_type:
                    continue
                
                # 금액 정리
                amount = self._clean_amount(thstrm_amount)
                
                # 데이터 저장
                if account_nm not in categorized_data[statement_type]:
                    categorized_data[statement_type][account_nm] = {}
                
                categorized_data[statement_type][account_nm][period] = amount
            
            # DataFrame 생성
            result = {}
            for statement_type, accounts in categorized_data.items():
                if accounts:
                    df = pd.DataFrame.from_dict(accounts, orient='index')
                    df = df.fillna(0)
                    
                    # 컬럼 정렬 (시간순)
                    cols = sorted(df.columns, key=self._sort_period_key)
                    df = df[cols]
                    
                    result[statement_type] = df
                    self.logger.debug(f"{statement_type}: {len(df)} accounts, {len(df.columns)} periods")
                else:
                    result[statement_type] = pd.DataFrame()
            
            return result
            
        except Exception as e:
            self.logger.error(f"Error processing DART data: {e}")
            return {
                'income_statement': pd.DataFrame(),
                'balance_sheet': pd.DataFrame(),
                'cash_flow': pd.DataFrame()
            }
    
    def _classify_account(self, account_nm: str, sj_nm: str) -> str:
        """계정과목명으로 재무제표 유형 분류"""
        account_nm = account_nm.lower()
        sj_nm = sj_nm.lower()
        
        # 손익계산서 키워드
        income_keywords = [
            '매출', '수익', '영업이익', '당기순이익', '순이익', '영업손익', '법인세',
            '이자수익', '이자비용', '판매비', '관리비', '연구개발비', '감가상각비',
            '매출원가', '매출총이익', '금융수익', '금융비용', '기타수익', '기타비용'
        ]
        
        # 재무상태표 키워드  
        balance_keywords = [
            '자산', '부채', '자본', '현금', '재고', '매출채권', '매입채무', 
            '유형자산', '무형자산', '투자자산', '당좌자산', '비유동자산',
            '단기차입금', '장기차입금', '자본금', '이익잉여금'
        ]
        
        # 현금흐름표 키워드
        cashflow_keywords = [
            '현금흐름', '영업활동', '투자활동', '재무활동', '현금의증감',
            '영업활동현금흐름', '투자활동현금흐름', '재무활동현금흐름'
        ]
        
        # 재무제표명으로 1차 분류
        if any(keyword in sj_nm for keyword in ['손익계산서', '포괄손익계산서']):
            return 'income_statement'
        elif any(keyword in sj_nm for keyword in ['재무상태표', '대차대조표']):
            return 'balance_sheet'
        elif any(keyword in sj_nm for keyword in ['현금흐름표', '현금흐름']):
            return 'cash_flow'
        
        # 계정과목명으로 2차 분류
        if any(keyword in account_nm for keyword in income_keywords):
            return 'income_statement'
        elif any(keyword in account_nm for keyword in balance_keywords):
            return 'balance_sheet'
        elif any(keyword in account_nm for keyword in cashflow_keywords):
            return 'cash_flow'
        
        return None
    
    def _clean_amount(self, amount_str: str) -> float:
        """금액 문자열을 숫자로 변환"""
        try:
            if not amount_str or amount_str == '-':
                return 0.0
            
            # 쉼표 제거 및 숫자 변환
            cleaned = amount_str.replace(',', '').replace(' ', '')
            
            # 괄호로 둘러싸인 음수 처리
            if cleaned.startswith('(') and cleaned.endswith(')'):
                cleaned = '-' + cleaned[1:-1]
            
            return float(cleaned)
        except (ValueError, AttributeError):
            return 0.0
    
    def _sort_period_key(self, period: str) -> str:
        """기간 정렬용 키 생성"""
        try:
            # 연간: "2023" -> "2023_0"
            # 분기: "2023Q1" -> "2023_1"
            if 'Q' in period:
                year, quarter = period.split('Q')
                return f"{year}_{quarter}"
            else:
                return f"{period}_0"
        except:
            return period
    
    def get_company_info(self, symbol: str) -> Dict:
        """기업 기본정보 조회"""
        try:
            corp_code = self._get_corp_code(symbol)
            if not corp_code:
                return {}
            
            url = f"{self.dart_base_url}/company.json"
            params = {
                'crtfc_key': self.dart_api_key,
                'corp_code': corp_code
            }
            
            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('status') == '000':
                    return data
            
            return {}
            
        except Exception as e:
            self.logger.error(f"Error getting company info for {symbol}: {e}")
            return {}
    
    def save_financial_data_to_excel(self, symbol: str, report_type: str, financial_data: Dict[str, pd.DataFrame], filename: str = None):
        """재무데이터를 Excel 파일로 저장"""
        if not filename:
            filename = f"{report_type}_{symbol}_dart_financial_data.xlsx"
        
        try:
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                for statement_name, df in financial_data.items():
                    if not df.empty:
                        sheet_name = statement_name[:31]  # Excel 시트명 길이 제한
                        df.to_excel(writer, sheet_name=sheet_name)
            
            self.logger.info(f"Financial data saved to {filename}")
            
        except Exception as e:
            self.logger.error(f"Error saving to Excel: {e}")

def main():
    # DataSource 초기화
    datasource = DartDataSource()
    
    # 테스트할 종목들 (삼성전자, SK하이닉스)
    symbols = ["005930", "000660"]
    
    print("=== DART Financial DataSource Test ===")
    
    # 1. 연간 재무데이터 수집
    print("\n1. Annual Financial Data:")
    annual_data = datasource.request_financial(symbols, "annual", limit=1)
    
    for symbol, data in annual_data.items():
        print(f"\n{symbol} Annual Data:")
        for statement_name, df in data.items():
            if not df.empty:
                print(f"  {statement_name}: {len(df)} accounts, {len(df.columns)} periods")
                print(f"    Periods: {list(df.columns)}")
                
                # 주요 계정 미리보기
                if len(df) > 0:
                    print(f"    Sample accounts: {list(df.index[:3])}")
    
    # 2. 분기별 재무데이터 수집  
    print("\n2. Quarterly Financial Data:")
    quarterly_data = datasource.request_financial(symbols[:1], "quarter", limit=1)
    
    for symbol, data in quarterly_data.items():
        print(f"\n{symbol} Quarterly Data:")
        for statement_name, df in data.items():
            if not df.empty:
                print(f"  {statement_name}: {len(df)} accounts, {len(df.columns)} periods")
                print(f"    Periods: {list(df.columns)}")
    
    # 3. Excel 파일 저장
    if annual_data and "005930" in annual_data:
        print("\n3. Saving to Excel:")
        datasource.save_financial_data_to_excel("005930", "annual",annual_data["005930"])

    if quarterly_data and "005930" in quarterly_data:
        print("\n3. Saving to Excel:")
        datasource.save_financial_data_to_excel("005930", "quarterly", quarterly_data["005930"])
    
    # 4. 기업정보 조회
    print("\n5. Company Info:")
    company_info = datasource.get_company_info("005930")
    if company_info:
        print(f"Company: {company_info.get('corp_name', 'N/A')}")
        print(f"CEO: {company_info.get('ceo_nm', 'N/A')}")
        print(f"Industry: {company_info.get('bizr_no', 'N/A')}")

if __name__ == "__main__":
    main()        