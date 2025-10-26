#!/bin/bash

# Fast TrendStock - Backend 중지 스크립트

echo "🛑 Stopping Fast TrendStock Backend..."

# Kill backend process
pkill -f "python.*backend.main"

# Wait a moment
sleep 1

# Check if stopped
if pgrep -f "python.*backend.main" > /dev/null; then
    echo "⚠️  Backend still running, forcing stop..."
    pkill -9 -f "python.*backend.main"
    sleep 1
fi

if pgrep -f "python.*backend.main" > /dev/null; then
    echo "❌ Failed to stop backend"
    exit 1
else
    echo "✅ Backend stopped successfully"
fi
