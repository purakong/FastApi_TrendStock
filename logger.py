"""
Simple logger setup utility
"""
import logging
import sys


def setup_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    로거를 설정하고 반환합니다.
    
    Parameters:
    name: str - 로거 이름
    level: str - 로그 레벨 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
    logging.Logger - 설정된 로거 객체
    """
    logger = logging.getLogger(name)
    
    # 이미 핸들러가 있으면 새로 추가하지 않음
    if logger.handlers:
        return logger
    
    # 로그 레벨 설정
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    
    # 콘솔 핸들러 추가
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    
    # 포맷 설정
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    logger.addHandler(console_handler)
    
    return logger
