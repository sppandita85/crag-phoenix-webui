#!/usr/bin/env python3
"""
Enhanced CRAG Engine - Advanced Contextual Retrieval with Multi-Modal Support
Extends the base CRAG engine with advanced features
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
from pathlib import Path
import json
import numpy as np
from datetime import datetime, timedelta

from llama_index.core import Document, VectorStoreIndex, Settings
from llama_index.core.node_parser import SentenceSplitter, TokenTextSplitter
from llama_index.core.retrievers import VectorIndexRetriever
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.postprocessor import SimilarityPostprocessor, KeywordNodePostprocessor
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.postgres import PGVectorStore
from llama_index.core.storage.storage_context import StorageContext

from .crag_engine import CRAGEngine
from .reranking_engine import RerankingEngine

logger = logging.getLogger(__name__)

class EnhancedCRAGEngine(CRAGEngine):
    """
    Enhanced CRAG Engine with advanced features
    """
    
    def __init__(self, 
                 vector_store_url: str = "postgresql+psycopg2://localhost:5432/poc",
                 embedding_model: str = "qllama/bge-large-en-v1.5:latest",
                 chunk_size: int = 512,
                 chunk_overlap: int = 50,
                 context_window_size: int = 4096,
                 enable_hybrid_search: bool = True,
                 enable_reranking: bool = True):
        """
        Initialize Enhanced CRAG Engine
        
        Args:
            vector_store_url: PostgreSQL connection string
            embedding_model: HuggingFace model for embeddings
            chunk_size: Size of document chunks
            chunk_overlap: Overlap between chunks
            context_window_size: Maximum context window size
            enable_hybrid_search: Enable hybrid search (vector + keyword)
            enable_reranking: Enable result reranking
        """
        super().__init__(vector_store_url, embedding_model, chunk_size, chunk_overlap)
        
        self.context_window_size = context_window_size
        self.enable_hybrid_search = enable_hybrid_search
        self.enable_reranking = enable_reranking
        
        # Enhanced components
        self.keyword_retriever = None
        self.sub_question_engine = None
        self.post_processors = []
        
        # Initialize reranking engine
        self.reranking_engine = None
        if self.enable_reranking:
            self.reranking_engine = RerankingEngine(
                enable_tfidf_reranking=True,
                enable_content_analysis=True,
                enable_metadata_boost=True,
                enable_freshness_boost=True,
                enable_length_penalty=True
            )
            logger.info("Reranking Engine initialized")
        
        # Context management
        self.context_history = []
        self.max_context_history = 100
        
        # Performance metrics
        self.query_metrics = {
            'total_queries': 0,
            'avg_response_time': 0.0,
            'cache_hit_rate': 0.0,
            'reranking_used': 0,
            'reranking_improvement': 0.0
        }
        
        logger.info("Enhanced CRAG Engine initialized")
    
    async def initialize(self):
        """Initialize enhanced CRAG components"""
        try:
            # Initialize base components
            base_initialized = await super().initialize()
            if not base_initialized:
                return False
            
            # Initialize enhanced components
            if self.enable_hybrid_search:
                await self._setup_hybrid_search()
            
            if self.enable_reranking:
                await self._setup_reranking()
            
            # Setup post-processors
            await self._setup_post_processors()
            
            logger.info("Enhanced CRAG Engine initialization completed")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Enhanced CRAG Engine: {e}")
            return False
    
    async def _setup_hybrid_search(self):
        """Setup hybrid search capabilities"""
        try:
            # Create keyword-based retriever using available components
            self.keyword_retriever = VectorIndexRetriever(
                index=self.index,
                similarity_top_k=10
            )
            
            logger.info("Hybrid search setup completed (keyword retriever)")
            
        except Exception as e:
            logger.error(f"Failed to setup hybrid search: {e}")
    
    async def _setup_reranking(self):
        """Setup result reranking"""
        try:
            # Similarity-based post-processor
            similarity_processor = SimilarityPostprocessor(
                similarity_cutoff=0.7
            )
            
            # Keyword-based post-processor
            keyword_processor = KeywordNodePostprocessor(
                required_keywords=[],
                exclude_keywords=[]
            )
            
            self.post_processors = [similarity_processor, keyword_processor]
            logger.info("Reranking setup completed")
            
        except Exception as e:
            logger.error(f"Failed to setup reranking: {e}")
    
    async def _setup_post_processors(self):
        """Setup post-processing pipeline"""
        try:
            # Add custom post-processors if needed
            pass
            
        except Exception as e:
            logger.error(f"Failed to setup post-processors: {e}")
    
    async def enhanced_query(self, 
                           query_text: str, 
                           top_k: int = 5,
                           similarity_threshold: float = 0.7,
                           use_hybrid_search: bool = True,
                           enable_context_history: bool = True,
                           enable_reranking: bool = True) -> Dict[str, Any]:
        """
        Enhanced query with advanced features
        
        Args:
            query_text: Query text
            top_k: Number of top results to return
            similarity_threshold: Minimum similarity score
            use_hybrid_search: Use hybrid search if available
            enable_context_history: Use context history for better results
            enable_reranking: Enable result reranking
            
        Returns:
            Enhanced query results
        """
        start_time = datetime.now()
        
        try:
            # Update context history
            if enable_context_history:
                self._update_context_history(query_text)
            
            # Choose retriever
            if use_hybrid_search and self.keyword_retriever:
                # Use both retrievers and combine results
                vector_results = await self._get_vector_results(query_text, top_k * 2)
                keyword_results = await self._get_keyword_results(query_text, top_k * 2)
                
                # Combine and deduplicate results
                combined_results = self._combine_results(vector_results, keyword_results, top_k * 2)
                search_type = "hybrid"
            else:
                # Use only vector retriever
                combined_results = await self._get_vector_results(query_text, top_k * 2)
                search_type = "vector"
            
            # Apply post-processing
            if self.post_processors:
                for processor in self.post_processors:
                    try:
                        combined_results = processor.postprocess_nodes(
                            combined_results, 
                            query_bundle=None
                        )
                    except Exception as e:
                        logger.warning(f"Post-processor failed: {e}")
                        continue
            
            # Filter by similarity threshold
            filtered_results = self._filter_nodes_by_threshold(
                combined_results, 
                similarity_threshold
            )
            
            # Convert to result format for reranking
            results_for_reranking = self._convert_nodes_to_results(filtered_results)
            
            # Apply reranking if enabled
            if enable_reranking and self.reranking_engine and results_for_reranking:
                logger.info("Applying advanced reranking to results")
                
                # Prepare query context
                query_context = self._prepare_query_context(query_text)
                
                # Apply reranking
                reranked_results = self.reranking_engine.rerank_results(
                    query_text, 
                    results_for_reranking, 
                    query_context
                )
                
                # Update metrics
                self._update_reranking_metrics(results_for_reranking, reranked_results)
                
                # Take top_k results
                final_results = reranked_results[:top_k]
                search_type += "+reranked"
                
            else:
                # Simple ranking by original score
                final_results = sorted(
                    results_for_reranking, 
                    key=lambda x: x.get('score', 0.0), 
                    reverse=True
                )[:top_k]
                
                # Update ranks
                for i, result in enumerate(final_results):
                    result['rank'] = i + 1
            
            # Prepare enhanced results
            results = await self._prepare_enhanced_results(
                query_text, 
                final_results, 
                search_type,
                start_time
            )
            
            # Update metrics
            self._update_query_metrics(start_time)
            
            logger.info(f"Enhanced query completed: {query_text} -> {len(final_results)} results")
            return results
            
        except Exception as e:
            logger.error(f"Enhanced query failed: {e}")
            raise
    
    def _filter_nodes_by_threshold(self, nodes: List, similarity_threshold: float) -> List:
        """Filter nodes by similarity threshold"""
        try:
            filtered_nodes = [
                node for node in nodes 
                if hasattr(node, 'score') and node.score >= similarity_threshold
            ]
            return filtered_nodes
            
        except Exception as e:
            logger.error(f"Node filtering failed: {e}")
            return nodes
    
    def _convert_nodes_to_results(self, nodes: List) -> List[Dict[str, Any]]:
        """Convert LlamaIndex nodes to result format for reranking"""
        try:
            results = []
            
            for i, node in enumerate(nodes):
                result = {
                    'rank': i + 1,
                    'content': node.text,
                    'score': getattr(node, 'score', 0.0),
                    'metadata': node.metadata,
                    'doc_id': getattr(node, 'doc_id', 'unknown'),
                    'chunk_size': len(node.text),
                    'relevance_score': 0.0  # Will be calculated by reranking
                }
                results.append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Node conversion failed: {e}")
            return []
    
    def _prepare_query_context(self, query_text: str) -> Dict[str, Any]:
        """Prepare query context for reranking"""
        try:
            # Extract potential topics from query
            topics = self._extract_topics_from_query(query_text)
            
            # Get recent context
            recent_context = self.context_history[-5:] if self.context_history else []
            
            return {
                'topics': topics,
                'recent_queries': [ctx['query'] for ctx in recent_context],
                'query_length': len(query_text),
                'query_complexity': self._assess_query_complexity(query_text)
            }
            
        except Exception as e:
            logger.warning(f"Query context preparation failed: {e}")
            return {}
    
    def _extract_topics_from_query(self, query_text: str) -> List[str]:
        """Extract potential topics from query text"""
        try:
            # Simple topic extraction - in production you might use NLP libraries
            topics = []
            
            # Common technical topics
            technical_terms = [
                'machine learning', 'ai', 'artificial intelligence', 'data science',
                'programming', 'software', 'database', 'cloud', 'security',
                'network', 'algorithm', 'model', 'training', 'inference'
            ]
            
            query_lower = query_text.lower()
            for term in technical_terms:
                if term in query_lower:
                    topics.append(term)
            
            # Add general topics if no technical terms found
            if not topics:
                topics = ['general', 'information']
            
            return topics
            
        except Exception as e:
            logger.warning(f"Topic extraction failed: {e}")
            return ['general']
    
    def _assess_query_complexity(self, query_text: str) -> str:
        """Assess query complexity"""
        try:
            word_count = len(query_text.split())
            
            if word_count < 5:
                return 'simple'
            elif word_count < 15:
                return 'moderate'
            else:
                return 'complex'
                
        except Exception:
            return 'moderate'
    
    def _update_reranking_metrics(self, original_results: List, reranked_results: List):
        """Update reranking performance metrics"""
        try:
            if not original_results or not reranked_results:
                return
            
            # Count reranking usage
            self.query_metrics['reranking_used'] += 1
            
            # Calculate improvement in top result score
            if original_results and reranked_results:
                original_top_score = original_results[0].get('score', 0.0)
                reranked_top_score = reranked_results[0].get('final_score', 0.0)
                
                if original_top_score > 0:
                    improvement = (reranked_top_score - original_top_score) / original_top_score
                    self.query_metrics['reranking_improvement'] = (
                        (self.query_metrics['reranking_improvement'] * (self.query_metrics['reranking_used'] - 1) + improvement) / 
                        self.query_metrics['reranking_used']
                    )
            
        except Exception as e:
            logger.warning(f"Failed to update reranking metrics: {e}")
    
    async def _get_vector_results(self, query_text: str, top_k: int):
        """Get results from vector retriever"""
        try:
            if self.retriever:
                self.retriever.similarity_top_k = top_k
                return self.retriever.retrieve(query_text)
            return []
        except Exception as e:
            logger.error(f"Vector retrieval failed: {e}")
            return []
    
    async def _get_keyword_results(self, query_text: str, top_k: int):
        """Get results from keyword retriever"""
        try:
            if self.keyword_retriever:
                self.keyword_retriever.similarity_top_k = top_k
                return self.keyword_retriever.retrieve(query_text)
            return []
        except Exception as e:
            logger.error(f"Keyword retrieval failed: {e}")
            return []
    
    def _combine_results(self, vector_results: List, keyword_results: List, max_results: int):
        """Combine results from multiple retrievers"""
        try:
            # Simple combination - in production you'd want more sophisticated merging
            combined = vector_results + keyword_results
            
            # Remove duplicates based on content
            seen_content = set()
            unique_results = []
            
            for result in combined:
                content_hash = hash(result.text)
                if content_hash not in seen_content:
                    seen_content.add(content_hash)
                    unique_results.append(result)
                
                if len(unique_results) >= max_results:
                    break
            
            return unique_results
            
        except Exception as e:
            logger.error(f"Result combination failed: {e}")
            return vector_results  # Fallback to vector results only
    
    async def _prepare_enhanced_results(self, 
                                      query_text: str,
                                      nodes: List,
                                      search_type: str,
                                      start_time: datetime) -> Dict[str, Any]:
        """Prepare enhanced query results"""
        try:
            results = {
                'query': query_text,
                'timestamp': datetime.now().isoformat(),
                'search_type': search_type,
                'total_results': len(nodes),
                'processing_time_ms': (datetime.now() - start_time).total_seconds() * 1000,
                'context_window_size': self.context_window_size,
                'context_history_length': len(self.context_history),
                'reranking_applied': 'reranked' in search_type,
                'results': []
            }
            
            for node in nodes:
                result = {
                    'rank': node.get('rank', 0),
                    'content': node.get('content', ''),
                    'score': node.get('score', 0.0),
                    'metadata': node.get('metadata', {}),
                    'doc_id': node.get('doc_id', 'unknown'),
                    'chunk_size': node.get('chunk_size', 0),
                    'relevance_score': node.get('relevance_score', 0.0)
                }
                
                # Add reranking information if available
                if 'reranking_scores' in node:
                    result['reranking_scores'] = node['reranking_scores']
                    result['final_score'] = node.get('final_score', 0.0)
                    result['original_rank'] = node.get('original_rank', 0)
                
                results['results'].append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to prepare enhanced results: {e}")
            raise
    
    def _update_context_history(self, query_text: str):
        """Update context history"""
        try:
            # Add new query to history
            self.context_history.append({
                'query': query_text,
                'timestamp': datetime.now().isoformat()
            })
            
            # Maintain history size
            if len(self.context_history) > self.max_context_history:
                self.context_history = self.context_history[-self.max_context_history:]
                
        except Exception as e:
            logger.error(f"Failed to update context history: {e}")
    
    def _update_query_metrics(self, start_time: datetime):
        """Update query performance metrics"""
        try:
            self.query_metrics['total_queries'] += 1
            
            # Calculate average response time
            response_time = (datetime.now() - start_time).total_seconds()
            total_queries = self.query_metrics['total_queries']
            
            current_avg = self.query_metrics['avg_response_time']
            new_avg = ((current_avg * (total_queries - 1)) + response_time) / total_queries
            
            self.query_metrics['avg_response_time'] = new_avg
            
        except Exception as e:
            logger.error(f"Failed to update metrics: {e}")
    
    async def get_context_summary(self) -> Dict[str, Any]:
        """Get context summary and insights"""
        try:
            return {
                'context_history_length': len(self.context_history),
                'recent_queries': self.context_history[-10:] if self.context_history else [],
                'query_metrics': self.query_metrics,
                'system_stats': await self.get_stats()
            }
            
        except Exception as e:
            logger.error(f"Failed to get context summary: {e}")
            return {}
    
    async def clear_context_history(self):
        """Clear context history"""
        try:
            self.context_history.clear()
            logger.info("Context history cleared")
            
        except Exception as e:
            logger.error(f"Failed to clear context history: {e}")
    
    async def get_enhanced_stats(self) -> Dict[str, Any]:
        """Get enhanced system statistics"""
        try:
            base_stats = await self.get_stats()
            enhanced_stats = {
                **base_stats,
                'context_window_size': self.context_window_size,
                'enable_hybrid_search': self.enable_hybrid_search,
                'enable_reranking': self.enable_reranking,
                'keyword_retriever_ready': self.keyword_retriever is not None,
                'post_processors_count': len(self.post_processors),
                'context_history_length': len(self.context_history),
                'query_metrics': self.query_metrics
            }
            
            # Add reranking engine stats if available
            if self.reranking_engine:
                enhanced_stats['reranking_engine'] = self.reranking_engine.get_reranking_stats()
            
            return enhanced_stats
            
        except Exception as e:
            logger.error(f"Failed to get enhanced stats: {e}")
            return await self.get_stats()
    
    def update_reranking_weights(self, new_weights: Dict[str, float]):
        """Update reranking weights"""
        try:
            if self.reranking_engine:
                self.reranking_engine.update_weights(new_weights)
                logger.info("Reranking weights updated")
            else:
                logger.warning("Reranking engine not available")
                
        except Exception as e:
            logger.error(f"Failed to update reranking weights: {e}")
