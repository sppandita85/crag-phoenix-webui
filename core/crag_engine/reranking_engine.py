#!/usr/bin/env python3
"""
Reranking Engine - Advanced Result Reranking for CRAG System
Implements multiple reranking strategies to improve result relevance
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class RerankingEngine:
    """
    Advanced reranking engine for CRAG results
    Implements multiple reranking strategies
    """
    
    def __init__(self, 
                 enable_tfidf_reranking: bool = True,
                 enable_content_analysis: bool = True,
                 enable_metadata_boost: bool = True,
                 enable_freshness_boost: bool = True,
                 enable_length_penalty: bool = True):
        """
        Initialize Reranking Engine
        
        Args:
            enable_tfidf_reranking: Use TF-IDF based reranking
            enable_content_analysis: Analyze content quality and relevance
            enable_metadata_boost: Boost results based on metadata
            enable_freshness_boost: Boost newer documents
            enable_length_penalty: Penalize very short or very long chunks
        """
        self.enable_tfidf_reranking = enable_tfidf_reranking
        self.enable_content_analysis = enable_content_analysis
        self.enable_metadata_boost = enable_metadata_boost
        self.enable_freshness_boost = enable_freshness_boost
        self.enable_length_penalty = enable_length_penalty
        
        # TF-IDF vectorizer for content analysis
        self.tfidf_vectorizer = None
        if self.enable_tfidf_reranking:
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=1000,
                stop_words='english',
                ngram_range=(1, 2)
            )
        
        # Reranking weights
        self.weights = {
            'original_score': 0.3,
            'tfidf_similarity': 0.25,
            'content_quality': 0.2,
            'metadata_boost': 0.15,
            'freshness_boost': 0.1
        }
        
        logger.info("Reranking Engine initialized")
    
    def rerank_results(self, 
                      query_text: str, 
                      results: List[Dict[str, Any]], 
                      query_context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Rerank search results using multiple strategies
        
        Args:
            query_text: Original query text
            results: List of search results to rerank
            query_context: Additional query context (optional)
            
        Returns:
            Reranked results with new scores and ranking
        """
        try:
            if not results:
                return results
            
            logger.info(f"Reranking {len(results)} results")
            
            # Prepare results for reranking
            prepared_results = self._prepare_results_for_reranking(results)
            
            # Calculate reranking scores
            reranked_results = []
            for result in prepared_results:
                # Calculate individual component scores
                scores = self._calculate_component_scores(query_text, result, query_context)
                
                # Calculate weighted final score
                final_score = self._calculate_final_score(scores)
                
                # Update result with new scores
                reranked_result = {
                    **result,
                    'reranking_scores': scores,
                    'final_score': final_score,
                    'original_rank': result.get('rank', 0)
                }
                reranked_results.append(reranked_result)
            
            # Sort by final score (descending)
            reranked_results.sort(key=lambda x: x['final_score'], reverse=True)
            
            # Update ranks
            for i, result in enumerate(reranked_results):
                result['rank'] = i + 1
            
            logger.info(f"Reranking completed. Top result score: {reranked_results[0]['final_score']:.4f}")
            return reranked_results
            
        except Exception as e:
            logger.error(f"Reranking failed: {e}")
            # Return original results if reranking fails
            return results
    
    def _prepare_results_for_reranking(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Prepare results for reranking analysis"""
        prepared = []
        
        for result in results:
            # Extract text content
            content = result.get('content', '')
            
            # Calculate basic metrics
            word_count = len(content.split())
            char_count = len(content)
            
            # Extract metadata
            metadata = result.get('metadata', {})
            
            # Prepare result for analysis
            prepared_result = {
                **result,
                'word_count': word_count,
                'char_count': char_count,
                'metadata': metadata,
                'content_clean': self._clean_text(content)
            }
            prepared.append(prepared_result)
        
        return prepared
    
    def _calculate_component_scores(self, 
                                  query_text: str, 
                                  result: Dict[str, Any], 
                                  query_context: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
        """Calculate individual component scores for reranking"""
        scores = {}
        
        # Original similarity score (normalized to 0-1)
        original_score = result.get('score', 0.0)
        scores['original_score'] = min(max(original_score, 0.0), 1.0)
        
        # TF-IDF similarity score
        if self.enable_tfidf_reranking:
            scores['tfidf_similarity'] = self._calculate_tfidf_similarity(query_text, result)
        else:
            scores['tfidf_similarity'] = 0.0
        
        # Content quality score
        if self.enable_content_analysis:
            scores['content_quality'] = self._calculate_content_quality(result)
        else:
            scores['content_quality'] = 0.0
        
        # Metadata boost score
        if self.enable_metadata_boost:
            scores['metadata_boost'] = self._calculate_metadata_boost(result, query_context)
        else:
            scores['metadata_boost'] = 0.0
        
        # Freshness boost score
        if self.enable_freshness_boost:
            scores['freshness_boost'] = self._calculate_freshness_boost(result)
        else:
            scores['freshness_boost'] = 0.0
        
        return scores
    
    def _calculate_tfidf_similarity(self, query_text: str, result: Dict[str, Any]) -> float:
        """Calculate TF-IDF similarity between query and result"""
        try:
            if not self.tfidf_vectorizer:
                return 0.0
            
            # Prepare texts for TF-IDF
            texts = [query_text, result['content_clean']]
            
            # Fit and transform
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(texts)
            
            # Calculate cosine similarity
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            
            return float(similarity)
            
        except Exception as e:
            logger.warning(f"TF-IDF similarity calculation failed: {e}")
            return 0.0
    
    def _calculate_content_quality(self, result: Dict[str, Any]) -> float:
        """Calculate content quality score"""
        try:
            content = result['content_clean']
            word_count = result['word_count']
            char_count = result['char_count']
            
            # Length-based quality (optimal length range)
            if word_count < 10:
                length_score = 0.3  # Too short
            elif word_count < 50:
                length_score = 0.7  # Short but acceptable
            elif word_count < 200:
                length_score = 1.0  # Optimal length
            elif word_count < 500:
                length_score = 0.8  # Long but acceptable
            else:
                length_score = 0.5  # Too long
            
            # Content structure quality
            structure_score = self._analyze_content_structure(content)
            
            # Readability score
            readability_score = self._calculate_readability(content)
            
            # Combined quality score
            quality_score = (length_score * 0.4 + structure_score * 0.4 + readability_score * 0.2)
            
            return min(max(quality_score, 0.0), 1.0)
            
        except Exception as e:
            logger.warning(f"Content quality calculation failed: {e}")
            return 0.5
    
    def _analyze_content_structure(self, content: str) -> float:
        """Analyze content structure quality"""
        try:
            # Check for proper sentence structure
            sentences = re.split(r'[.!?]+', content)
            valid_sentences = [s.strip() for s in sentences if len(s.strip()) > 10]
            
            if not valid_sentences:
                return 0.3
            
            # Check for paragraph breaks
            paragraphs = content.split('\n\n')
            paragraph_score = min(len(paragraphs) / 3, 1.0)  # Normalize to 0-1
            
            # Check for bullet points or lists
            list_indicators = ['•', '-', '*', '1.', '2.', 'a.', 'b.']
            has_lists = any(indicator in content for indicator in list_indicators)
            list_score = 0.8 if has_lists else 0.5
            
            # Combined structure score
            structure_score = (len(valid_sentences) / max(len(sentences), 1) * 0.4 + 
                             paragraph_score * 0.3 + 
                             list_score * 0.3)
            
            return min(max(structure_score, 0.0), 1.0)
            
        except Exception as e:
            logger.warning(f"Content structure analysis failed: {e}")
            return 0.5
    
    def _calculate_readability(self, content: str) -> float:
        """Calculate basic readability score"""
        try:
            sentences = re.split(r'[.!?]+', content)
            words = content.split()
            
            if not sentences or not words:
                return 0.5
            
            # Average words per sentence
            avg_words_per_sentence = len(words) / len(sentences)
            
            # Simple readability scoring
            if avg_words_per_sentence < 10:
                readability = 0.9  # Easy to read
            elif avg_words_per_sentence < 20:
                readability = 0.7  # Moderate
            elif avg_words_per_sentence < 30:
                readability = 0.5  # Complex
            else:
                readability = 0.3  # Very complex
            
            return readability
            
        except Exception as e:
            logger.warning(f"Readability calculation failed: {e}")
            return 0.5
    
    def _calculate_metadata_boost(self, result: Dict[str, Any], query_context: Optional[Dict[str, Any]] = None) -> float:
        """Calculate metadata-based boost score"""
        try:
            metadata = result.get('metadata', {})
            boost_score = 0.5  # Base score
            
            # Document type boost
            doc_type = metadata.get('type', '').lower()
            if doc_type in ['research', 'paper', 'article']:
                boost_score += 0.2
            elif doc_type in ['manual', 'guide', 'tutorial']:
                boost_score += 0.1
            
            # Source quality boost
            source = metadata.get('source', '').lower()
            if source in ['academic', 'research', 'official']:
                boost_score += 0.15
            elif source in ['verified', 'trusted']:
                boost_score += 0.1
            
            # Topic relevance boost
            topic = metadata.get('topic', '').lower()
            if query_context and 'topics' in query_context:
                query_topics = query_context['topics']
                if any(t in topic for t in query_topics):
                    boost_score += 0.1
            
            # Language boost (if specified)
            language = metadata.get('language', 'en')
            if language == 'en':  # Assuming English is preferred
                boost_score += 0.05
            
            return min(max(boost_score, 0.0), 1.0)
            
        except Exception as e:
            logger.warning(f"Metadata boost calculation failed: {e}")
            return 0.5
    
    def _calculate_freshness_boost(self, result: Dict[str, Any]) -> float:
        """Calculate freshness-based boost score"""
        try:
            # Extract timestamp from metadata or use current time
            timestamp_str = result.get('metadata', {}).get('created_at', '')
            
            if not timestamp_str:
                return 0.5  # Default score if no timestamp
            
            try:
                # Parse timestamp
                if 'T' in timestamp_str:
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                else:
                    timestamp = datetime.fromisoformat(timestamp_str)
                
                # Calculate days since creation
                days_old = (datetime.now() - timestamp).days
                
                # Freshness scoring (newer = higher score)
                if days_old < 7:
                    freshness = 1.0  # Very recent
                elif days_old < 30:
                    freshness = 0.9  # Recent
                elif days_old < 90:
                    freshness = 0.8  # Moderately recent
                elif days_old < 365:
                    freshness = 0.7  # Within a year
                else:
                    freshness = 0.5  # Older
                
                return freshness
                
            except ValueError:
                return 0.5  # Default if timestamp parsing fails
                
        except Exception as e:
            logger.warning(f"Freshness boost calculation failed: {e}")
            return 0.5
    
    def _calculate_final_score(self, component_scores: Dict[str, float]) -> float:
        """Calculate final weighted score from component scores"""
        try:
            final_score = 0.0
            
            for component, weight in self.weights.items():
                score = component_scores.get(component, 0.0)
                final_score += score * weight
            
            return min(max(final_score, 0.0), 1.0)
            
        except Exception as e:
            logger.error(f"Final score calculation failed: {e}")
            return 0.5
    
    def _clean_text(self, text: str) -> str:
        """Clean text for analysis"""
        try:
            # Remove extra whitespace
            cleaned = re.sub(r'\s+', ' ', text.strip())
            
            # Remove special characters but keep basic punctuation
            cleaned = re.sub(r'[^\w\s\.\,\!\?\-\:\;\(\)]', '', cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.warning(f"Text cleaning failed: {e}")
            return text
    
    def update_weights(self, new_weights: Dict[str, float]):
        """Update reranking weights"""
        try:
            # Validate weights
            total_weight = sum(new_weights.values())
            if abs(total_weight - 1.0) > 0.01:
                logger.warning(f"Weights don't sum to 1.0: {total_weight}")
            
            self.weights.update(new_weights)
            logger.info(f"Reranking weights updated: {new_weights}")
            
        except Exception as e:
            logger.error(f"Failed to update weights: {e}")
    
    def get_reranking_stats(self) -> Dict[str, Any]:
        """Get reranking engine statistics"""
        return {
            'enabled_features': {
                'tfidf_reranking': self.enable_tfidf_reranking,
                'content_analysis': self.enable_content_analysis,
                'metadata_boost': self.enable_metadata_boost,
                'freshness_boost': self.enable_freshness_boost,
                'length_penalty': self.enable_length_penalty
            },
            'current_weights': self.weights,
            'tfidf_vectorizer_ready': self.tfidf_vectorizer is not None
        }
