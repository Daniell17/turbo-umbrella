#!/bin/bash

# Football Tactical Analysis - Hybrid Python/NestJS Startup Script

echo "🚀 Starting Football Tactical Analysis System (Hybrid Architecture)"
echo "================================================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if a port is in use
check_port() {
    local port=$1
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null ; then
        echo -e "${YELLOW}⚠️  Port $port is already in use${NC}"
        return 1
    else
        echo -e "${GREEN}✅ Port $port is available${NC}"
        return 0
    fi
}

# Function to check if a service is running
check_service() {
    local service=$1
    local port=$2
    if curl -s http://localhost:$port/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ $service is running on port $port${NC}"
        return 0
    else
        echo -e "${RED}❌ $service is not running on port $port${NC}"
        return 1
    fi
}

# Function to start Redis
start_redis() {
    echo -e "${BLUE}🔄 Starting Redis...${NC}"
    
    if command -v redis-server >/dev/null 2>&1; then
        if ! pgrep -x "redis-server" > /dev/null; then
            redis-server --daemonize yes --port 6379
            sleep 2
            if check_service "Redis" 6379; then
                echo -e "${GREEN}✅ Redis started successfully${NC}"
            else
                echo -e "${RED}❌ Failed to start Redis${NC}"
                return 1
            fi
        else
            echo -e "${GREEN}✅ Redis is already running${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  Redis not found. Please install Redis or use Docker:${NC}"
        echo "   docker run -d -p 6379:6379 redis:alpine"
        return 1
    fi
}

# Function to start Python API
start_python_api() {
    echo -e "${BLUE}🐍 Starting Python API (FastAPI)...${NC}"
    
    if [ ! -d "venv" ]; then
        echo -e "${YELLOW}⚠️  Virtual environment not found. Creating one...${NC}"
        python3 -m venv venv
    fi
    
    source venv/bin/activate
    pip install -r requirements.txt
    
    if check_port 8000; then
        echo -e "${BLUE}🚀 Starting Python API on port 8000...${NC}"
        uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload &
        PYTHON_PID=$!
        
        # Wait for Python API to start
        sleep 5
        if check_service "Python API" 8000; then
            echo -e "${GREEN}✅ Python API started successfully (PID: $PYTHON_PID)${NC}"
        else
            echo -e "${RED}❌ Failed to start Python API${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}⚠️  Python API might already be running${NC}"
    fi
}

# Function to start NestJS Gateway
start_nestjs_gateway() {
    echo -e "${BLUE}🟢 Starting NestJS Gateway...${NC}"
    
    if [ ! -d "nestjs" ]; then
        echo -e "${RED}❌ NestJS directory not found${NC}"
        return 1
    fi
    
    cd nestjs
    
    if [ ! -d "node_modules" ]; then
        echo -e "${YELLOW}⚠️  Installing NestJS dependencies...${NC}"
        yarn install
    fi
    
    if check_port 3000; then
        echo -e "${BLUE}🚀 Starting NestJS Gateway on port 3000...${NC}"
        yarn start:dev &
        NESTJS_PID=$!
        
        # Wait for NestJS to start
        sleep 10
        if check_service "NestJS Gateway" 3000; then
            echo -e "${GREEN}✅ NestJS Gateway started successfully (PID: $NESTJS_PID)${NC}"
        else
            echo -e "${RED}❌ Failed to start NestJS Gateway${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}⚠️  NestJS Gateway might already be running${NC}"
    fi
    
    cd ..
}

# Function to display status
show_status() {
    echo -e "\n${BLUE}📊 System Status${NC}"
    echo "=================="
    
    check_service "Redis" 6379
    check_service "Python API" 8000
    check_service "NestJS Gateway" 3000
    
    echo -e "\n${GREEN}🌐 Access URLs:${NC}"
    echo "• Python API: http://localhost:8000"
    echo "• Python API Docs: http://localhost:8000/docs"
    echo "• NestJS Gateway: http://localhost:3000"
    echo "• NestJS API Docs: http://localhost:3000/api/docs"
    echo "• Health Check: http://localhost:3000/health"
    
    echo -e "\n${GREEN}🔧 Default Credentials:${NC}"
    echo "• Email: admin@football-analysis.com"
    echo "• Password: admin123"
}

# Function to cleanup on exit
cleanup() {
    echo -e "\n${YELLOW}🛑 Shutting down services...${NC}"
    
    if [ ! -z "$PYTHON_PID" ]; then
        kill $PYTHON_PID 2>/dev/null
        echo -e "${GREEN}✅ Python API stopped${NC}"
    fi
    
    if [ ! -z "$NESTJS_PID" ]; then
        kill $NESTJS_PID 2>/dev/null
        echo -e "${GREEN}✅ NestJS Gateway stopped${NC}"
    fi
    
    # Stop Redis if we started it
    if pgrep -x "redis-server" > /dev/null; then
        redis-cli shutdown
        echo -e "${GREEN}✅ Redis stopped${NC}"
    fi
    
    echo -e "${GREEN}👋 Goodbye!${NC}"
    exit 0
}

# Set up signal handlers
trap cleanup SIGINT SIGTERM

# Main execution
echo -e "${BLUE}🔍 Checking prerequisites...${NC}"

# Check if required commands exist
if ! command -v python3 >/dev/null 2>&1; then
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi

if ! command -v node >/dev/null 2>&1; then
    echo -e "${RED}❌ Node.js not found. Please install Node.js 18+${NC}"
    exit 1
fi

if ! command -v yarn >/dev/null 2>&1; then
    echo -e "${RED}❌ yarn not found. Please install yarn${NC}"
    exit 1
fi

echo -e "${GREEN}✅ All prerequisites found${NC}"

# Start services
start_redis || echo -e "${YELLOW}⚠️  Continuing without Redis...${NC}"
start_python_api || echo -e "${YELLOW}⚠️  Python API failed to start${NC}"
start_nestjs_gateway || echo -e "${YELLOW}⚠️  NestJS Gateway failed to start${NC}"

# Show final status
show_status

echo -e "\n${GREEN}🎉 Hybrid Football Analysis System is running!${NC}"
echo -e "${YELLOW}Press Ctrl+C to stop all services${NC}"

# Keep script running
while true; do
    sleep 1
done
