from . import Q_Indicator
from . import T_Indicator
from logger import setup_logger

class Indicator:
    def __init__(self, chart):
        self.logger = setup_logger(self.__class__.__name__)
        self.logger.setLevel("INFO")
        self.chart = chart
    
    @classmethod
    def create_indicator(self, type):
        if type == "quantative":
            pass # TODO: Implement quantitative indicators
        elif type == "technical":
            return T_Indicator()