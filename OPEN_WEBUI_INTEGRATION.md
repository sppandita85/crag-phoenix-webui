# Open Web UI Integration with CRAG System

## Overview
This guide explains how to integrate Open Web UI with your CRAG (Contextual Retrieval Augmented Generation) system using the OpenAI-compatible API.

## Prerequisites
- CRAG system running with PostgreSQL database
- Python virtual environment activated
- Open Web UI installed

## Step 1: Start the CRAG OpenAI API

### Start the API server:
```bash
source venv/bin/activate
python start_openai_api.py
```

The API will be available at: **http://localhost:8002**

## Step 2: Install Open Web UI

### Option A: Using Docker (Recommended)
```bash
docker pull ghcr.io/open-webui/open-webui:main
docker run -d --name open-webui \
  -p 3000:8080 \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  -e OPENAI_API_BASE=http://host.docker.internal:8002/v1 \
  -e OPENAI_API_KEY=crag-api-key-12345 \
  ghcr.io/open-webui/open-webui:main
```

### Option B: Using Homebrew
```bash
brew install open-webui
```

## Step 3: Configure Open Web UI

### 3.1 Access Open Web UI
Open your browser and go to: **http://localhost:3000**

### 3.2 Add CRAG Models
1. Go to **Settings** → **Connections**
2. Click **Add Connection**
3. Select **OpenAI**
4. Configure:
   - **Name**: CRAG System
   - **Base URL**: http://localhost:8002/v1
   - **API Key**: crag-api-key-12345
   - **Models**: crag-gpt-4, crag-gpt-3.5-turbo

### 3.3 Add CRAG Embedding Model
1. Go to **Settings** → **Embedding Models**
2. Click **Add Model**
3. Configure:
   - **Name**: CRAG Embeddings
   - **Model ID**: crag-text-embedding-ada-002
   - **API Base**: http://localhost:8002/v1
   - **API Key**: crag-api-key-12345

## Step 4: Test the Integration

### 4.1 Start a Chat
1. Select **CRAG GPT-4** or **CRAG GPT-3.5 Turbo** as your model
2. Ask questions about your uploaded documents
3. The system will search through your CRAG database and provide context-aware answers

### 4.2 Example Questions
- "What are the key skills mentioned in the CV?"
- "Tell me about the experience section"
- "What projects are described in the documents?"

## Step 5: Upload Documents

### 5.1 Using CRAG Web UI
- Go to **http://localhost:8081** (CRAG Web UI)
- Upload PDF documents
- Documents are automatically processed and stored in the database

### 5.2 Using Open Web UI
- Open Web UI can also handle document uploads
- Documents are processed through the CRAG system
- Vector embeddings are stored in PostgreSQL

## Configuration Files

### OpenAI API Configuration
- **File**: `openai_compatible_api.py`
- **Port**: 8002
- **Models**: crag-gpt-4, crag-gpt-3.5-turbo
- **Embeddings**: crag-text-embedding-ada-002

### Open Web UI Configuration
- **File**: `open_webui_config.yaml`
- **Port**: 3000
- **API Base**: http://localhost:8000/v1
- **API Key**: crag-api-key-12345

## Troubleshooting

### Common Issues

#### 1. API Connection Failed
- Ensure CRAG API is running on port 8000
- Check firewall settings
- Verify API key matches

#### 2. No Models Available
- Restart Open Web UI after adding connections
- Check API base URL format
- Verify model IDs match exactly

#### 3. Embedding Errors
- Ensure embedding model is properly configured
- Check database connection
- Verify vector dimensions match

### Logs
- **CRAG API Logs**: Check terminal output
- **Open Web UI Logs**: Check browser console
- **Database Logs**: Check PostgreSQL logs

## Advanced Configuration

### Custom Models
You can modify `openai_compatible_api.py` to:
- Add new model types
- Customize response generation
- Implement streaming responses
- Add authentication

### Performance Tuning
- Adjust `top_k` parameter for search results
- Modify chunk sizes
- Optimize embedding generation
- Cache frequently accessed data

## Security Considerations

### API Security
- Change default API key
- Implement rate limiting
- Add authentication middleware
- Use HTTPS in production

### Database Security
- Restrict database access
- Use connection pooling
- Implement query logging
- Regular security updates

## Support

For issues or questions:
1. Check the logs for error messages
2. Verify all services are running
3. Test API endpoints directly
4. Check database connectivity

## Next Steps

1. **Enhance Response Generation**: Implement more sophisticated LLM responses
2. **Add Streaming**: Support real-time response streaming
3. **Multi-modal Support**: Handle images, tables, and other document types
4. **Advanced RAG**: Implement hybrid search and reranking
5. **Production Deployment**: Set up production-ready infrastructure
