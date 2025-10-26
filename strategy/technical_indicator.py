from logger import setup_logger
import pandas as pd
import numpy as np
from scipy import stats

class T_Indicator:
    def __init__(self,):
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")


    def add_vwma(self, df, periods=[50, 150, 200], price_column='Close'):
        """
        여러 기간의 VWMA를 한번에 계산해서 추가합니다.
        
        Parameters:
        df: pandas.DataFrame - YFinance에서 가져온 주식 데이터
        periods: list - VWMA 계산 기간들의 리스트
        price_column: str - 가격 컬럼명 (Open, High, Low, Close)
        
        Returns:
        pandas.DataFrame - 여러 VWMA가 추가된 데이터프레임
        """
        if df is None:
            self.logger.warning("DataFrame is None")
            return df

        result_df = df.copy()
        
        for period in periods:
            vwma_values = []
            
            for i in range(len(df)):
                if i < period - 1:
                    vwma_values.append(np.nan)
                else:
                    start_idx = i - period + 1
                    end_idx = i + 1
                    
                    period_prices = df[price_column].iloc[start_idx:end_idx]
                    period_volumes = df['Volume'].iloc[start_idx:end_idx]
                    
                    weighted_price_sum = (period_prices * period_volumes).sum()
                    volume_sum = period_volumes.sum()
                    
                    if volume_sum == 0:
                        vwma_value = np.nan
                    else:
                        vwma_value = weighted_price_sum / volume_sum
                    
                    vwma_values.append(vwma_value)
            
            result_df[f'VWMA_{period}'] = vwma_values
        
        return result_df

    def add_sma(self, df, periods=[50, 150, 200], price_column='Close'):
        """
        여러 기간의 이동평균선(SMA)을 한번에 계산해서 추가합니다.
        
        Parameters:
        df: pandas.DataFrame - YFinance에서 가져온 주식 데이터
        periods: list - SMA 계산 기간들의 리스트
        price_column: str - 가격 컬럼명 (Open, High, Low, Close)
        
        Returns:
        pandas.DataFrame - 여러 SMA가 추가된 데이터프레임
        """
        if df is None:
            self.logger.warning("DataFrame is None")
            return df

        result_df = df.copy()
        
        for period in periods:
            # pandas의 rolling().mean()을 사용하여 이동평균 계산
            sma_values = df[price_column].rolling(window=period, min_periods=1).mean()
            result_df[f'SMA_{period}'] = sma_values
        
        return result_df
    
    def add_supertrend(self, df, period=14, multiplier=3.0):
        """
        SuperTrend 지표를 계산해서 추가합니다.
        
        Parameters:
        df: pandas.DataFrame - OHLCV 데이터
        period: int - ATR 계산 기간
        multiplier: float - ATR 배수
        
        Returns:
        pandas.DataFrame - SuperTrend가 추가된 데이터프레임
        """
        if df is None:
            self.logger.warning("DataFrame is None or empty")
            return df

        result_df = df.copy()
        result_df = result_df.dropna(subset=['High', 'Low', 'Close'])
        
        # True Range 계산
        high_low = result_df['High'] - result_df['Low']
        high_close = np.abs(result_df['High'] - result_df['Close'].shift(1))
        low_close = np.abs(result_df['Low'] - result_df['Close'].shift(1))
        
        true_range = np.maximum(high_low, np.maximum(high_close, low_close))
        
        # ATR 계산 (Simple Moving Average)
        true_range.iloc[0] = high_low.iloc[0]
        atr = true_range.rolling(window=period, min_periods=1).mean()
        
        # HL2 (중간값) 계산
        hl2 = (result_df['High'] + result_df['Low']) / 2
        
        # Upper and Lower Bands 계산
        upper_band = hl2 + (multiplier * atr)
        lower_band = hl2 - (multiplier * atr)
        
        upper_band = upper_band.dropna()
        lower_band = lower_band.dropna()
        
        # SuperTrend 계산
        supertrend = pd.Series(index=result_df.index, dtype=float)
        direction = pd.Series(index=result_df.index, dtype=int)
        
        for i in range(len(result_df)):
            if i == 0:
                supertrend.iloc[i] = lower_band.iloc[i]
                direction.iloc[i] = 1
            else:
                # Upper Band 조정
                if upper_band.iloc[i] < upper_band.iloc[i-1] or result_df['Close'].iloc[i-1] > upper_band.iloc[i-1]:
                    upper_band.iloc[i] = upper_band.iloc[i]
                else:
                    upper_band.iloc[i] = upper_band.iloc[i-1]
                
                # Lower Band 조정
                if lower_band.iloc[i] > lower_band.iloc[i-1] or result_df['Close'].iloc[i-1] < lower_band.iloc[i-1]:
                    lower_band.iloc[i] = lower_band.iloc[i]
                else:
                    lower_band.iloc[i] = lower_band.iloc[i-1]
                
                # SuperTrend 방향 결정
                if supertrend.iloc[i-1] == upper_band.iloc[i-1] and result_df['Close'].iloc[i] <= upper_band.iloc[i]:
                    supertrend.iloc[i] = upper_band.iloc[i]
                    direction.iloc[i] = -1
                elif supertrend.iloc[i-1] == upper_band.iloc[i-1] and result_df['Close'].iloc[i] > upper_band.iloc[i]:
                    supertrend.iloc[i] = lower_band.iloc[i]
                    direction.iloc[i] = 1
                elif supertrend.iloc[i-1] == lower_band.iloc[i-1] and result_df['Close'].iloc[i] >= lower_band.iloc[i]:
                    supertrend.iloc[i] = lower_band.iloc[i]
                    direction.iloc[i] = 1
                elif supertrend.iloc[i-1] == lower_band.iloc[i-1] and result_df['Close'].iloc[i] < lower_band.iloc[i]:
                    supertrend.iloc[i] = upper_band.iloc[i]
                    direction.iloc[i] = -1
                else:
                    supertrend.iloc[i] = supertrend.iloc[i-1]
                    direction.iloc[i] = direction.iloc[i-1]
        
        result_df['ATR'] = atr
        result_df['SuperTrend'] = supertrend
        result_df['SuperTrend_Direction'] = direction
        result_df['SuperTrend_Upper'] = upper_band
        result_df['SuperTrend_Lower'] = lower_band
        
        # 방향 전환 신호 추가
        direction_change = direction.diff()  # 방향이 바뀌면 2 또는 -2
        
        # 매수/매도 신호 생성
        buy_signal = (direction_change == 2)  # -1에서 1로 변경 (상승 전환)
        sell_signal = (direction_change == -2)  # 1에서 -1로 변경 (하락 전환)
        
        result_df['SuperTrend_Buy_Signal'] = buy_signal
        result_df['SuperTrend_Sell_Signal'] = sell_signal
        result_df['SuperTrend_Direction_Change'] = direction_change
        
        # 연속 상승/하락 일수 계산
        trend_duration = pd.Series(0, index=result_df.index)
        current_trend_days = 0
        current_direction = np.nan
        
        for i in range(len(direction)):
            if pd.isna(direction.iloc[i]):
                trend_duration.iloc[i] = 0
            elif pd.isna(current_direction) or direction.iloc[i] != current_direction:
                current_direction = direction.iloc[i]
                current_trend_days = 1
                trend_duration.iloc[i] = current_trend_days
            else:
                current_trend_days += 1
                trend_duration.iloc[i] = current_trend_days
        
        result_df['SuperTrend_Duration'] = trend_duration
        
        return result_df

    def add_squeeze_momentum(self, df, bb_period=20, bb_multiplier=2.0, kc_period=20, kc_multiplier=1.5):
        """
        Squeeze Momentum 지표를 계산해서 추가합니다.
        
        Parameters:
        df: pandas.DataFrame - OHLCV 데이터
        bb_period: int - 볼린저 밴드 기간
        bb_multiplier: float - 볼린저 밴드 표준편차 배수
        kc_period: int - 켈트너 채널 기간
        kc_multiplier: float - 켈트너 채널 ATR 배수
        
        Returns:
        pandas.DataFrame - Squeeze Momentum이 추가된 데이터프레임
        """
        result_df = df.copy()
        
        # 볼린저 밴드 계산
        bb_sma = result_df['Close'].rolling(window=bb_period).mean()
        bb_std = result_df['Close'].rolling(window=bb_period).std()
        bb_upper = bb_sma + (bb_std * bb_multiplier)
        bb_lower = bb_sma - (bb_std * bb_multiplier)
        
        # 켈트너 채널을 위한 ATR 계산
        high_low = result_df['High'] - result_df['Low']
        high_close = np.abs(result_df['High'] - result_df['Close'].shift(1))
        low_close = np.abs(result_df['Low'] - result_df['Close'].shift(1))
        
        true_range = np.maximum(high_low, np.maximum(high_close, low_close))
        atr = true_range.rolling(window=kc_period).mean()
        
        # 켈트너 채널 계산
        kc_middle = result_df['Close'].rolling(window=kc_period).mean()
        kc_upper = kc_middle + (atr * kc_multiplier)
        kc_lower = kc_middle - (atr * kc_multiplier)
        
        # Squeeze 상태 확인 (볼린저 밴드가 켈트너 채널 안에 있으면 Squeeze)
        squeeze = (bb_lower > kc_lower) & (bb_upper < kc_upper)
        
        # Momentum 계산
        hl2 = (result_df['High'] + result_df['Low']) / 2
        sma_hl2 = hl2.rolling(window=bb_period).mean()
        
        momentum_values = []
        for i in range(len(result_df)):
            if i < bb_period - 1:
                momentum_values.append(np.nan)
            else:
                # Linear regression을 통한 momentum 계산
                y_values = hl2.iloc[i-bb_period+1:i+1].values - sma_hl2.iloc[i]
                x_values = np.arange(bb_period)
                
                # 선형 회귀의 기울기 계산
                n = len(x_values)
                sum_x = np.sum(x_values)
                sum_y = np.sum(y_values)
                sum_xy = np.sum(x_values * y_values)
                sum_x2 = np.sum(x_values * x_values)
                
                slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x * sum_x)
                momentum_values.append(slope)
        
        result_df['BB_Upper'] = bb_upper
        result_df['BB_Lower'] = bb_lower
        result_df['KC_Upper'] = kc_upper
        result_df['KC_Lower'] = kc_lower
        result_df['Squeeze'] = squeeze
        result_df['Squeeze_Momentum'] = momentum_values
        
        return result_df
    
            
    def add_new_high(self, df, periods=[20, 60, 120], price_column='Close'):
        """
        특정 주기 동안의 신고가 여부를 판단하는 필터를 추가합니다.
        
        Parameters:
        df: pandas.DataFrame - OHLCV 데이터
        periods: list - 신고가 확인 기간들의 리스트 (일 단위)
        price_column: str - 비교할 가격 컬럼 ('High', 'Close' 등)
        
        Returns:
        pandas.DataFrame - 신고가 필터가 추가된 데이터프레임
        """
        result_df = df.copy()
        
        for period in periods:
            new_high_values = []
            rolling_max_values = []
            days_since_high_values = []
            
            for i in range(len(df)):
                if i < period - 1:
                    # 데이터가 충분하지 않은 경우
                    new_high_values.append(np.nan)
                    rolling_max_values.append(np.nan)
                    days_since_high_values.append(np.nan)
                else:
                    # 해당 기간의 최고가 계산 (현재 포함)
                    start_idx = i - period + 1
                    end_idx = i + 1
                    
                    period_highs = df[price_column].iloc[start_idx:end_idx]
                    rolling_max = period_highs.max()
                    current_price = df[price_column].iloc[i]
                    
                    # 신고가 여부 판단
                    is_new_high = (current_price == rolling_max)
                    
                    # 마지막 신고가 이후 경과 일수 계산
                    days_since_high = 0
                    for j in range(i, start_idx - 1, -1):
                        if df[price_column].iloc[j] == rolling_max:
                            break
                        days_since_high += 1
                    
                    new_high_values.append(is_new_high)
                    rolling_max_values.append(rolling_max)
                    days_since_high_values.append(days_since_high)
            
            # 결과를 데이터프레임에 추가
            result_df[f'NewHigh_{period}D'] = new_high_values
            result_df[f'RollingMax_{period}D'] = rolling_max_values
            result_df[f'DaysSinceHigh_{period}D'] = days_since_high_values
            
            # 신고가 대비 현재 가격 비율 (%)
            price_ratio = ((df[price_column] / result_df[f'RollingMax_{period}D']) * 100).round(2)
            result_df[f'HighRatio_{period}D'] = price_ratio
        
        return result_df
    
    def calculate_prs(self, stock_data, market_data, quarters=[1, 2, 3, 4], weights=[0.4, 0.2, 0.2, 0.2]):
        """
        TradingView 스타일의 Relative Strength를 계산합니다 (단순 차이 방식).
        
        계산식 (IBD 스타일로 수정):
        1. 각 분기별 성과 = ROC(Rate of Change) 계산
        2. 가중 평균 성과 = Σ(분기별성과 × 가중치)  
        3. RS = 주식성과 - 시장성과 (단순 차이)
        
        Parameters:
        stock_data: pandas.DataFrame - 개별 주식 데이터 (Close 컬럼 필요)
        market_data: pandas.DataFrame - 시장 지수 데이터 (Close 컬럼 필요)
        quarters: list - 분기 번호들 (1=최근분기, 2=2번째분기, ...)
        weights: list - 각 분기별 가중치 (합계 1.0)
        
        Returns:
        pandas.DataFrame - TradingView RS가 추가된 데이터프레임
        """
        if stock_data is None or market_data is None:
            self.logger.warning("Stock data or market data is None")
            return stock_data
        
        if len(quarters) != len(weights):
            self.logger.error("quarters와 weights 길이가 다릅니다")
            return stock_data
        
        result_df = stock_data.copy()
        
        # 날짜 인덱스 정렬
        if not isinstance(result_df.index, pd.DatetimeIndex):
            result_df.index = pd.to_datetime(result_df.index)
        if not isinstance(market_data.index, pd.DatetimeIndex):
            market_data.index = pd.to_datetime(market_data.index)
        
        # 공통 날짜만 사용
        common_dates = result_df.index.intersection(market_data.index)
        if len(common_dates) == 0:
            self.logger.error("주식 데이터와 시장 데이터에 공통 날짜가 없습니다")
            return stock_data
            
        stock_aligned = result_df.loc[common_dates].sort_index()
        market_aligned = market_data.loc[common_dates].sort_index()
        
        self.logger.info(f"TradingView RS 계산: {len(quarters)}개 분기")
        
        # 1년 = 252 거래일 (TradingView 기준)
        one_year = 252
        
        def quarter_performance(data, quarter_num):
            """분기별 성과 계산 (TradingView 방식)"""
            performances = []
            
            for i in range(len(data)):
                # 분기 기간 계산 (63일 = 1분기)
                days_back = quarter_num * (one_year // 4)  # n분기 전 (63, 126, 189, 252일)
                
                if i < days_back:
                    performances.append(np.nan)
                else:
                    # ROC 계산: (현재값 / 과거값 - 1) * 100
                    current_price = data['Close'].iloc[i]
                    past_price = data['Close'].iloc[i - days_back]
                    
                    # pandas Series나 scalar 값 처리
                    if hasattr(past_price, 'item'):  # pandas Series인 경우
                        past_price_val = past_price.item() if not pd.isna(past_price) else 0
                    else:
                        past_price_val = past_price if not pd.isna(past_price) else 0
                        
                    if hasattr(current_price, 'item'):  # pandas Series인 경우
                        current_price_val = current_price.item() if not pd.isna(current_price) else 0
                    else:
                        current_price_val = current_price if not pd.isna(current_price) else 0
                    
                    if past_price_val != 0 and current_price_val != 0:
                        roc = (current_price_val / past_price_val - 1) * 100
                    else:
                        roc = 0
                    
                    performances.append(roc)
            
            return performances
        
        # 각 분기별 성과 계산
        self.logger.debug("분기별 성과 계산 중...")
        stock_quarter_perfs = []
        market_quarter_perfs = []
        
        for quarter in quarters:
            stock_perf = quarter_performance(stock_aligned, quarter)
            market_perf = quarter_performance(market_aligned, quarter)
            stock_quarter_perfs.append(stock_perf)
            market_quarter_perfs.append(market_perf)
        
        # 가중 평균 계산
        stock_weighted_performance = []
        market_weighted_performance = []
        
        for i in range(len(stock_aligned)):
            # 주식 가중 평균
            if any(np.isnan(perf[i]) for perf in stock_quarter_perfs):
                stock_weighted_performance.append(np.nan)
            else:
                stock_weighted = sum(perf[i] * weight for perf, weight in zip(stock_quarter_perfs, weights))
                stock_weighted_performance.append(stock_weighted)
            
            # 시장 가중 평균
            if any(np.isnan(perf[i]) for perf in market_quarter_perfs):
                market_weighted_performance.append(np.nan)
            else:
                market_weighted = sum(perf[i] * weight for perf, weight in zip(market_quarter_perfs, weights))
                market_weighted_performance.append(market_weighted)
        
        # TradingView RS 계산: 단순 차이 방식 (주식성과 - 시장성과)
        tradingview_rs = []
        
        for i in range(len(stock_aligned)):
            if (np.isnan(stock_weighted_performance[i]) or 
                np.isnan(market_weighted_performance[i])):
                tradingview_rs.append(np.nan)
            else:
                stock_perf = stock_weighted_performance[i]
                market_perf = market_weighted_performance[i]
                
                # 단순 차이 계산: 주식성과 - 시장성과
                rs_value = stock_perf - market_perf
                tradingview_rs.append(rs_value)
                
                # 첫 번째 유효값 디버그 로그
                if i == next((j for j, x in enumerate(tradingview_rs) if not np.isnan(x)), None):
                    self.logger.debug(f"TradingView RS 예시 계산 (단순 차이):")
                    self.logger.debug(f"  주식 가중평균: {stock_perf:.2f}%")
                    self.logger.debug(f"  시장 가중평균: {market_perf:.2f}%")
                    self.logger.debug(f"  RS = {stock_perf:.2f} - {market_perf:.2f} = {rs_value:.2f}%")
        
        # 결과를 원본 데이터프레임에 맞춰 정렬
        rs_series = pd.Series(tradingview_rs, index=common_dates)
        result_df['TradingView_RS'] = rs_series.reindex(result_df.index)
        
        # 개별 분기 성과도 저장 (디버깅용)
        for i, quarter in enumerate(quarters):
            stock_perf_series = pd.Series(stock_quarter_perfs[i], index=common_dates)
            market_perf_series = pd.Series(market_quarter_perfs[i], index=common_dates)
            result_df[f'Stock_Q{quarter}_Perf'] = stock_perf_series.reindex(result_df.index)
            result_df[f'Market_Q{quarter}_Perf'] = market_perf_series.reindex(result_df.index)
        
        # 가중 평균 성과도 저장
        stock_weighted_series = pd.Series(stock_weighted_performance, index=common_dates)
        market_weighted_series = pd.Series(market_weighted_performance, index=common_dates)
        result_df['Stock_Weighted_Perf'] = stock_weighted_series.reindex(result_df.index)
        result_df['Market_Weighted_Perf'] = market_weighted_series.reindex(result_df.index)
        
        self.logger.info("TradingView RS 계산 완료")
        return result_df