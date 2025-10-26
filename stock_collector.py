import sys
import os
import logging
import pwd
import grp
from datetime import datetime
from pathlib import Path

# 프로젝트 루트 경로 설정
project_root = "/home/purakong/workspace/TrendStock"

from parser.scan import Scanner
from parser.chart_yfinance_datasource import YFinanceDataSource

def setup_directory_permissions(dir_path):
    """디렉토리 생성 및 권한 설정"""
    # 디렉토리 생성 시 권한 777 (모든 사용자에게 읽기+쓰기+실행 권한)
    os.makedirs(dir_path, mode=0o777, exist_ok=True)
    
    try:
        # purakong 사용자의 UID와 GID 가져오기
        pwd_entry = pwd.getpwnam('purakong')
        grp_entry = grp.getgrnam('purakong')
        
        # 소유자와 그룹 변경
        os.chown(dir_path, pwd_entry.pw_uid, grp_entry.gr_gid)
        
        # 권한을 777로 명시적으로 설정 (읽기+쓰기+실행 모든 사용자)
        os.chmod(dir_path, 0o777)
        
    except (KeyError, OSError) as e:
        # 권한 변경에 실패해도 진행
        print(f"Warning: Could not change ownership/permissions of {dir_path}: {e}")

def setup_file_permissions(file_path):
    """파일 권한 설정"""
    try:
        # purakong 사용자의 UID와 GID 가져오기
        pwd_entry = pwd.getpwnam('purakong')
        grp_entry = grp.getgrnam('purakong')
        
        # 소유자와 그룹 변경
        os.chown(file_path, pwd_entry.pw_uid, grp_entry.gr_gid)
        
        # 파일 권한을 666으로 설정 (모든 사용자에게 읽기+쓰기 권한)
        os.chmod(file_path, 0o666)
        
    except (KeyError, OSError) as e:
        print(f"Warning: Could not change ownership/permissions of {file_path}: {e}")

def setup_logger():
    log_dir = f'{project_root}/logs'
    
    # 로그 디렉토리 생성 및 권한 설정
    setup_directory_permissions(log_dir)
    
    log_file_path = f'{log_dir}/stock_collector.log'
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file_path),
            logging.StreamHandler()
        ]
    )
    
    # 로그 파일이 생성된 후 권한 설정
    if os.path.exists(log_file_path):
        setup_file_permissions(log_file_path)
    
    return logging.getLogger(__name__)

def collect_stock_data():
    logger = setup_logger()
    scanner = Scanner()
    yf_source = YFinanceDataSource()
    filter_service = FilterService()
    
    # 데이터 저장 디렉토리 생성 및 권한 설정
    data_dir = f"{project_root}/datas"
    cache_dir = f"{project_root}/cache"
    filter_cache_dir = f"{project_root}/cache/filters"
    
    setup_directory_permissions(data_dir)
    setup_directory_permissions(cache_dir)
    setup_directory_permissions(filter_cache_dir)
    
    try:
        # 국가별 데이터 수집 설정 (한국, 미국만)
        countries = {
            'kor': scanner.get_kor_stocks_list,
            'usa': scanner.get_usa_stocks_list
        }
        
        # 기본 app_state 설정 (필터 테이블 생성용)
        app_state = {
            'ma_settings': {
                'ma_type': 'sma',
                'periods': [50, 150, 200]
            }
        }
        
        for country, get_stocks in countries.items():
            try:
                logger.info(f"Collecting {country.upper()} stock data...")
                stocks = get_stocks(with_suffix=True)
                
                # 1. 차트 데이터 수집 및 저장
                file_name = f"{project_root}/datas/{country}_5y_1d_chart_data.pkl"
                data = yf_source.get_smart_chart_data(
                    stocks,
                    period="5y",
                    interval="1d",
                    file_name=file_name,
                    limit=None,
                    read_from_fs=False  # 강제로 새로 수집
                )
                
                # 생성된 데이터 파일 권한 설정
                if os.path.exists(file_name):
                    setup_file_permissions(file_name)
                
                logger.info(f"Successfully collected {country.upper()} chart data")
                
                # 2. 필터 테이블 미리 계산 및 저장
                logger.info(f"Building filter table for {country.upper()}...")
                try:
                    # 필터 테이블이 최신이 아니면 새로 빌드
                    if not filter_service._is_filter_table_fresh(country):
                        logger.info(f"Rebuilding filter table for {country} (data changed or not exists)")
                        filter_service._build_filter_results_table(country, stocks, app_state)
                        logger.info(f"Filter table built and cached for {country.upper()}")
                        
                        # 생성된 필터 캐시 파일 권한 설정
                        filter_cache_file = f"{project_root}/cache/filters/filter_table_{country}.pkl"
                        if os.path.exists(filter_cache_file):
                            setup_file_permissions(filter_cache_file)
                            logger.info(f"Filter cache file permissions set for {country.upper()}")
                    else:
                        logger.info(f"Filter table for {country.upper()} is already up to date")
                        
                except Exception as e:
                    logger.error(f"Error building filter table for {country}: {str(e)}")
                    # 필터 테이블 빌드 실패해도 계속 진행
                    pass
                
            except Exception as e:
                logger.error(f"Error collecting {country} data: {str(e)}")
                continue
                
        logger.info("All data collection and filter table building completed")
        
    except Exception as e:
        logger.error(f"Fatal error in data collection: {str(e)}")
        raise

if __name__ == "__main__":
    collect_stock_data()