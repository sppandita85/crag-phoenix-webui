#!/usr/bin/env python3
"""
Reranking Demonstration Script
Shows how the CRAG system reranks results for better relevance
"""

import asyncio
import logging
import json
from datetime import datetime
from typing import List, Dict, Any

# Import CRAG components
from core.crag_engine import EnhancedCRAGEngine
from core.crag_engine.context_database import ContextDatabase
from core.document_processor.pdf_parser import PDFParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def demonstrate_reranking():
    """Demonstrate the reranking functionality"""
    try:
        logger.info("🚀 Starting Reranking Demonstration...")
        
        # Initialize CRAG components
        crag_engine = EnhancedCRAGEngine(
            vector_store_url="postgresql://localhost:5432/crag_db",
            enable_hybrid_search=True,
            enable_reranking=True
        )
        
        # Initialize context database
        context_db = ContextDatabase("crag_context.db")
        await context_db.initialize()
        
        # Add sample documents with different characteristics
        documents = [
            {
                'content': """
                CRAG systems are advanced retrieval systems that combine context awareness with intelligent document processing.
                They provide enhanced search capabilities through multiple algorithms and sophisticated reranking techniques.
                Key benefits include improved relevance, better user experience, and intelligent result ordering.
                """,
                'metadata': {
                    'type': 'research',
                    'topic': 'CRAG systems',
                    'source': 'academic',
                    'created_at': datetime.now().isoformat()
                }
            },
            {
                'content': """
                Contextual retrieval is a fundamental concept in modern information systems.
                It involves understanding the context of user queries and maintaining conversation history.
                This approach leads to more relevant and personalized search results.
                """,
                'metadata': {
                    'type': 'article',
                    'topic': 'contextual retrieval',
                    'source': 'research',
                    'created_at': datetime.now().isoformat()
                }
            },
            {
                'content': """
                Reranking algorithms improve search result quality by analyzing multiple factors.
                They consider content quality, metadata relevance, and user context.
                Advanced reranking can significantly improve user satisfaction.
                """,
                'metadata': {
                    'type': 'tutorial',
                    'topic': 'reranking algorithms',
                    'source': 'verified',
                    'created_at': datetime.now().isoformat()
                }
            },
            {
                'content': """
                Document processing involves parsing, chunking, and analyzing text content.
                Quality analysis helps determine the relevance and usefulness of documents.
                Metadata extraction provides additional context for better retrieval.
                """,
                'metadata': {
                    'type': 'guide',
                    'topic': 'document processing',
                    'source': 'official',
                    'created_at': datetime.now().isoformat()
                }
            },
            {
                'content': """
                Machine learning models enhance search capabilities through pattern recognition.
                They learn from user interactions and improve over time.
                Integration with traditional search methods provides robust results.
                """,
                'metadata': {
                    'type': 'research',
                    'topic': 'machine learning',
                    'source': 'academic',
                    'created_at': datetime.now().isoformat()
                }
            }
        ]
        
        # Process documents
        logger.info("📚 Processing sample documents...")
        for i, doc in enumerate(documents):
            doc_id = f"demo_doc_{i+1}"
            success = await context_db.add_document(doc_id, doc['content'], doc['metadata'])
            
            if success:
                # Add context chunks
                chunks = [
                    {
                        'text': doc['content'][j:j+512],
                        'index': j // 512,
                        'metadata': {'chunk_type': 'demo', 'doc_id': doc_id}
                    }
                    for j in range(0, len(doc['content']), 512)
                ]
                await context_db.add_context_chunks(doc_id, chunks)
                logger.info(f"✅ Document {i+1} processed: {doc_id}")
        
        # Test queries to demonstrate reranking
        test_queries = [
            "What are the key features of CRAG systems?",
            "How does reranking improve search results?",
            "Explain contextual retrieval concepts",
            "What is document processing in search systems?"
        ]
        
        logger.info("🔍 Testing queries with reranking...")
        
        for query in test_queries:
            logger.info(f"\n📝 Query: {query}")
            
            # Simulate search results (in real system, these would come from vector search)
            # For demo purposes, we'll create mock results
            mock_results = [
                {
                    'rank': 1,
                    'content': documents[0]['content'],
                    'score': 0.85,
                    'metadata': documents[0]['metadata'],
                    'doc_id': 'demo_doc_1',
                    'chunk_size': len(documents[0]['content'])
                },
                {
                    'rank': 2,
                    'content': documents[1]['content'],
                    'score': 0.78,
                    'metadata': documents[1]['metadata'],
                    'doc_id': 'demo_doc_2',
                    'chunk_size': len(documents[1]['content'])
                },
                {
                    'rank': 3,
                    'content': documents[2]['content'],
                    'score': 0.72,
                    'metadata': documents[2]['metadata'],
                    'doc_id': 'demo_doc_3',
                    'chunk_size': len(documents[2]['content'])
                },
                {
                    'rank': 4,
                    'content': documents[3]['content'],
                    'score': 0.68,
                    'metadata': documents[3]['metadata'],
                    'doc_id': 'demo_doc_4',
                    'chunk_size': len(documents[3]['content'])
                },
                {
                    'rank': 5,
                    'content': documents[4]['content'],
                    'score': 0.65,
                    'metadata': documents[4]['metadata'],
                    'doc_id': 'demo_doc_5',
                    'chunk_size': len(documents[4]['content'])
                }
            ]
            
            # Show original ranking
            logger.info("📊 Original Ranking:")
            for result in mock_results:
                logger.info(f"  Rank {result['rank']}: Score {result['score']:.3f} - {result['doc_id']}")
            
            # Apply reranking
            if crag_engine.reranking_engine:
                logger.info("🔄 Applying Reranking...")
                
                # Prepare query context
                query_context = {
                    'topics': ['CRAG', 'search', 'retrieval'],
                    'query_length': len(query),
                    'query_complexity': 'moderate'
                }
                
                # Rerank results
                reranked_results = crag_engine.reranking_engine.rerank_results(
                    query, 
                    mock_results, 
                    query_context
                )
                
                # Show reranked results
                logger.info("📈 Reranked Results:")
                for result in reranked_results:
                    final_score = result.get('final_score', 0.0)
                    original_rank = result.get('original_rank', 0)
                    reranking_scores = result.get('reranking_scores', {})
                    
                    logger.info(f"  Rank {result['rank']}: Final Score {final_score:.3f} (was {original_rank})")
                    logger.info(f"    - Original: {reranking_scores.get('original_score', 0.0):.3f}")
                    logger.info(f"    - TF-IDF: {reranking_scores.get('tfidf_similarity', 0.0):.3f}")
                    logger.info(f"    - Quality: {reranking_scores.get('content_quality', 0.0):.3f}")
                    logger.info(f"    - Metadata: {reranking_scores.get('metadata_boost', 0.0):.3f}")
                    logger.info(f"    - Freshness: {reranking_scores.get('freshness_boost', 0.0):.3f}")
                
                # Show improvement
                if reranked_results:
                    original_top = mock_results[0]['score']
                    reranked_top = reranked_results[0]['final_score']
                    improvement = ((reranked_top - original_top) / original_top) * 100
                    logger.info(f"📈 Top result improvement: {improvement:+.1f}%")
            
            logger.info("-" * 60)
        
        # Show reranking engine statistics
        if crag_engine.reranking_engine:
            logger.info("📊 Reranking Engine Statistics:")
            stats = crag_engine.reranking_engine.get_reranking_stats()
            logger.info(json.dumps(stats, indent=2))
        
        # Cleanup
        await context_db.close()
        await crag_engine.cleanup()
        
        logger.info("🎉 Reranking demonstration completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Reranking demonstration failed: {e}")
        raise

if __name__ == "__main__":
    # Run the demonstration
    asyncio.run(demonstrate_reranking())
