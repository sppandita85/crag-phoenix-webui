#!/usr/bin/env python3
"""
OpenAI-Compatible API for CRAG System
This allows Open Web UI to integrate with our CRAG system using Llama 3.2
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

import asyncpg
import numpy as np
import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# OpenAI-compatible models
class ChatMessage(BaseModel):
    role: str = Field(..., description="The role of the message author")
    content: str = Field(..., description="The content of the message")

class ChatCompletionRequest(BaseModel):
    model: str = Field(..., description="The model to use for completion")
    messages: List[ChatMessage] = Field(..., description="A list of messages")
    temperature: Optional[float] = Field(0.7, description="Sampling temperature")
    max_tokens: Optional[int] = Field(1000, description="Maximum tokens to generate")
    stream: Optional[bool] = Field(False, description="Whether to stream the response")

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, int]

class CRAGOpenAIAPI:
    """OpenAI-compatible API for CRAG system using Llama 3.2"""
    
    def __init__(self):
        self.app = FastAPI(title="CRAG OpenAI-Compatible API", version="1.0.0")
        self.db_url = "postgresql://localhost:5432/poc"
        self.embedding_dim = 1024
        self.ollama_url = "http://localhost:11434"
        self.setup_routes()
        
    def setup_routes(self):
        """Setup API routes"""
        
        @self.app.get("/")
        async def root():
            return {"message": "CRAG OpenAI-Compatible API with Llama 3.2", "status": "running"}
        
        @self.app.get("/v1/models")
        async def list_models():
            """List available models (OpenAI compatible)"""
            return {
                "object": "list",
                "data": [
                    {
                        "id": "llama3.2:latest",
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "ollama"
                    },
                    {
                        "id": "crag-internal",
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "crag-system"
                    },
                    {
                        "id": "crag-gpt-3.5-turbo",
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "crag-system"
                    }
                ]
            }
        
        @self.app.post("/v1/chat/completions")
        async def chat_completions(request: ChatCompletionRequest):
            """Handle chat completions using Llama 3.2"""
            try:
                # Extract the user's question from the last message
                user_message = None
                for message in reversed(request.messages):
                    if message.role == "user":
                        user_message = message.content
                        break
                
                if not user_message:
                    raise HTTPException(status_code=400, detail="No user message found")
                
                # Query CRAG system
                results = await self.query_crag_system(user_message, top_k=3)
                
                # Generate response using Llama 3.2
                response_content = await self.generate_llama_response(user_message, results)
                
                # Create OpenAI-compatible response
                completion_response = ChatCompletionResponse(
                    id=f"chatcmpl-{uuid.uuid4().hex[:8]}",
                    created=int(time.time()),
                    model=request.model,
                    choices=[
                        {
                            "index": 0,
                            "message": {
                                "role": "assistant",
                                "content": response_content
                            },
                            "finish_reason": "stop"
                        }
                    ],
                    usage={
                        "prompt_tokens": len(user_message.split()),
                        "completion_tokens": len(response_content.split()),
                        "total_tokens": len(user_message.split()) + len(response_content.split())
                    }
                )
                
                return completion_response
                
            except Exception as e:
                logger.error(f"Chat completion failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/v1/embeddings")
        async def create_embeddings(request: Request):
            """Handle embedding requests using Ollama"""
            try:
                body = await request.json()
                input_text = body.get("input")
                model = body.get("model", "llama3.2:latest")
                
                if not input_text:
                    raise HTTPException(status_code=400, detail="Input text required")
                
                # Generate embeddings using Ollama
                if isinstance(input_text, str):
                    embeddings = [await self.generate_ollama_embedding(input_text)]
                    input_text = [input_text]
                else:
                    embeddings = [await self.generate_ollama_embedding(text) for text in input_text]
                
                # Create OpenAI-compatible response
                response = {
                    "object": "list",
                    "data": [
                        {
                            "object": "embedding",
                            "embedding": embedding.tolist(),
                            "index": i
                        }
                        for i, embedding in enumerate(embeddings)
                    ],
                    "model": model,
                    "usage": {
                        "prompt_tokens": sum(len(text.split()) for text in input_text),
                        "total_tokens": sum(len(text.split()) for text in input_text)
                    }
                }
                
                return response
                
            except Exception as e:
                logger.error(f"Embedding creation failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
    
    async def get_db_connection(self):
        """Get database connection"""
        try:
            conn = await asyncpg.connect(self.db_url)
            return conn
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise HTTPException(status_code=500, detail="Database connection failed")
    
    async def query_crag_system(self, query: str, top_k: int = 5) -> List[Dict]:
        """Query the CRAG system for relevant chunks"""
        try:
            conn = await self.get_db_connection()
            try:
                # Generate embedding for query using Ollama
                query_embedding = await self.generate_ollama_embedding(query)
                query_embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
                
                # Perform vector similarity search
                results = await conn.fetch(
                    """
                    SELECT content, metadata, chunk_id, 
                           1 - (embedding <=> $1::vector) as similarity
                    FROM crag_embeddings 
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2
                    """,
                    query_embedding_str,
                    top_k
                )
                
                # Format results
                formatted_results = []
                for row in results:
                    formatted_results.append({
                        'content': row['content'],
                        'metadata': json.loads(row['metadata']) if row['metadata'] else {},
                        'chunk_id': row['chunk_id'],
                        'similarity': float(row['similarity']),
                        'file_name': json.loads(row['metadata']).get('file_name', 'Unknown') if row['metadata'] else 'Unknown',
                        'section': json.loads(row['metadata']).get('section', 'Unknown') if row['metadata'] else 'Unknown'
                    })
                
                return formatted_results
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"CRAG query failed: {e}")
            return []
    
    async def generate_ollama_embedding(self, text: str) -> np.ndarray:
        """Generate embeddings using Ollama"""
        try:
            # Use Ollama API to generate embeddings
            response = requests.post(
                f"{self.ollama_url}/api/embeddings",
                json={
                    "model": "llama3.2:latest",
                    "prompt": text
                },
                timeout=30
            )
            
            if response.status_code == 200:
                embedding_data = response.json()
                embedding_vector = np.array(embedding_data['embedding'], dtype=np.float32)
                
                # Ensure the embedding has the right dimensions
                if len(embedding_vector) != self.embedding_dim:
                    # If dimensions don't match, pad or truncate
                    if len(embedding_vector) > self.embedding_dim:
                        embedding_vector = embedding_vector[:self.embedding_dim]
                    else:
                        # Pad with zeros if too short
                        padding = np.zeros(self.embedding_dim - len(embedding_vector), dtype=np.float32)
                        embedding_vector = np.concatenate([embedding_vector, padding])
                
                # Normalize to unit vector
                embedding_vector = embedding_vector / np.linalg.norm(embedding_vector)
                return embedding_vector
                
            else:
                logger.warning(f"Ollama embedding failed, using fallback: {response.status_code}")
                # Fallback to simulated embedding
                return self._generate_fallback_embedding(text)
                
        except Exception as e:
            logger.error(f"Ollama embedding failed: {e}, using fallback")
            return self._generate_fallback_embedding(text)
    
    def _generate_fallback_embedding(self, text: str) -> np.ndarray:
        """Generate fallback embedding if Ollama fails"""
        np.random.seed(hash(text) % 2**32)
        embedding = np.random.normal(0, 0.5, self.embedding_dim).astype(np.float32)
        embedding = embedding / np.linalg.norm(embedding)
        return embedding
    
    async def generate_llama_response(self, query: str, results: List[Dict]) -> str:
        """Generate a response using Llama 3.2"""
        if not results:
            return "I don't have enough information to answer your question. Please try rephrasing or ask about a different topic."
        
        # Build context from top results
        context_parts = []
        for i, result in enumerate(results[:3]):  # Use top 3 results
            context_parts.append(f"Source {i+1} (Similarity: {result['similarity']:.2f}):\n{result['content'][:300]}...")
        
        context = "\n\n".join(context_parts)
        
        # Create prompt for Llama 3.2
        prompt = f"""You are a helpful AI assistant that answers questions based on the provided document context. 
        
Context from documents:
{context}

User Question: {query}

Please provide a comprehensive answer based on the context above. If the context doesn't contain enough information to fully answer the question, say so. 
Be specific and reference the document sources when possible.

Answer:"""
        
        try:
            # Call Ollama API
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": "llama3.2:latest",
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "top_p": 0.9,
                        "max_tokens": 1000
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                response_data = response.json()
                return response_data.get('response', 'I apologize, but I was unable to generate a response.')
            else:
                logger.error(f"Ollama API call failed: {response.status_code}")
                return self._generate_fallback_response(query, results)
                
        except Exception as e:
            logger.error(f"Llama 3.2 generation failed: {e}")
            return self._generate_fallback_response(query, results)
    
    def _generate_fallback_response(self, query: str, results: List[Dict]) -> str:
        """Generate fallback response if Llama 3.2 fails"""
        if not results:
            return "I don't have enough information to answer your question. Please try rephrasing or ask about a different topic."
        
        # Build context from top results
        context_parts = []
        for i, result in enumerate(results[:3]):
            context_parts.append(f"Source {i+1} (Similarity: {result['similarity']:.2f}):\n{result['content'][:200]}...")
        
        context = "\n\n".join(context_parts)
        
        # Generate response
        response = f"""Based on the information I found in your documents, here's what I can tell you:

{context}

**Answer to your question:** "{query}"

The most relevant information comes from the {results[0]['section']} section of {results[0]['file_name']}, with a similarity score of {results[0]['similarity']:.2f}.

Would you like me to provide more specific details about any particular aspect of this information?"""
        
        return response
    
    def run(self, host: str = "0.0.0.0", port: int = 8002):
        """Run the API server"""
        uvicorn.run(self.app, host=host, port=port)

if __name__ == "__main__":
    api = CRAGOpenAIAPI()
    print("🚀 Starting CRAG OpenAI-Compatible API with Llama 3.2...")
    print("📱 API will be available at: http://localhost:8002")
    print("🔌 Open Web UI can connect to: http://localhost:8002/v1")
    print("🤖 Using Llama 3.2:latest from Ollama for responses")
    print("-" * 60)
    api.run(port=8002)
