#!/usr/bin/env python3
"""
CRAG Engine - Core Contextual Retrieval Augmented Generation Engine
Handles document processing, indexing, and querying
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Union
from pathlib import Path
import json
import numpy as np
from datetime import datetime

from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core.node_parser import SentenceSplitter, TokenTextSplitter
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.vector_stores.postgres import PGVectorStore
from llama_index.core.storage.storage_context import StorageContext

# Import Ollama embeddings
try:
    from llama_index.embeddings.ollama import OllamaEmbedding
except ImportError:
    logging.warning("Ollama embeddings not available. Please install: pip install llama-index-embeddings-ollama")
    OllamaEmbedding = None

logger = logging.getLogger(__name__)

class CRAGEngine:
    """
    Core CRAG Engine for document processing and retrieval
    """
    
    def __init__(self, 
                 vector_store_url: str = "postgresql+psycopg2://localhost:5432/poc",
                 embedding_model: str = "qllama/bge-large-en-v1.5:latest",
                 chunk_size: int = 512,
                 chunk_overlap: int = 50):
        """
        Initialize CRAG Engine
        
        Args:
            vector_store_url: PostgreSQL connection string
            embedding_model: Ollama model name for embeddings
            chunk_size: Size of document chunks
            chunk_overlap: Overlap between chunks
        """
        self.vector_store_url = vector_store_url
        self.embedding_model = embedding_model
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Core components
        self.embedding_model_instance = None
        self.vector_store = None
        self.index = None
        self.retriever = None
        self.query_engine = None
        
        # Document processing
        self.node_parser = TokenTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        # Performance metrics
        self.metrics = {
            'documents_processed': 0,
            'chunks_created': 0,
            'queries_processed': 0,
            'avg_response_time': 0.0
        }
        
        logger.info(f"CRAG Engine initialized with model: {embedding_model}")
    
    async def initialize(self) -> bool:
        """Initialize CRAG Engine components"""
        try:
            # Initialize embedding model
            if OllamaEmbedding is None:
                raise ImportError("Ollama embeddings not available")
            
            self.embedding_model_instance = OllamaEmbedding(
                model_name=self.embedding_model,
                base_url="http://localhost:11434"
            )
            
            # Set as default embedding model
            Settings.embed_model = self.embedding_model_instance
            
            # Disable LLM to avoid OpenAI API key issues
            Settings.llm = None
            
            # Initialize vector store
            await self._setup_vector_store()
            
            logger.info("CRAG Engine initialization completed successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize CRAG Engine: {e}")
            return False
    
    async def _setup_vector_store(self):
        """Setup PostgreSQL vector store"""
        try:
            # Create vector store with connection string
            self.vector_store = PGVectorStore(
                async_connection_string=self.vector_store_url,
                table_name="crag_embeddings",
                embed_dim=1024  # BGE-large-en-v1.5 produces 1024-dimensional vectors
            )
            
            # Create storage context
            storage_context = StorageContext.from_defaults(
                vector_store=self.vector_store
            )
            
            # Create index
            self.index = VectorStoreIndex(
                [],
                storage_context=storage_context,
                embed_model=self.embedding_model_instance
            )
            
            # Create retriever
            self.retriever = VectorIndexRetriever(
                index=self.index,
                similarity_top_k=10
            )
            
            # Create query engine
            self.query_engine = RetrieverQueryEngine(
                retriever=self.retriever
            )
            
            logger.info("Vector store setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup vector store: {e}")
            raise
    
    async def process_document(self, 
                             document_path: str, 
                             metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Process and index a document
        
        Args:
            document_path: Path to document file
            metadata: Additional document metadata
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Processing document: {document_path}")
            
            # Read document content
            if document_path.endswith('.pdf'):
                from core.document_processor.pdf_parser import PDFParser
                parser = PDFParser()
                chunks = await parser.parse_pdf_to_chunks(document_path, self.chunk_size, self.chunk_overlap)
                
                # Convert chunks to LlamaIndex documents
                documents = []
                for chunk in chunks:
                    doc = Document(
                        text=chunk['content'],
                        metadata={
                            **(metadata or {}),
                            **chunk['metadata'],
                            'chunk_id': chunk['chunk_id'],
                            'start_char': chunk['start_char'],
                            'end_char': chunk['end_char']
                        }
                    )
                    documents.append(doc)
                
            else:
                # Handle other document types
                with open(document_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Parse into chunks using the correct method
                nodes = self.node_parser.get_nodes_from_documents([Document(text=content)])
                
                # Convert to documents
                documents = []
                for i, node in enumerate(nodes):
                    doc = Document(
                        text=node.text,
                        metadata={
                            **(metadata or {}),
                            'chunk_id': i,
                            'file_path': document_path
                        }
                    )
                    documents.append(doc)
            
            # Insert documents into index
            if documents:
                self.index.insert_nodes(documents)
                
                # Update metrics
                self.metrics['documents_processed'] += 1
                self.metrics['chunks_created'] += len(documents)
                
                logger.info(f"Document processed successfully: {len(documents)} chunks created")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to process document {document_path}: {e}")
            return False
    
    async def query(self, 
                   query_text: str, 
                   top_k: int = 5,
                   similarity_threshold: float = 0.7) -> Dict[str, Any]:
        """
        Query the CRAG system
        
        Args:
            query_text: Query text
            top_k: Number of top results to return
            similarity_threshold: Minimum similarity score
            
        Returns:
            Query results
        """
        start_time = datetime.now()
        
        try:
            if not self.query_engine:
                raise RuntimeError("Query engine not initialized")
            
            # Update retriever settings
            self.retriever.similarity_top_k = top_k
            
            # Execute query
            response = await self.query_engine.aquery(query_text)
            
            # Process results
            results = []
            if hasattr(response, 'source_nodes'):
                for i, node in enumerate(response.source_nodes):
                    result = {
                        'rank': i + 1,
                        'content': node.text,
                        'score': getattr(node, 'score', 0.0),
                        'metadata': node.metadata,
                        'doc_id': getattr(node, 'doc_id', 'unknown')
                    }
                    results.append(result)
            
            # Filter by similarity threshold
            filtered_results = [
                result for result in results 
                if result['score'] >= similarity_threshold
            ]
            
            # Update metrics
            self.metrics['queries_processed'] += 1
            response_time = (datetime.now() - start_time).total_seconds()
            
            # Update average response time
            total_queries = self.metrics['queries_processed']
            current_avg = self.metrics['avg_response_time']
            new_avg = ((current_avg * (total_queries - 1)) + response_time) / total_queries
            self.metrics['avg_response_time'] = new_avg
            
            return {
                'query': query_text,
                'results': filtered_results,
                'total_results': len(filtered_results),
                'response_time_ms': response_time * 1000,
                'similarity_threshold': similarity_threshold
            }
            
        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get system statistics"""
        try:
            stats = {
                'status': 'healthy',
                'embedding_model': self.embedding_model,
                'chunk_size': self.chunk_size,
                'chunk_overlap': self.chunk_overlap,
                'vector_store_url': self.vector_store_url,
                'index_loaded': self.index is not None,
                'retriever_ready': self.retriever is not None,
                'query_engine_ready': self.query_engine is not None,
                'metrics': self.metrics.copy()
            }
            
            # Add vector store stats if available
            if self.vector_store:
                try:
                    # Get basic vector store info
                    stats['vector_store'] = {
                        'table_name': 'crag_embeddings',
                        'connection_status': 'connected'
                    }
                except Exception as e:
                    stats['vector_store'] = {
                        'error': str(e)
                    }
            
            return stats
            
        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            logger.info("CRAG Engine cleanup completed")
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
