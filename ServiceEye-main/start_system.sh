#!/bin/bash

echo "=========================================="
echo "  SMART SERVICE SYSTEM - STARTUP"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if PostgreSQL is running
echo "Checking PostgreSQL..."
if ! docker ps | grep -q postgres; then
    echo -e "${YELLOW}Starting PostgreSQL...${NC}"
    docker run -d \
        --name smart_service_postgres \
        -e POSTGRES_PASSWORD=postgres \
        -e POSTGRES_DB=smart_service_db \
        -p 5432:5432 \
        postgres:15-alpine
    
    echo "Waiting for PostgreSQL to be ready..."
    sleep 5
fi
echo -e "${GREEN}✓ PostgreSQL running${NC}"

# Setup database
echo ""
echo "Setting up database..."
python scripts/setup_db.py
echo -e "${GREEN}✓ Database ready${NC}"

# Start API server
echo ""
echo "Starting API server..."
cd src
uvicorn api.main:app --host 0.0.0.0 --port 8086 &
API_PID=$!
cd ..
sleep 3
echo -e "${GREEN}✓ API server running (PID: $API_PID)${NC}"

# Start React frontend
echo ""
echo "Starting React dashboard..."
cd frontend
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi
npm start &
FRONTEND_PID=$!
cd ..
sleep 3
echo -e "${GREEN}✓ React dashboard running (PID: $FRONTEND_PID)${NC}"

# Start multi-camera system
echo ""
echo "Starting multi-camera system..."
python src/multi_camera_system.py &
CAMERA_PID=$!
sleep 2
echo -e "${GREEN}✓ Camera system running (PID: $CAMERA_PID)${NC}"

echo ""
echo "=========================================="
echo -e "${GREEN}  ALL SYSTEMS RUNNING!${NC}"
echo "=========================================="
echo ""
echo "📊 Dashboard:  http://localhost:3000"
echo "🔌 API:        http://localhost:8086"
echo "📖 API Docs:   http://localhost:8086/docs"
echo ""
echo "Press Ctrl+C to stop all services"
echo "=========================================="

# Wait for interrupt
trap "echo ''; echo 'Stopping all services...'; kill $API_PID $FRONTEND_PID $CAMERA_PID 2>/dev/null; docker stop smart_service_postgres 2>/dev/null; exit" INT

wait
