# RAG Phoenix WebUI

A powerful Contextual Retrieval Augmented Generation (CRAG) system with an integrated web interface, built using Python, FastAPI, and Ollama.

## 🚀 Features

- **Advanced CRAG Engine**: Intelligent document processing and retrieval
- **Llama 3.2 Integration**: Powered by Ollama's latest language model
- **Vector Database**: PostgreSQL with pgvector for efficient similarity search
- **Web Interface**: Modern web UI for document management and querying
- **OpenAI-Compatible API**: Seamless integration with Open Web UI
- **Document Processing**: Support for PDF parsing with docling and PyPDF2
- **Reranking Engine**: Advanced post-processing for better search results

## 🏗️ Architecture

```
PDF Documents → Docling/PyPDF2 → Markdown → Chunking → Ollama Embeddings → PostgreSQL → Vector Search → Llama 3.2 → Intelligent Responses
```

## 🛠️ Tech Stack

- **Backend**: Python 3.12, FastAPI, Uvicorn
- **AI Models**: Llama 3.2:latest (via Ollama)
- **Database**: PostgreSQL with pgvector extension
- **Vector Search**: Custom similarity algorithms
- **Document Processing**: docling, PyPDF2
- **Web UI**: Custom FastAPI-based interface
- **API**: OpenAI-compatible REST API

## 📋 Prerequisites

- Python 3.12+
- PostgreSQL with pgvector extension
- Ollama with llama3.2:latest model
- Git

## 🚀 Installation

### 1. Clone the Repository
```bash
git clone https://github.com/sppandita85/rag-phoenix-webui.git
cd rag-phoenix-webui
```

### 2. Create Virtual Environment
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Database Setup
```bash
# Ensure PostgreSQL is running with pgvector extension
# Create database and table (see setup instructions below)
```

## ⚙️ Configuration

### Database Configuration
```sql
-- Create the crag_embeddings table
CREATE TABLE crag_embeddings (
    id SERIAL PRIMARY KEY,
    content TEXT NOT NULL,
    metadata JSONB,
    chunk_id INTEGER,
    embedding vector(1024)
);

-- Create index for vector similarity search
CREATE INDEX ON crag_embeddings USING ivfflat (embedding vector_cosine_ops);
```

### Environment Variables
```bash
# Database
DATABASE_URL=postgresql://localhost:5432/poc

# Ollama
OLLAMA_URL=http://localhost:11434

# API Keys
OPENAI_API_KEY=crag-api-key-12345
```

## 🚀 Running the System

### 1. Start CRAG Web UI
```bash
python start_web_ui.py
# Access at: http://localhost:8081
```

### 2. Start CRAG OpenAI API
```bash
python start_openai_api.py
# API available at: http://localhost:8002/v1
```

### 3. Start Open Web UI (Optional)
```bash
# Install Open Web UI
pip install open-webui

# Start with CRAG integration
open-webui serve --port 3000 --host 0.0.0.0
# Access at: http://localhost:3000
```

## 📚 Usage

### Document Processing
1. Upload PDF documents through the web interface
2. Documents are automatically parsed, chunked, and embedded
3. Store embeddings in PostgreSQL vector database

### Querying
1. Use the web interface to ask questions
2. System retrieves relevant document chunks
3. Llama 3.2 generates intelligent responses
4. Results include similarity scores and source references

### API Integration
```bash
# Chat completion
curl -X POST http://localhost:8002/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "crag-internal",
    "messages": [{"role": "user", "content": "Your question here"}]
  }'

# Get available models
curl http://localhost:8002/v1/models
```

## 🔧 API Endpoints

- `GET /` - API status
- `GET /v1/models` - List available models
- `POST /v1/chat/completions` - Chat completions
- `POST /v1/embeddings` - Generate embeddings

## 📁 Project Structure

```
rag-phoenix-webui/
├── core/
│   ├── crag_engine/          # Core CRAG functionality
│   ├── document_processor/   # PDF parsing and processing
│   └── reranking_engine/     # Advanced reranking algorithms
├── api/                      # FastAPI endpoints
├── web_ui/                   # Custom web interface
├── inputs/                   # Document input directory
├── requirements.txt          # Python dependencies
├── README.md                # This file
└── setup scripts            # Installation and configuration
```

## 🧪 Testing

```bash
# Test basic functionality
python test_basic_flow.py

# Test database connection
python test_database_connection.py

# Test complete CRAG flow
python demo_complete_flow_simple.py
```

## 🔍 Troubleshooting

### Common Issues
1. **Database Connection**: Ensure PostgreSQL is running and pgvector is installed
2. **Ollama**: Verify llama3.2:latest model is available
3. **Port Conflicts**: Check if ports 8002, 8081, 3000 are available
4. **Dependencies**: Ensure all packages are installed in the virtual environment

### Logs
- Check terminal output for error messages
- API logs are displayed in the terminal
- Web UI logs show in the browser console

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Ollama** for providing the Llama 3.2 model
- **FastAPI** for the excellent web framework
- **PostgreSQL** and **pgvector** for vector database capabilities
- **docling** for advanced PDF processing

## 📞 Support

For questions and support:
- Create an issue on GitHub
- Check the troubleshooting section
- Review the setup guide

---

**Built with ❤️ using Python, FastAPI, and Ollama**
