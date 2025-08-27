# Open Web UI Setup Guide for CRAG System

## Current Status ✅
- **CRAG Web UI**: Running on http://localhost:8081
- **CRAG OpenAI API**: Running on http://localhost:8002/v1 (with Llama 3.2:latest)
- **Open Web UI**: Running on http://localhost:3000
- **Ollama**: Running with llama3.2:latest model

## 🚀 **NEW: Llama 3.2 Integration**
Your CRAG system now uses **Llama 3.2:latest** from Ollama for:
- ✅ **Intelligent responses** based on your documents
- ✅ **Better understanding** of context and questions
- ✅ **Professional formatting** of answers
- ✅ **Real AI reasoning** instead of template responses

## Step-by-Step Configuration

### 1. Access Open Web UI
Open your browser and go to: **http://localhost:3000**

### 2. Add CRAG Connection
1. Click **Settings** (gear icon) in the bottom left
2. Go to **Connections** tab
3. Click **Add Connection**
4. Select **OpenAI** from the dropdown
5. Configure the connection:
   - **Name**: CRAG System
   - **Base URL**: `http://localhost:8002/v1`
   - **API Key**: `crag-api-key-12345`
   - **Models**: Select `llama3.2:latest` (recommended) or `crag-gpt-4`
6. Click **Save**

### 3. Add CRAG Embedding Model
1. In **Settings** → **Embedding Models**
2. Click **Add Model**
3. Configure:
   - **Name**: CRAG Embeddings
   - **Model ID**: `llama3.2:latest`
   - **API Base**: `http://localhost:8002/v1`
   - **API Key**: `crag-api-key-12345`
4. Click **Save**

### 4. Test the Integration
1. Go back to **Chat** tab
2. Select **llama3.2:latest** as your model (recommended)
3. Ask a question like: "What are the key skills mentioned in the documents?"
4. You should get an intelligent, well-structured response based on your documents

## 🎯 **What You'll Notice Now**
- **Before**: Template responses with basic formatting
- **Now**: Intelligent, contextual answers that:
  - Understand your questions better
  - Provide structured, professional responses
  - Reference specific document sections
  - Give comprehensive analysis

## Troubleshooting

### If you get "No models available":
1. Check that the CRAG API is running: `curl http://localhost:8002/v1/models`
2. Verify the connection settings in Open Web UI
3. Restart Open Web UI if needed

### If responses are not relevant:
1. Check that your CRAG database has data: `curl http://localhost:8002/v1/chat/completions`
2. Verify the API is returning proper responses
3. Check the similarity scores in the API response

### If Open Web UI won't start:
1. Check if port 3000 is available
2. Verify all environment variables are set
3. Check the logs for error messages

### If Llama 3.2 is not responding:
1. Verify Ollama is running: `curl http://localhost:11434/api/tags`
2. Check if llama3.2:latest is available
3. Restart the CRAG API if needed

## Current Running Services
```bash
# Check status
jobs

# CRAG Web UI (PDF upload & management)
http://localhost:8081

# CRAG OpenAI API (AI responses with Llama 3.2)
http://localhost:8002/v1

# Open Web UI (Chat interface)
http://localhost:3000

# Ollama (Llama 3.2 model)
http://localhost:11434
```

## Test Commands
```bash
# Test CRAG API with Llama 3.2
curl -X POST http://localhost:8002/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "llama3.2:latest", "messages": [{"role": "user", "content": "What are the key skills?"}]}'

# Test Open Web UI
curl http://localhost:3000

# Test Ollama directly
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{"model": "llama3.2:latest", "prompt": "Hello", "stream": false}'
```

## Success Indicators
✅ Open Web UI loads at http://localhost:3000
✅ CRAG models appear in the model selector
✅ **llama3.2:latest** is available and working
✅ Chat responses are intelligent and well-structured
✅ Responses reference your actual PDF documents
✅ **No more template responses** - real AI reasoning!

## 🎉 **You're All Set!**
Your CRAG system now provides:
- **Real AI intelligence** with Llama 3.2
- **Context-aware responses** from your documents
- **Professional formatting** and structure
- **Better question understanding** and analysis
