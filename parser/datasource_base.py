import pandas as pd
import pickle
import os
import shutil
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import pytz

class DataSourceBase(ABC):
    # 나라별 주식 시장 정보
    MARKET_INFO = {
        'usa': {
            'timezone': 'US/Eastern',
            'open_time': '09:30',
            'close_time': '16:00',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        },
        'kor': {
            'timezone': 'Asia/Seoul',
            'open_time': '09:00',
            'close_time': '15:30',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        },
        'jap': {
            'timezone': 'Asia/Tokyo',
            'open_time': '09:00',
            'close_time': '15:00',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        },
        'germany': {
            'timezone': 'Europe/Berlin',
            'open_time': '09:00',
            'close_time': '17:30',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        },
        'china': {
            'timezone': 'Asia/Shanghai',
            'open_time': '09:30',
            'close_time': '15:00',
            'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        }
    }
    
    def _detect_market_from_symbols(self, symbols):
        """주식 코드로부터 시장을 감지"""
        if not symbols:
            return 'usa'  # 기본값
        
        # 첫 번째 주식 코드로 시장 판단
        first_symbol = symbols[0].upper()
        
        if '.KS' in first_symbol or '.KQ' in first_symbol:
            return 'kor'
        elif '.T' in first_symbol or '.JP' in first_symbol:
            return 'jap'
        elif '.DE' in first_symbol or '.F' in first_symbol:
            return 'germany'
        elif '.SS' in first_symbol or '.SZ' in first_symbol:
            return 'china'
        else:
            return 'usa'  # .US, .O 등
    
    def _is_market_open(self, market):
        """해당 시장이 열려있는지 확인"""
        if market not in self.MARKET_INFO:
            return False
        
        market_info = self.MARKET_INFO[market]
        tz = pytz.timezone(market_info['timezone'])
        now = datetime.now(tz)
        
        # 주말 체크
        if now.strftime('%A') not in market_info['days']:
            return False
        
        # 시간 체크
        current_time = now.strftime('%H:%M')
        return market_info['open_time'] <= current_time <= market_info['close_time']
    
    def _get_last_market_close(self, market):
        """해당 시장의 마지막 마감 시간 계산"""
        if market not in self.MARKET_INFO:
            return None
        
        market_info = self.MARKET_INFO[market]
        tz = pytz.timezone(market_info['timezone'])
        now = datetime.now(tz)
        
        # 오늘이 주말이면 금요일 마감 시간으로 설정
        if now.strftime('%A') not in market_info['days']:
            # 금요일로 되돌리기
            days_back = (now.weekday() - 4) % 7
            if days_back == 0:  # 오늘이 금요일인 경우
                days_back = 7
            last_friday = now - timedelta(days=days_back)
            last_friday = last_friday.replace(hour=int(market_info['close_time'].split(':')[0]), 
                                           minute=int(market_info['close_time'].split(':')[1]), 
                                           second=0, microsecond=0)
            return last_friday
        
        # 오늘이 평일인 경우
        today_close = now.replace(hour=int(market_info['close_time'].split(':')[0]), 
                                minute=int(market_info['close_time'].split(':')[1]), 
                                second=0, microsecond=0)
        
        # 아직 시장이 열리지 않았으면 어제 마감 시간
        if now < today_close:
            yesterday = now - timedelta(days=1)
            # 어제가 주말이면 금요일 마감 시간
            while yesterday.strftime('%A') not in market_info['days']:
                yesterday -= timedelta(days=1)
            return yesterday.replace(hour=int(market_info['close_time'].split(':')[0]), 
                                  minute=int(market_info['close_time'].split(':')[1]), 
                                  second=0, microsecond=0)
        
        return today_close
    
    def _is_data_fresh(self, file_name, market):
        """데이터가 신선한지 확인 (해당 시장 기준)"""
        print(f"📊 데이터 신선도 확인 중...")
        print(f"  - 파일: {file_name}")
        print(f"  - 시장: {market}")
        
        if not os.path.exists(file_name):
            print(f"  ❌ 파일이 존재하지 않음 → 오래된 데이터")
            return False
        
        try:
            with open(file_name, "rb") as f:
                loaded_data = pickle.load(f)
            
            # 구버전 호환성 (메타데이터가 없는 경우)
            if isinstance(loaded_data, pd.DataFrame):
                data_df = loaded_data
            else:
                data_df = loaded_data.get('data', {})
            
            # 데이터가 비어있으면 오래된 것으로 간주
            if not data_df or len(data_df) == 0:
                print(f"  ❌ 데이터가 비어있음")
                return False
            
            # 첫 번째 주식의 마지막 날짜를 데이터 최신 시점으로 사용
            first_symbol_data = None
            first_symbol = None
            for symbol, df in data_df.items():
                if not df.empty:
                    first_symbol_data = df
                    first_symbol = symbol
                    break
            
            if first_symbol_data is None or first_symbol_data.empty:
                print(f"  ❌ 유효한 데이터가 없음")
                return False
            
            # 실제 데이터의 마지막 날짜를 사용
            data_last_date = first_symbol_data.index.max()
            print(f"  📈 {first_symbol} 데이터의 마지막 날짜: {data_last_date.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 날짜만 비교하기 위해 시간 부분 제거 (timezone-aware로 변환)
            if data_last_date.tzinfo is None:
                # naive datetime이면 해당 시장의 timezone으로 설정
                market_tz = pytz.timezone(self.MARKET_INFO[market]['timezone'])
                data_last_date = market_tz.localize(data_last_date.replace(hour=23, minute=59, second=59))
                print(f"  🌏 데이터 날짜를 {market} 시간대로 변환: {data_last_date.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            
            data_last_date_utc = data_last_date.astimezone(pytz.UTC)
            print(f"  🌍 데이터 날짜 (UTC): {data_last_date_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            # 해당 시장의 마지막 마감 시간
            last_market_close = self._get_last_market_close(market)
            if not last_market_close:
                print(f"  ❌ 시장 마감 시간 계산 실패 → 오래된 데이터로 간주")
                return False
            
            print(f"  🕐 {market} 시장의 마지막 마감 시간: {last_market_close.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # 마켓 시간대를 UTC로 변환
            market_tz = pytz.timezone(self.MARKET_INFO[market]['timezone'])
            
            # last_market_close가 naive datetime인지 확인
            if last_market_close.tzinfo is None:
                # 해당 마켓 시간대로 localize
                last_market_close_localized = market_tz.localize(last_market_close)
                print(f"  🌏 마감 시간을 {market} 시간대로 설정: {last_market_close_localized.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            else:
                # 이미 timezone이 있다면 그대로 사용
                last_market_close_localized = last_market_close
            
            # UTC로 변환
            last_market_close_utc = last_market_close_localized.astimezone(pytz.UTC)
            print(f"  🌍 마감 시간 (UTC): {last_market_close_utc.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            # 비교 및 결과
            is_fresh = data_last_date_utc >= last_market_close_utc
            print(f"     데이터 날짜 >= 마감 시간? {data_last_date_utc.strftime('%Y-%m-%d')} >= {last_market_close_utc.strftime('%Y-%m-%d')}")
            
            if is_fresh:
                print(f"  ✅ 결론: 최신 데이터 (데이터가 마감 이후 또는 같은 날)")
            else:
                print(f"  ❌ 결론: 오래된 데이터 (데이터가 마감 이전)")
            
            # 데이터의 마지막 날짜가 마켓 마감 시간과 같거나 이후면 신선함
            return is_fresh
            
        except Exception as e:
            print(f"  ❌ 데이터 신선도 확인 중 오류: {e} → 오래된 데이터로 간주")
            return False

    @abstractmethod
    def request_chart(self, symbols:list, period=None, interval='1d', limit=None, start_date=None, end_date=None) -> dict :
        """
        차트 데이터를 요청하는 추상 메서드 (통합 버전)
        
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
        pass

    @abstractmethod
    def request_incremental_chart(self, symbols:list, start_date, interval, end_date=None) -> dict:
        """
        특정 날짜부터 최신까지의 증분 데이터를 요청하는 추상 메서드
        
        Parameters:
        symbols: list - 주식 코드 리스트  
        start_date: str - 시작 날짜 (YYYY-MM-DD 형식)
        interval: str - 간격 ('1d', '1h' 등)
        end_date: str - 종료 날짜 (None이면 현재까지)
        
        Returns:
        dict - 차트 데이터 (주식코드: DataFrame)
        """
        pass

    @abstractmethod
    def request_financial(self, symbols:list, type, limit=None) -> dict:
        pass 
    
    def write_data_to_fs(self, chart_df, file_name):
        """기존 write 함수 - 개선된 버전"""
        # 디렉토리가 없으면 생성
        os.makedirs(os.path.dirname(file_name), exist_ok=True)
        
        # 메타데이터 추가 (저장 시간)
        data_to_save = {
            'data': chart_df,
            'saved_at': datetime.now(),
        }
        
        with open(file_name, "wb") as f:
            pickle.dump(data_to_save, f)
        print(f"데이터 저장 완료: {file_name}")
    
    def read_data_from_fs(self, file_name):
        """기존 read 함수 - 개선된 버전"""
        with open(file_name, "rb") as f:
            loaded_data = pickle.load(f)
        
        # 구버전 호환성 (메타데이터가 없는 경우)
        if isinstance(loaded_data, pd.DataFrame):
            return loaded_data
        else:
            return loaded_data['data']  


    def get_incremental_chart_data(self, stock_code_list, period, interval, file_name, limit=None, read_from_fs=True, max_rows=None):
        """
        증분 방식으로 차트 데이터를 가져오는 함수 (기존 데이터에 최신 데이터만 추가)
        
        Parameters:
        stock_code_list: list - 주식 코드 리스트
        period: str - 기간 ('5y', '1y' 등)
        interval: str - 간격 ('1d', '1h' 등)
        file_name: str - 저장할 파일명
        limit: int - 제한할 주식 개수
        read_from_fs: bool - 파일 시스템에서 읽기 여부
        max_rows: int - 최대 보관할 행 수 (초과시 오래된 데이터 삭제)
        
        Returns:
        dict - 차트 데이터 (주식코드: DataFrame)
        """
        
        # 시장 감지
        market = self._detect_market_from_symbols(stock_code_list)
        print(f"감지된 시장: {market}")
        
        # limit 적용
        if limit is not None:
            stock_code_list = stock_code_list[:limit]
        
        # 1. 기존 데이터 로드
        existing_data = {}
        last_dates = {}
        
        if read_from_fs and os.path.exists(file_name):
            try:
                existing_data = self.read_data_from_fs(file_name)
                print(f"✅ 기존 데이터를 로드했습니다. ({len(existing_data)}개 종목)")
                
                # 각 종목별 마지막 날짜 확인
                latest_date = None
                for symbol, df in existing_data.items():
                    if not df.empty:
                        last_date = df.index.max()
                        
                        # timezone 정보 정규화 (naive datetime으로 변환)
                        if last_date.tzinfo is not None:
                            last_date = last_date.tz_localize(None) if hasattr(last_date, 'tz_localize') else last_date.replace(tzinfo=None)
                        
                        last_dates[symbol] = last_date
                        if latest_date is None:
                            latest_date = last_date
                
                if latest_date:
                    print(f"  - 마지막 데이터 날짜: {latest_date.strftime('%Y-%m-%d')}")
                        
            except Exception as e:
                print(f"⚠️ 기존 데이터 로드 실패: {e}, 새로 시작합니다.")
                existing_data = {}
        
        # 2. 증분 데이터가 필요한지 확인
        if existing_data and self._is_data_fresh(file_name, market):
            print(f"✅ {market} 시장 기준 데이터가 최신입니다.")
            return existing_data
        
        # 3. 증분 데이터 가져오기 (배치 처리 방식)
        try:
            print(f"📈 {market} 시장 증분 데이터를 가져오는 중...")
            
            # 기존 파일 백업
            if os.path.exists(file_name):
                backup_name = file_name.replace('.pkl', '_backup.pkl')
                shutil.copy2(file_name, backup_name)
                print(f"기존 데이터를 백업했습니다: {backup_name}")
            
            updated_data = {}
            total_symbols = len(stock_code_list)
            
            print(f"📊 총 {total_symbols}개 종목 처리 중...")
            
            # 4-1. 증분 데이터가 필요한 심볼들과 전체 데이터가 필요한 심볼들 분리
            incremental_symbols = []
            full_data_symbols = []
            incremental_start_dates = {}
            
            for symbol in stock_code_list:
                if symbol in existing_data and symbol in last_dates:
                    # 증분 데이터가 필요한 경우
                    last_date = last_dates[symbol]
                    
                    # timezone 정보 정규화
                    if last_date.tzinfo is not None:
                        # timezone-aware이면 naive로 변환
                        last_date = last_date.tz_localize(None) if hasattr(last_date, 'tz_localize') else last_date.replace(tzinfo=None)
                    
                    start_date = (last_date + pd.Timedelta(days=1)).strftime('%Y-%m-%d')
                    incremental_symbols.append(symbol)
                    incremental_start_dates[symbol] = start_date
                else:
                    # 전체 데이터가 필요한 경우
                    full_data_symbols.append(symbol)
            
            print(f"  - 증분 데이터 필요: {len(incremental_symbols)}개 종목")
            print(f"  - 전체 데이터 필요: {len(full_data_symbols)}개 종목")
            
            # 4-2. 전체 데이터가 필요한 심볼들 일괄 처리
            if full_data_symbols:
                print(f"🔄 전체 데이터 일괄 요청 중... ({len(full_data_symbols)}개 종목)")
                new_full_data = self.request_chart(full_data_symbols, period=period, interval=interval)
                
                print(f"  📊 요청 결과: {list(new_full_data.keys()) if new_full_data else 'None'}")
                
                for symbol in full_data_symbols:
                    if new_full_data and symbol in new_full_data and not new_full_data[symbol].empty:
                        df = new_full_data[symbol]
                        
                        # timezone 정보 정규화
                        if df.index.tzinfo is not None:
                            df.index = df.index.tz_localize(None)
                        
                        # 최대 행 수 제한
                        if max_rows and len(df) > max_rows:
                            df = df.tail(max_rows)
                        updated_data[symbol] = df
                    elif symbol in existing_data:
                        # 새 데이터를 못 가져왔지만 기존 데이터가 있으면 유지
                        updated_data[symbol] = existing_data[symbol]
            
            # 4-3. 증분 데이터가 필요한 심볼들 처리 (날짜별로 그룹화)
            if incremental_symbols:
                print(f"📈 증분 데이터 처리 중... ({len(incremental_symbols)}개 종목)")
                
                # 시작 날짜별로 그룹화
                date_groups = {}
                for symbol in incremental_symbols:
                    start_date = incremental_start_dates[symbol]
                    if start_date not in date_groups:
                        date_groups[start_date] = []
                    date_groups[start_date].append(symbol)
                
                # 각 날짜 그룹별로 일괄 처리
                for start_date, symbols_group in date_groups.items():
                    print(f"  📅 {start_date} 이후 데이터 요청: {len(symbols_group)}개 종목")
                    
                    # 같은 시작 날짜를 가진 심볼들 일괄 처리
                    new_incremental_data = self.request_chart(
                        symbols_group, 
                        interval=interval,
                        start_date=start_date
                    )
                    
                    # 기존 데이터와 병합
                    for symbol in symbols_group:
                        if new_incremental_data and symbol in new_incremental_data and not new_incremental_data[symbol].empty:
                            # timezone 정보 정규화
                            existing_df = existing_data[symbol].copy()
                            new_df = new_incremental_data[symbol].copy()
                            
                            # 기존 데이터의 index timezone 처리
                            if existing_df.index.tzinfo is not None:
                                existing_df.index = existing_df.index.tz_localize(None)
                            
                            # 새 데이터의 index timezone 처리
                            if new_df.index.tzinfo is not None:
                                new_df.index = new_df.index.tz_localize(None)
                            
                            # 기존 데이터와 새 데이터 병합
                            combined_df = pd.concat([existing_df, new_df])
                            
                            # 중복 제거 (인덱스 기준)
                            combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
                            combined_df = combined_df.sort_index()
                            
                            # 최대 행 수 제한
                            if max_rows and len(combined_df) > max_rows:
                                combined_df = combined_df.tail(max_rows)
                            
                            updated_data[symbol] = combined_df
                        else:
                            # 새 데이터가 없으면 기존 데이터 유지
                            updated_data[symbol] = existing_data[symbol]
            
            # 4-4. 업데이트된 데이터 저장
            if updated_data:
                self.write_data_to_fs(updated_data, file_name)
                print(f"✅ {market} 시장 증분 데이터를 성공적으로 저장했습니다. ({len(updated_data)}개 종목)")
                
                # 통계 출력
                total_new_symbols = len(full_data_symbols)
                total_updated_symbols = len([s for s in incremental_symbols if s in updated_data])
                print(f"  - 신규 데이터: {total_new_symbols}개 종목")
                print(f"  - 업데이트: {total_updated_symbols}개 종목")
            
            return updated_data
        
        except Exception as e:
            print(f"❌ 증분 데이터 업데이트 실패: {e}")
            # 기존 데이터라도 반환
            return existing_data if existing_data else None

    def get_smart_chart_data(self, stock_code_list, period, interval, file_name, limit=None, read_from_fs=True):
        """
        기존 함수 호환성을 위한 래퍼 함수 - 증분 업데이트로 리다이렉트
        """
        # 기본적으로 5년치 데이터 (약 1250일) 유지
        max_rows = 1500 if interval == '1d' else None
        
        return self.get_incremental_chart_data(
            stock_code_list=stock_code_list,
            period=period, 
            interval=interval,
            file_name=file_name,
            limit=limit,
            read_from_fs=read_from_fs,
            max_rows=max_rows
        )