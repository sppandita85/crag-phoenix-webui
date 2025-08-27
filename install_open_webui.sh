#!/bin/bash

# Install Open Web UI for CRAG Integration
echo "🚀 Installing Open Web UI for CRAG Integration..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Stop and remove existing container if it exists
echo "🔄 Stopping existing Open Web UI container..."
docker stop open-webui-crag 2>/dev/null || true
docker rm open-webui-crag 2>/dev/null || true

# Pull the latest Open Web UI image
echo "📥 Pulling Open Web UI Docker image..."
docker pull ghcr.io/open-webui/open-webui:main

# Run Open Web UI with CRAG configuration
echo "🚀 Starting Open Web UI with CRAG integration..."
docker run -d --name open-webui-crag \
  -p 3000:8080 \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  -e OPENAI_API_BASE=http://host.docker.internal:8002/v1 \
  -e OPENAI_API_KEY=crag-api-key-12345 \
  -e WEBUI_SECRET_KEY=crag-secret-key-12345 \
  -e DEFAULT_MODELS=crag-gpt-4,crag-gpt-3.5-turbo \
  ghcr.io/open-webui/open-webui:main

# Wait for container to start
echo "⏳ Waiting for Open Web UI to start..."
sleep 10

# Check if container is running
if docker ps | grep -q open-webui-crag; then
    echo "✅ Open Web UI is now running!"
    echo ""
    echo "🌐 Access Open Web UI at: http://localhost:3000"
    echo "🔌 CRAG API is at: http://localhost:8002/v1"
    echo "🔑 API Key: crag-api-key-12345"
    echo ""
    echo "📋 Next steps:"
    echo "1. Open http://localhost:3000 in your browser"
    echo "2. Go to Settings → Connections"
    echo "3. Add OpenAI connection with:"
    echo "   - Base URL: http://localhost:8002/v1"
    echo "   - API Key: crag-api-key-12345"
    echo "4. Select CRAG models for chat"
    echo ""
    echo "🔍 Test the integration by asking questions about your documents!"
else
    echo "❌ Failed to start Open Web UI. Check Docker logs:"
    docker logs open-webui-crag
    exit 1
fi
