#!/bin/bash
# Artify AI Agent Platform - Full Stack Startup Script

echo "🚀 Artify AI Agent Platform - Full Stack Startup"
echo "================================================"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Check if Python backend dependencies are installed
echo -e "${BLUE}Checking Python dependencies...${NC}"
if ! python3 -c "import fastapi" 2>/dev/null; then
    echo -e "${YELLOW}Installing Python dependencies...${NC}"
    pip install -r requirements.txt
fi

# Check if Node.js is installed for frontend
if command -v node &> /dev/null; then
    echo -e "${BLUE}Node.js detected. Frontend can be built.${NC}"

    # Check if frontend dependencies are installed
    if [ ! -d "frontend/node_modules" ]; then
        echo -e "${YELLOW}Installing frontend dependencies...${NC}"
        cd frontend
        npm install
        cd ..
    fi

    # Build frontend
    echo -e "${YELLOW}Building frontend...${NC}"
    cd frontend
    npm run build
    cd ..

    echo -e "${GREEN}Frontend built successfully!${NC}"
else
    echo -e "${YELLOW}Node.js not found. Frontend will not be available.${NC}"
    echo "Install Node.js from https://nodejs.org to enable the UI"
fi

# Start the backend (which serves the frontend)
echo -e "${GREEN}Starting Artify AI Platform...${NC}"
echo -e "${BLUE}API: http://localhost:8000/api${NC}"
echo -e "${BLUE}UI:  http://localhost:8000${NC}"
echo ""
echo "Press Ctrl+C to stop"
python3 main.py --api --port 8000
