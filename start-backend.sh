#!/bin/bash

# Fast TrendStock - Backend 시작 스크립트

echo "🚀 Starting Fast TrendStock Backend..."

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found!"
    echo "Please run: uv sync"
    exit 1
fi

# Kill existing process if running
pkill -f "python.*backend.main" 2>/dev/null

# Start backend in background
nohup .venv/bin/python -m backend.main > /tmp/fast-trendstock-backend.log 2>&1 &

# Wait a moment for startup
sleep 2

# Check if process is running
if pgrep -f "python.*backend.main" > /dev/null; then
    echo "✅ Backend started successfully!"
    echo ""
    echo "🌐 Frontend: http://localhost:8000"
    echo "📡 API Docs: http://localhost:8000/api/v1/docs"
    echo "📝 Logs: /tmp/fast-trendstock-backend.log"
    echo ""
    echo "To stop: ./stop-backend.sh"
else
    echo "❌ Failed to start backend"
    echo "Check logs: tail -f /tmp/fast-trendstock-backend.log"
    exit 1
fi
