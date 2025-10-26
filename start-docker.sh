#!/bin/bash

echo "🐳 Fast TrendStock - Docker Compose 시작"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 기존 로컬 서버가 실행 중이면 중지
if [ -f backend.pid ]; then
    echo "⚠️  로컬 서버가 실행 중입니다. 중지합니다..."
    ./stop-backend.sh
    sleep 2
fi

# --build 플래그 확인 (첫 인자로 --build 또는 -b를 받으면 재빌드)
if [ "$1" = "--build" ] || [ "$1" = "-b" ]; then
    echo "📦 Docker 이미지 재빌드 및 컨테이너 시작..."
    docker-compose up --build -d
else
    echo "🚀 Docker 컨테이너 시작 (기존 이미지 사용)..."
    echo "   💡 이미지를 재빌드하려면: ./start-docker.sh --build"
    docker-compose up -d
fi

# 결과 확인
if [ $? -eq 0 ]; then
    echo ""
    echo "✅ 서버가 성공적으로 시작되었습니다!"
    echo ""
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo "🌐 접속 정보:"
    echo "   - 웹 UI:  http://localhost:8000"
    echo "   - API:    http://localhost:8000/api/v1/docs"
    echo ""
    echo "📊 상태 확인:"
    echo "   $ docker-compose ps"
    echo ""
    echo "📝 로그 보기:"
    echo "   $ docker-compose logs -f"
    echo ""
    echo "⏹️  중지하기:"
    echo "   $ docker-compose down"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
    echo ""
    
    # 5초 후 헬스체크
    echo "⏳ 서버 준비 중... (5초 대기)"
    sleep 5
    
    echo ""
    echo "🔍 헬스체크 중..."
    if curl -s http://localhost:8000/api/v1/health > /dev/null; then
        echo "✅ 서버가 정상적으로 응답하고 있습니다!"
    else
        echo "⚠️  서버가 아직 준비되지 않았습니다. 로그를 확인하세요:"
        echo "   $ docker-compose logs -f"
    fi
else
    echo ""
    echo "❌ 서버 시작에 실패했습니다."
    echo "   $ docker-compose logs"
    echo "   명령어로 로그를 확인하세요."
    exit 1
fi
