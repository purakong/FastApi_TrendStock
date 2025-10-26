#!/bin/bash

echo "🛑 Fast TrendStock - Docker 컨테이너 중지"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Docker Compose로 중지
docker-compose down

if [ $? -eq 0 ]; then
    echo "✅ Docker 컨테이너가 중지되었습니다."
    echo ""
    echo "💡 Tip:"
    echo "   - 다시 시작: ./start-docker.sh"
    echo "   - 볼륨까지 삭제: docker-compose down -v"
else
    echo "❌ 컨테이너 중지에 실패했습니다."
    exit 1
fi
