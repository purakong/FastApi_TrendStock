from .constant import YEAR_21,YEAR_22,YEAR_23,YEAR_24
from .constant import Q1_25, Q4_24, Q3_24, Q2_24, Q1_24, Q4_23, YoY
from logger import setup_logger

class Q_Indicator:
    def __init__(self):
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")
        
    def consecutive_surplus_filter(self, annual_financial_dict) ->dict:
        results = {
            "black_company_2024": [],
            "black_company_2023": [],
            "consecutive_black_company_23_24": [],
            "switch_to_black_company_23_24": [],
            "doesn't_have_financial_company" : []
        }

        for stock_id, financial_data in annual_financial_dict.items():
            try:
                net_23 = financial_data.loc['Net Income'].iloc[YEAR_23]
                net_24 = financial_data.loc['Net Income'].iloc[YEAR_24]

                if net_24 > 0:
                    results["black_company_2024"].append(stock_id)
                if net_23 > 0:
                    results["black_company_2023"].append(stock_id)
                if net_23 > 0 and net_24 > 0:
                    results["consecutive_black_company_23_24"].append(stock_id)
                if net_23 < 0 and net_24 > 0:
                    results["switch_to_black_company_23_24"].append(stock_id)
            except Exception as e:
                results["doesn't_have_financial_company"] = stock_id
        
        return results

    def net_income_quarter_YoY_growth_rate(self, quarter_financial_dict, sort_by_growth=None) -> dict:
        """
        각 종목별로 분기별 순이익의 전년 동기 대비 성장률(%)을 계산합니다.
        결과 예시: { 'stock_id': { 'Q1': 성장률, 'Q2': 성장률, ... }, ... }
        """
        results = {}
        for stock_id, financial_data in quarter_financial_dict.items():
            try:
                net_income_series = financial_data.loc['Net Income']
                if net_income_series.iloc[0] < 0: continue # 순이익이 음수인 경우 건너
                
                this_income = net_income_series.iloc[0]
                last_income = net_income_series.iloc[YoY]
                if not last_income == 0: 
                    growth = (this_income - last_income) / abs(last_income) * 100
                    results[stock_id] = growth
            except Exception as e:
                self.logger.debug(f"Error processing {stock_id}: {e}")
        
        if sort_by_growth:
            results = dict(sorted(results.items(), key=lambda item: item[1], reverse=True))
        return results

    def net_income_annual_YoY_growth_rate(self):
        pass