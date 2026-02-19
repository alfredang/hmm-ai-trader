#!/bin/bash
# Start HMM AI Trader — API + Frontend
set -e

echo "🚀 Starting HMM AI Trader..."

# Start Flask API
cd "$(dirname "$0")"
echo "📡 Starting API server on :5000..."
python3 api_server.py &
API_PID=$!

# Start Frontend
echo "🎨 Starting frontend on :3000..."
cd frontend
npm run dev &
FE_PID=$!

trap "kill $API_PID $FE_PID 2>/dev/null; exit" INT TERM
echo ""
echo "✅ API:      http://localhost:5000"
echo "✅ Frontend: http://localhost:3000"
echo "   Press Ctrl+C to stop"
wait
