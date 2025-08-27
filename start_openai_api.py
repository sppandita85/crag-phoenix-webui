#!/usr/bin/env python3
"""
Startup script for CRAG OpenAI-Compatible API
"""

import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from openai_compatible_api import CRAGOpenAIAPI

if __name__ == "__main__":
    print("🚀 Starting CRAG OpenAI-Compatible API...")
    print("📱 API will be available at: http://localhost:8002")
    print("🔌 Open Web UI can connect to: http://localhost:8002/v1")
    print("🔑 API Key: crag-api-key-12345")
    print("📋 Models: crag-gpt-4, crag-gpt-3.5-turbo")
    print("🔍 Embeddings: crag-text-embedding-ada-002")
    print("-" * 60)
    
    try:
        api = CRAGOpenAIAPI()
        api.run(host="0.0.0.0", port=8002)
    except KeyboardInterrupt:
        print("\n🛑 API stopped by user")
    except Exception as e:
        print(f"❌ Error starting API: {e}")
        sys.exit(1)
