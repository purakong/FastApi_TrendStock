from logger import setup_logger
import pandas as pd
import numpy as np
class Filter:
    def __init__(self,):
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")
        
    def check_new_high(self, df, period, price_column='Close'):
        """
        최근 period 구간 내에서 현재가가 해당 구간의 최고가인지 판단합니다.
        (즉, 최근 period 봉 기준 신고가 여부)
        """
        if df is None or len(df) == 0:
            return False

        if period is None or period <= 0:
            return False

        if period > len(df):
            self.logger.warning(f"Period {period} is greater than the length of the DataFrame.")
            window_df = df
        else:
            window_df = df.tail(period)

        try:
            latest_price = window_df[price_column].iloc[-1]
            return bool(latest_price == window_df[price_column].max())
        except Exception as exc:
            self.logger.error(f"check_new_high error: {exc}")
            return False
        
    def check_vwma_sorted(self, df) -> bool:
        """
        VWMA가 정배열인지 확인
        """
        if df is None or len(df) == 0:
            return False
                
        try:
            result = (
                df['VWMA_50'].iloc[-1] > df['VWMA_150'].iloc[-1] > df['VWMA_200'].iloc[-1]
            )
            return bool(result)  # numpy.bool_을 Python bool로 변환
        except Exception:
            return False

    def check_sma_sorted(self, df) -> bool:
        """
        SMA가 정배열인지 확인
        """
        if df is None or len(df) == 0:
            return False
                
        try:
            result = (
                df['SMA_50'].iloc[-1] > df['SMA_150'].iloc[-1] > df['SMA_200'].iloc[-1]
            )
            return bool(result)  # numpy.bool_을 Python bool로 변환
        except Exception:
            return False

    def check_near_52week_high(self, df, threshold_percent=25):
        """52주 최고가 대비 지정된 퍼센트 이내에 있는지 확인"""
        try:
            if df is None or df.empty or len(df) < 2:
                return False
            
            # 현재 가격
            current_price = df['Close'].iloc[-1]
            
            # 52주(252거래일) 최고가 계산
            # 데이터가 252일보다 적으면 전체 기간의 최고가 사용
            if len(df) < 252:
                week_52_high = df['High'].max()
            else:
                week_52_high = df['High'].iloc[-252:].max()
            
            # 52주 최고가 대비 현재가의 비율 계산
            price_ratio = (current_price / week_52_high) * 100
            
            # 지정된 퍼센트 이내인지 확인 (예: 75% 이상이면 25% 이내)
            threshold_ratio = 100 - threshold_percent
            is_near_high = price_ratio >= threshold_ratio
            
            if is_near_high:
                self.logger.debug(f"52주 최고가 근처: 현재가 {current_price:.2f}, 52주 최고가 {week_52_high:.2f}, 비율 {price_ratio:.1f}%")
            
            return is_near_high
            
        except Exception as e:
            self.logger.error(f"52주 최고가 필터 계산 중 오류: {str(e)}")
            return False

    def check_volume_spike(self, df, multiplier=1.5, sma_period=20):
        """현재 거래량이 20일 SMA 대비 지정된 배수 이상인지 확인"""
        try:
            if df is None or df.empty or len(df) < sma_period + 1:
                return False
            
            # 현재 거래량 (가장 최근 날)
            current_volume = df['Volume'].iloc[-1]
            
            # 20일 거래량 SMA 계산 (현재일 제외한 이전 20일)
            if len(df) < sma_period + 1:
                # 데이터가 부족하면 전체 기간의 평균 사용 (현재일 제외)
                volume_sma = df['Volume'].iloc[:-1].mean()
            else:
                # 이전 20일의 거래량 평균
                volume_sma = df['Volume'].iloc[-(sma_period+1):-1].mean()
            
            # 거래량 배수 계산
            volume_ratio = current_volume / volume_sma if volume_sma > 0 else 0
            
            # 지정된 배수 이상인지 확인
            is_volume_spike = volume_ratio >= multiplier
            
            if is_volume_spike:
                self.logger.debug(f"거래량 급증: 현재 거래량 {current_volume:,.0f}, 20일 SMA {volume_sma:,.0f}, 배수 {volume_ratio:.1f}x")
            
            return is_volume_spike
            
        except Exception as e:
            self.logger.error(f"거래량 스파이크 필터 계산 중 오류: {str(e)}")
            return False

    def calculate_volume_ratio(self, df, sma_period=20):
        """현재 거래량의 20일 SMA 대비 배수 계산 (한 번만 계산)"""
        try:
            if df is None or df.empty or len(df) < sma_period + 1:
                return 0.0
            
            # 현재 거래량 (가장 최근 날)
            current_volume = df['Volume'].iloc[-1]
            
            # 20일 거래량 SMA 계산 (현재일 제외한 이전 20일)
            if len(df) < sma_period + 1:
                # 데이터가 부족하면 전체 기간의 평균 사용 (현재일 제외)
                volume_sma = df['Volume'].iloc[:-1].mean()
            else:
                # 이전 20일의 거래량 평균
                volume_sma = df['Volume'].iloc[-(sma_period+1):-1].mean()
            
            # 거래량 배수 계산
            volume_ratio = current_volume / volume_sma if volume_sma > 0 else 0.0
            
            return volume_ratio
            
        except Exception as e:
            self.logger.error(f"거래량 비율 계산 중 오류: {str(e)}")
            return 0.0        