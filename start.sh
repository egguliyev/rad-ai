#!/bin/bash
echo "========================================"
echo "       Starting Rad AI v0.1"
echo "========================================"

# Activate virtual environment
source ~/RadAI/venv/bin/activate

# Start backend in background
echo "Starting backend server..."
cd ~/RadAI/backend
uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Wait for backend
sleep 3

# Start frontend in background
echo "Starting frontend server..."
cd ~/RadAI/frontend
python3 -m http.server 3000 &
FRONTEND_PID=$!

echo ""
echo "========================================"
echo "Rad AI is running!"
echo "  → Frontend: http://localhost:3000"
echo "  → Backend:  http://localhost:8000"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop all servers"

# Wait for interrupt
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo 'Servers stopped.'; exit" INT
wait
