# Open WebUI Configuration for NorthBay CRAG System

This directory contains the configuration files needed to run Open WebUI with your CRAG (Contextual RAG) system.

## 🚀 Quick Start

1. **Install Open WebUI**:
   ```bash
   pip install open-webui
   ```

2. **Run the configuration setup**:
   ```bash
   python open_webui_config.py
   ```

3. **Start the system**:
   ```bash
   ./start_crag_webui.sh
   ```

4. **Open your browser**:
   Navigate to `http://localhost:8080`

## 📁 Configuration Files Created

The setup script creates the following files:

- `~/.open-webui/config.json` - Main Open WebUI configuration
- `~/.open-webui/rag_prompts/crag_assistant.json` - CRAG prompt template
- `~/.open-webui/ollama_config.json` - Ollama model configuration
- `.env` - Environment variables
- `start_crag_webui.sh` - Startup script

## ⚙️ Configuration Details

### Models Configured

- **LLM**: `llama3.2` (3.2B parameters, Q4_K_M quantization)
- **Embeddings**: `qllama/bge-large-en-v1.5` (334.09M parameters, Q8_0 quantization)

### RAG Settings

- **Vector Store**: PostgreSQL with table `cv_embeddings`
- **Chunk Size**: 512 tokens
- **Chunk Overlap**: 50 tokens
- **Top-K**: 5 chunks retrieved
- **Features**: Multi-hop retrieval, query expansion, reranking

### Database Configuration

- **Host**: localhost
- **Port**: 5432
- **Database**: poc
- **User**: sppandita85
- **Password**: (empty for local development)

## 🔧 Manual Configuration

If you prefer to configure manually:

### 1. Environment Variables

Create a `.env` file with:
```bash
OPEN_WEBUI_NAME=NorthBay CRAG
OPEN_WEBUI_DEFAULT_MODELS=llama3.2
OPEN_WEBUI_DEFAULT_EMBEDDING_MODEL=qllama/bge-large-en-v1.5
OPEN_WEBUI_ENABLE_RAG=true
DB_HOST=localhost
DB_PORT=5432
DB_NAME=poc
DB_USER=sppandita85
OLLAMA_BASE_URL=http://localhost:11434
```

### 2. Open WebUI Configuration

Create `~/.open-webui/config.json`:
```json
{
  "webui_name": "NorthBay CRAG",
  "default_models": ["llama3.2"],
  "default_embedding_model": "qllama/bge-large-en-v1.5",
  "enable_rag": true,
  "rag_config": {
    "vector_store": "postgresql",
    "table_name": "cv_embeddings",
    "embedding_dimension": 1024,
    "chunk_size": 512,
    "chunk_overlap": 50,
    "top_k": 5,
    "reranking": true,
    "multi_hop": true,
    "query_expansion": true
  }
}
```

## 🐛 Troubleshooting

### Common Issues

1. **Open WebUI not starting**:
   - Check if Ollama is running: `curl http://localhost:11434/api/tags`
   - Check if PostgreSQL is running: `pg_isready -h localhost -p 5432`

2. **Models not found**:
   - Pull required models: `ollama pull llama3.2`
   - Pull embedding model: `ollama pull qllama/bge-large-en-v1.5`

3. **Database connection failed**:
   - Verify PostgreSQL is running
   - Check database credentials in `.env`
   - Ensure `cv_embeddings` table exists

4. **RAG not working**:
   - Verify vector store configuration
   - Check if embeddings are stored in the database
   - Review RAG prompt template configuration

### Debug Commands

```bash
# Check Ollama status
curl http://localhost:11434/api/tags

# Check PostgreSQL
psql -h localhost -p 5432 -d poc -U sppandita85 -c "SELECT COUNT(*) FROM cv_embeddings;"

# Check Open WebUI logs
tail -f ~/.open-webui/logs/open-webui.log

# Test database connection
python -c "import psycopg2; conn = psycopg2.connect(host='localhost', port=5432, database='poc', user='sppandita85'); print('Connected!')"
```

## 📚 Features

### CRAG Capabilities

- **Multi-hop Retrieval**: Understands document relationships
- **Query Expansion**: Automatically expands queries with relevant terms
- **Intelligent Reranking**: Uses multiple factors to rank results
- **Section Awareness**: Understands document structure and hierarchy
- **Dynamic Context**: Adjusts context window based on query complexity

### Open WebUI Features

- **Modern Interface**: Clean, responsive web interface
- **Chat Interface**: Natural conversation with your documents
- **File Upload**: Direct document ingestion
- **Model Management**: Easy model switching and configuration
- **Settings Panel**: Comprehensive configuration options

## 🔄 Integration with Existing System

This configuration works alongside your existing:
- `llama_model_simple.py` - Vector store and embedding management
- `main.py` - System startup and service management
- PostgreSQL database with `cv_embeddings` table

## 📝 Customization

### Adding New Models

Edit `~/.open-webui/config.json` and add to the `models` section:
```json
"new_model": {
  "name": "model_name",
  "context_length": 8192,
  "model_type": "llama",
  "parameters": "7B"
}
```

### Modifying RAG Settings

Update the `rag_config` section in your config file:
```json
"rag_config": {
  "top_k": 10,
  "chunk_size": 1024,
  "chunk_overlap": 100
}
```

### Custom Prompt Templates

Create new templates in `~/.open-webui/rag_prompts/`:
```json
{
  "name": "Custom Assistant",
  "prompt": "Your custom prompt here...",
  "variables": ["context", "question"],
  "rag_enabled": true
}
```

## 🚀 Production Deployment

For production use:

1. **Security**: Set strong passwords and use environment variables
2. **SSL**: Configure HTTPS with proper certificates
3. **Monitoring**: Set up logging and monitoring
4. **Backup**: Regular database backups
5. **Scaling**: Consider load balancing for multiple users

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review Open WebUI documentation
3. Check system logs for error messages
4. Verify all services are running correctly
