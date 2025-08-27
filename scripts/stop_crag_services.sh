#!/bin/bash
# Stop CRAG Services Script

echo "🛑 Stopping CRAG Services..."
echo "=================================="

# Check if PID file exists
if [ -f .crag_service_pids ]; then
    echo "📋 Stopping services by PID..."
    
    # Read PIDs and stop services
    while read -r pid; do
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            echo "🛑 Stopping service (PID: $pid)..."
            kill "$pid"
            
            # Wait for graceful shutdown
            sleep 2
            
            # Force kill if still running
            if kill -0 "$pid" 2>/dev/null; then
                echo "💀 Force killing service (PID: $pid)..."
                kill -9 "$pid"
            fi
        fi
    done < .crag_service_pids
    
    # Remove PID file
    rm -f .crag_service_pids
    echo "✅ PID file cleaned up"
fi

# Also try to stop by port (fallback)
echo "🔍 Checking for services by port..."

# Stop CRAG API (port 8001)
if lsof -ti:8001 > /dev/null 2>&1; then
    echo "🛑 Stopping CRAG API on port 8001..."
    lsof -ti:8001 | xargs kill -9
fi

# Stop Open WebUI (port 8081)
if lsof -ti:8081 > /dev/null 2>&1; then
    echo "🛑 Stopping Open WebUI on port 8081..."
    lsof -ti:8081 | xargs kill -9
fi

# Stop Phoenix (port 6007)
if lsof -ti:6007 > /dev/null 2>&1; then
    echo "🛑 Stopping Phoenix on port 6007..."
    lsof -ti:6007 | xargs kill -9
fi

# Stop RAGAS (port 8002)
if lsof -ti:8002 > /dev/null 2>&1; then
    echo "🛑 Stopping RAGAS on port 8002..."
    lsof -ti:8002 | xargs kill -9
fi

echo ""
echo "🎯 All CRAG services stopped!"
echo "=================================="
echo "💡 To restart services: ./start_crag_services.sh"
