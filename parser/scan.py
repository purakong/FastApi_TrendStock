from itertools import zip_longest
import investpy
import pandas

class Scanner:
    def __init__(self):
        self.symbols = dict()
        
    def _add_country_stock(self, country: str, suffix: str = '') -> pandas.DataFrame:
        df = investpy.stocks.get_stocks(country=country)
        df['symbol'] = df['symbol'] + suffix
        self.symbols.update(zip_longest(df['full_name'], df['symbol']))
        return df
        
    def clear_updated_symbol(self):
        self.symbols = dict()
        
    def get_usa_stocks_list(self, with_suffix: bool = False) -> list:
        """
        미국 주식 리스트를 반환합니다.
        
        Args:
            with_suffix (bool): True일 경우 접미사 없이, False일 경우 기본 형태로 반환
        
        Returns:
            list: 주식 심볼 리스트
        """
        suffix = '' if not with_suffix else ''
        df = self._add_country_stock('united states', suffix)
        return df['symbol'].to_list()
        
    def get_kor_stocks_list(self, with_suffix: bool = True) -> list:
        """
        한국 주식 리스트를 반환합니다.
        
        Args:
            with_suffix (bool): True일 경우 '.KS' 접미사 추가, False일 경우 접미사 없이 반환
        
        Returns:
            list: 주식 심볼 리스트
        """
        suffix = '.KS' if with_suffix else ''
        df = self._add_country_stock('south korea', suffix)
        return df['symbol'].to_list()
        
    def get_ger_stocks_list(self, with_suffix: bool = True) -> list:
        """
        독일 주식 리스트를 반환합니다.
        
        Args:
            with_suffix (bool): True일 경우 '.F' 접미사 추가, False일 경우 접미사 없이 반환
        
        Returns:
            list: 주식 심볼 리스트
        """
        suffix = '.F' if with_suffix else ''
        df = self._add_country_stock('germany', suffix)
        return df['symbol'].to_list()
        
    def get_jap_stocks_list(self, with_suffix: bool = True) -> list:
        """
        일본 주식 리스트를 반환합니다.
        
        Args:
            with_suffix (bool): True일 경우 '.T' 접미사 추가, False일 경우 접미사 없이 반환
        
        Returns:
            list: 주식 심볼 리스트
        """
        suffix = '.T' if with_suffix else ''
        df = self._add_country_stock('japan', suffix)
        return df['symbol'].to_list()
 
    def get_updated_symbol(self) -> list:
        return list(self.symbols.values())
    
    def get_updated_stock_name(self) -> list:
        return list(self.symbols.keys())
    
    def get_stocks_code_and_name(self) -> dict:
        return self.symbols