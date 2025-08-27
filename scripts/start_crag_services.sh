#!/bin/bash
# CRAG Services Startup Script
# All services run on different ports from traditional RAG

echo "🚀 Starting CRAG Services..."
echo "=================================="

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "❌ Ollama is not running. Please start Ollama first."
    exit 1
fi

# Check if PostgreSQL is running
if ! pg_isready -h localhost -p 5432 > /dev/null; then
    echo "❌ PostgreSQL is not running. Please start PostgreSQL first."
    exit 1
fi

# Check if required models are available
echo "🔍 Checking Ollama models..."
required_models=("llama3.2:latest" "qllama/bge-large-en-v1.5:latest" "qllama/bge-reranker-v2-m3:latest")
missing_models=()

for model in "${required_models[@]}"; do
    if ! curl -s http://localhost:11434/api/tags | grep -q "$model"; then
        missing_models+=("$model")
    fi
done

if [ ${#missing_models[@]} -ne 0 ]; then
    echo "⚠️  Missing models:"
    for model in "${missing_models[@]}"; do
        echo "   - $model"
    done
    echo "Please pull missing models first."
fi

# Create CRAG database if it doesn't exist
echo "🗄️  Setting up CRAG database..."
psql -h localhost -p 5432 -U sppandita85 -d postgres -c "CREATE DATABASE poc_crag;" 2>/dev/null || echo "Database poc_crag already exists or creation failed"

# Start services in background
echo "🌐 Starting CRAG services..."

# 1. Start CRAG API on port 8001
echo "🚀 Starting CRAG API on port 8001..."
python -m uvicorn api.crag_api:app --host 0.0.0.0 --port 8001 --reload > logs/crag_api.log 2>&1 &
CRAG_API_PID=$!
echo "✅ CRAG API started (PID: $CRAG_API_PID)"

# 2. Start Open WebUI on port 8081
echo "🌐 Starting Open WebUI on port 8081..."
open-webui serve --port 8081 --host 0.0.0.0 > logs/open_webui.log 2>&1 &
WEBUI_PID=$!
echo "✅ Open WebUI started (PID: $WEBUI_PID)"

# 3. Start Phoenix on port 6007
echo "📊 Starting Phoenix on port 6007..."
python -m phoenix.server.main --port 6007 > logs/phoenix.log 2>&1 &
PHOENIX_PID=$!
echo "✅ Phoenix started (PID: $PHOENIX_PID)"

# 4. Start RAGAS on port 8002
echo "📈 Starting RAGAS on port 8002..."
python -m ragas.server --port 8002 > logs/ragas.log 2>&1 &
RAGAS_PID=$!
echo "✅ RAGAS started (PID: $RAGAS_PID)"

# Wait for services to be ready
echo "⏳ Waiting for services to be ready..."
sleep 10

# Check service status
echo "🔍 Checking service status..."

# Check CRAG API
if curl -s http://localhost:8001/health > /dev/null; then
    echo "✅ CRAG API: http://localhost:8001"
else
    echo "❌ CRAG API: Not responding"
fi

# Check Open WebUI
if curl -s http://localhost:8081 > /dev/null; then
    echo "✅ Open WebUI: http://localhost:8081"
else
    echo "❌ Open WebUI: Not responding"
fi

# Check Phoenix
if curl -s http://localhost:6007 > /dev/null; then
    echo "✅ Phoenix: http://localhost:6007"
else
    echo "❌ Phoenix: Not responding"
fi

# Check RAGAS
if curl -s http://localhost:8002 > /dev/null; then
    echo "✅ RAGAS: http://localhost:8002"
else
    echo "❌ RAGAS: Not responding"
fi

# Save PIDs for later cleanup
echo "$CRAG_API_PID $WEBUI_PID $PHOENIX_PID $RAGAS_PID" > .crag_service_pids

echo ""
echo "🎉 All CRAG services started!"
echo "=================================="
echo "📊 Service URLs:"
echo "   CRAG API:     http://localhost:8001"
echo "   Open WebUI:   http://localhost:8081"
echo "   Phoenix:      http://localhost:6007"
echo "   RAGAS:        http://localhost:8002"
echo ""
echo "📝 Logs are available in the logs/ directory"
echo "🛑 To stop all services: ./stop_crag_services.sh"
echo ""
echo "💡 Next steps:"
echo "1. Copy PDF files to the inputs/ directory"
echo "2. Run: python main_crag.py"
echo "3. Test the system through Open WebUI"
