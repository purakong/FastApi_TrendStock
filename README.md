# Fast TrendStock

주식 차트 분석 및 필터링 시스템 - FastAPI Backend + Vanilla JS Frontend

## 🎯 주요 기능

### 백엔드 (FastAPI)
- ✅ 국가별 주식 리스트 조회 (미국, 한국, 일본, 독일)
- ✅ 차트 데이터 로드 with 스마트 캐싱
- ✅ 기술적 지표 계산
  - VWMA (Volume Weighted Moving Average)
  - SMA (Simple Moving Average)  
  - SuperTrend
  - Squeeze Momentum
  - New High Detection
- ✅ 강력한 필터링 시스템
  - New High 필터 (20일 기준)
  - 52-Week High 근접 필터
  - Volume Spike 감지
  - VWMA/SMA 정배열 체크
- ✅ 워치리스트 관리
- ✅ 실시간 데이터 갱신

### 프론트엔드 (Vanilla JS)
- ✅ 반응형 웹 인터페이스
- ✅ Plotly.js 기반 인터랙티브 차트
- ✅ 실시간 지표 토글
- ✅ 필터 적용 및 관리
- ✅ 국가별 주식 검색

## 🚀 빠른 시작

### 방법 1: Docker Compose (가장 간단!)

```bash
# 시작
./start-docker.sh

# 브라우저에서 http://localhost:8000 접속

# 중지
./stop-docker.sh
```

**또는 직접 명령어:**
```bash
docker-compose up -d          # 백그라운드 시작
docker-compose logs -f        # 로그 보기
docker-compose down           # 중지
```

### 방법 2: 로컬 실행

```bash
# 1. 의존성 설치
uv sync

# 2. 서버 시작
./start-backend.sh

# 3. 브라우저에서 http://localhost:8000 접속
```

### 방법 3: 수동 실행

```bash
# UV 패키지 매니저 사용 (권장)
uv sync

# 또는 pip 사용
pip install -r requirements.txt
```

### 2. 서버 실행


```bash
# Python 직접 실행
python -m backend.main

# 또는 UV 사용
uv run python -m backend.main
```

## 🐳 Docker 상세 가이드

### Docker Compose 명령어

```bash
# 시작
docker-compose up -d              # 백그라운드 실행
docker-compose up                 # 포그라운드 (로그 보기)
docker-compose up --build -d      # 재빌드하면서 시작

# 관리
docker-compose ps                 # 상태 확인
docker-compose logs -f            # 실시간 로그
docker-compose logs -f app        # 특정 서비스 로그
docker-compose restart            # 재시작

# 중지
docker-compose stop               # 중지
docker-compose down               # 중지 + 컨테이너 삭제
docker-compose down -v            # 중지 + 볼륨까지 삭제

# 접속
docker-compose exec app bash     # 컨테이너 쉘 접속
```

### Docker vs 로컬 실행 비교

| 항목 | Docker | 로컬 실행 |
|------|--------|-----------|
| 환경 설정 | 자동 | 수동 필요 |
| Python 버전 | 격리됨 | 시스템 의존 |
| 의존성 관리 | 자동 | UV/pip 필요 |
| 시작 속도 | 느림 (첫 빌드) | 빠름 |
| 디버깅 | 복잡 | 간단 |
| 배포 | 간편 | 복잡 |

## 📡 API 엔드포인트

### 주식 데이터
- `GET /api/v1/list/{country}` - 국가별 주식 리스트
- `POST /api/v1/data/{country}/{symbol}` - 차트 데이터 + 지표
- `POST /api/v1/refresh/{country}` - 데이터 갱신

### 필터링
- `POST /api/v1/filter/{country}` - 필터 적용

### 워치리스트
- `GET /api/v1/watchlists` - 워치리스트 조회
- `POST /api/v1/watchlists` - 워치리스트 생성
- `POST /api/v1/watchlists/{name}/add` - 종목 추가

### API 문서
- Swagger UI: http://localhost:8000/api/v1/docs
- ReDoc: http://localhost:8000/api/v1/redoc

## 🏗️ 프로젝트 구조

```
Fast_TrendStock/
├── backend/                    # FastAPI 백엔드
│   ├── main.py                # 메인 애플리케이션
│   ├── config/                # 설정
│   ├── models/                # Pydantic 모델
│   ├── routes/                # API 라우트
│   └── services/              # 비즈니스 로직
├── frontend_new/              # Vanilla JS 프론트엔드
│   ├── index.html            # 메인 HTML
│   └── static/
│       ├── css/              # 스타일시트
│       └── js/               # JavaScript 모듈
├── parser/                    # 데이터 소스
│   ├── scan.py               # 주식 스캐너
│   ├── chart_yfinance_datasource.py
│   └── datasource_base.py    # 스마트 캐싱
├── strategy/                  # 전략 및 지표
│   ├── filter.py             # 필터 로직
│   ├── technical_indicator.py
│   └── quantitative_indicator.py
├── datas/                     # 캐시 데이터 저장
├── cache/                     # 워치리스트 등
├── pyproject.toml            # UV 프로젝트 설정
└── uv.lock                   # 의존성 잠금 파일
```

## 🔧 기술 스택

### 백엔드
- **FastAPI** - 고성능 Python 웹 프레임워크
- **Uvicorn** - ASGI 서버
- **Pydantic** - 데이터 검증
- **YFinance** - 주식 데이터
- **Pandas/NumPy** - 데이터 처리
- **investpy** - 국가별 주식 리스트

### 프론트엔드
- **Vanilla JavaScript** - 프레임워크 없는 순수 JS
- **Plotly.js** - 인터랙티브 차트
- **Modern CSS** - Flexbox, Grid
- **Fetch API** - REST API 통신

### 패키지 관리
- **UV** - 고속 Python 패키지 매니저

## 📊 사용 예시

### 1. 주식 검색 및 차트 보기
```
1. 국가 선택 (미국, 한국, 일본, 독일)
2. 검색창에서 종목 검색
3. 종목 클릭하여 차트 로드
4. 기간 선택 (1개월 ~ 5년)
5. 지표 활성화 (VWMA, SMA 등)
```

### 2. 필터 적용
```
1. 사이드바에서 필터 선택
   - New High (20일)
   - 52-Week High
   - Volume Spike
   - VWMA/SMA Sorted
2. "Apply Filters" 클릭
3. 필터 조건에 맞는 종목만 표시
```

### 3. API 직접 호출
```bash
# 주식 리스트 조회
curl http://localhost:8000/api/v1/list/usa

# 차트 데이터 + VWMA, SMA 지표
curl -X POST http://localhost:8000/api/v1/data/usa/AAPL \
  -H "Content-Type: application/json" \
  -d '{"show_vwma": true, "show_sma": true}'

# 필터 적용 (New High + Volume Spike)
curl -X POST http://localhost:8000/api/v1/filter/usa \
  -H "Content-Type: application/json" \
  -d '{
    "check_new_high": true,
    "new_high_period": 20,
    "check_volume_spike": true,
    "volume_multiplier": 2.0
  }'
```

## 🎨 주요 특징

### 스마트 캐싱 시스템
- 5년 데이터를 기본으로 캐싱
- 시장 개장 시간 기반 데이터 신선도 체크
- 증분 업데이트로 효율적인 데이터 갱신
- 국가별 독립적인 캐시 관리

### 기술적 지표
- **VWMA**: 거래량 가중 이동평균 (50, 150, 200일)
- **SMA**: 단순 이동평균 (50, 150, 200일)
- **SuperTrend**: 추세 추종 지표
- **Squeeze Momentum**: 변동성 기반 모멘텀
- **New High**: 신고가 감지

### 필터링 기능
- 20일 신고가 체크
- 52주 최고가 근접도 (기본 25% 이내)
- 거래량 급증 감지 (기본 1.5배)
- VWMA/SMA 정배열 체크

## 🐳 Docker 지원 (예정)

```bash
# Docker Compose로 실행
docker-compose up -d

# 또는 개별 컨테이너
docker build -t fast-trendstock .
docker run -p 8000:8000 fast-trendstock
```

## 📝 라이선스

MIT License

## 👨‍💻 개발자

Purakong - [GitHub](https://github.com/purakong/TrendStock)

## 🙏 감사의 말

- YFinance API
- Plotly.js
- FastAPI
- Astral UV

---

**Version**: 0.1.0  
**Last Updated**: 2025-10-26
