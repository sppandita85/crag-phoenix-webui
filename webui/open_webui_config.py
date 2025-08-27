#!/usr/bin/env python3
"""
Open WebUI Configuration for CRAG System
This file configures Open WebUI to work with your CRAG engine
"""

import os
import json
from pathlib import Path

class OpenWebUIConfig:
    """Configuration class for Open WebUI CRAG integration"""
    
    def __init__(self):
        self.config_dir = Path.home() / ".open-webui"
        self.config_file = self.config_dir / "config.json"
        self.crag_config = {
            "name": "NorthBay CRAG System",
            "description": "Contextual RAG system with multi-hop retrieval and reranking",
            "models": {
                "llama3.2": {
                    "name": "llama3.2",
                    "context_length": 8192,
                    "model_type": "llama",
                    "parameters": "3.2B",
                    "quantization": "Q4_K_M"
                },
                "qllama-bge": {
                    "name": "qllama/bge-large-en-v1.5",
                    "context_length": 1024,
                    "model_type": "embedding",
                    "parameters": "334.09M",
                    "quantization": "Q8_0"
                }
            },
            "rag_config": {
                "vector_store": "postgresql",
                "table_name": "cv_embeddings",
                "embedding_dimension": 1024,
                "chunk_size": 512,
                "chunk_overlap": 50,
                "top_k": 5,
                "reranking": True,
                "multi_hop": True,
                "query_expansion": True
            },
            "database": {
                "host": "localhost",
                "port": 5432,
                "database": "poc",
                "user": "sppandita85",
                "password": ""
            }
        }
    
    def create_config(self):
        """Create Open WebUI configuration directory and files"""
        try:
            # Create config directory
            self.config_dir.mkdir(parents=True, exist_ok=True)
            
            # Create main config
            main_config = {
                "webui_name": "NorthBay CRAG",
                "default_models": ["llama3.2"],
                "default_embedding_model": "qllama/bge-large-en-v1.5",
                "enable_rag": True,
                "rag_config": self.crag_config,
                "theme": "dark",
                "language": "en",
                "features": {
                    "rag": True,
                    "chat": True,
                    "files": True,
                    "models": True,
                    "settings": True
                }
            }
            
            # Write main config
            with open(self.config_file, 'w') as f:
                json.dump(main_config, f, indent=2)
            
            print(f"✅ Open WebUI config created at: {self.config_file}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to create config: {e}")
            return False
    
    def create_rag_prompt_template(self):
        """Create RAG prompt template for CRAG system"""
        template = {
            "name": "CRAG Assistant",
            "description": "Contextual RAG system with multi-hop retrieval",
            "prompt": """You are a helpful AI assistant powered by the NorthBay CRAG (Contextual RAG) system. 

The CRAG system provides you with:
- Multi-hop context retrieval
- Intelligent reranking of relevant information
- Section-aware document understanding
- Dynamic context window adjustment

When answering questions:
1. Use the provided context from the CRAG system
2. Leverage the multi-hop relationships between document sections
3. Provide comprehensive answers based on the retrieved context
4. If information is missing, clearly state what's not available
5. Use the section hierarchy to provide structured responses

Context: {context}

Question: {question}

Answer:""",
            "variables": ["context", "question"],
            "rag_enabled": True,
            "rag_config": {
                "top_k": 5,
                "reranking": True,
                "multi_hop": True
            }
        }
        
        template_file = self.config_dir / "rag_prompts" / "crag_assistant.json"
        template_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(template_file, 'w') as f:
            json.dump(template, f, indent=2)
        
        print(f"✅ RAG prompt template created at: {template_file}")
        return template_file
    
    def create_ollama_config(self):
        """Create Ollama configuration for the models"""
        ollama_config = {
            "models": {
                "llama3.2": {
                    "name": "llama3.2",
                    "modelfile": "FROM llama3.2",
                    "parameters": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "top_k": 40,
                        "repeat_penalty": 1.1
                    }
                },
                "qllama-bge": {
                    "name": "qllama/bge-large-en-v1.5",
                    "modelfile": "FROM qllama/bge-large-en-v1.5",
                    "parameters": {
                        "temperature": 0.0,
                        "top_p": 1.0
                    }
                }
            }
        }
        
        ollama_file = self.config_dir / "ollama_config.json"
        with open(ollama_file, 'w') as f:
            json.dump(ollama_config, f, indent=2)
        
        print(f"✅ Ollama config created at: {ollama_file}")
        return ollama_file
    
    def create_environment_file(self):
        """Create environment file for Open WebUI"""
        env_content = """# Open WebUI Environment Configuration for CRAG
OPEN_WEBUI_NAME=NorthBay CRAG
OPEN_WEBUI_DEFAULT_MODELS=llama3.2
OPEN_WEBUI_DEFAULT_EMBEDDING_MODEL=qllama/bge-large-en-v1.5
OPEN_WEBUI_ENABLE_RAG=true
OPEN_WEBUI_RAG_CONFIG_PATH=.open-webui/config.json

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=poc
DB_USER=sppandita85
DB_PASSWORD=

# Ollama Configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_LLM_MODEL=llama3.2
OLLAMA_EMBEDDING_MODEL=qllama/bge-large-en-v1.5

# CRAG Configuration
CRAG_ENABLE_MULTI_HOP=true
CRAG_ENABLE_QUERY_EXPANSION=true
CRAG_ENABLE_RERANKING=true
CRAG_TOP_K=5
CRAG_CHUNK_SIZE=512
CRAG_CHUNK_OVERLAP=50
"""
        
        env_file = Path(".env")
        with open(env_file, 'w') as f:
            f.write(env_content)
        
        print(f"✅ Environment file created at: {env_file}")
        return env_file
    
    def create_startup_script(self):
        """Create startup script for Open WebUI with CRAG"""
        script_content = """#!/bin/bash
# Open WebUI Startup Script for NorthBay CRAG

echo "🚀 Starting NorthBay CRAG System..."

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

# Check if models are available
echo "🔍 Checking Ollama models..."
if ! curl -s http://localhost:11434/api/tags | grep -q "llama3.2"; then
    echo "⚠️  llama3.2 model not found. Please pull it first:"
    echo "   ollama pull llama3.2"
fi

if ! curl -s http://localhost:11434/api/tags | grep -q "qllama/bge-large-en-v1.5"; then
    echo "⚠️  qllama/bge-large-en-v1.5 model not found. Please pull it first:"
    echo "   ollama pull qllama/bge-large-en-v1.5"
fi

# Start Open WebUI
echo "🌐 Starting Open WebUI..."
open-webui serve --port 8080 --host 0.0.0.0

echo "✅ Open WebUI started at http://localhost:8080"
echo "📚 CRAG system is ready for queries!"
"""
        
        script_file = Path("start_crag_webui.sh")
        with open(script_file, 'w') as f:
            f.write(script_content)
        
        # Make executable
        script_file.chmod(0o755)
        
        print(f"✅ Startup script created at: {script_file}")
        return script_file
    
    def setup_complete(self):
        """Complete setup of Open WebUI for CRAG"""
        print("🔧 Setting up Open WebUI for CRAG system...")
        
        # Create all configuration files
        self.create_config()
        self.create_rag_prompt_template()
        self.create_ollama_config()
        self.create_environment_file()
        self.create_startup_script()
        
        print("\n🎉 Open WebUI CRAG configuration complete!")
        print("\n📋 Next steps:")
        print("1. Start Ollama: ollama serve")
        print("2. Start PostgreSQL")
        print("3. Run the startup script: ./start_crag_webui.sh")
        print("4. Open http://localhost:8080 in your browser")
        print("5. Configure the CRAG system in the Open WebUI interface")
        
        return True

def main():
    """Main setup function"""
    config = OpenWebUIConfig()
    config.setup_complete()

if __name__ == "__main__":
    main()
