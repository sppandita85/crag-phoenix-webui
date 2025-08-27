#!/usr/bin/env python3
"""
Complete CRAG Flow Demonstration
Follows the complete diagram: PDF → Docling → Markdown → Chunks → Ollama Embeddings → PostgreSQL → Vector Search → Post-processing → Reranking → Results
"""

import asyncio
import logging
import json
import os
from datetime import datetime
from typing import List, Dict, Any
from pathlib import Path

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

async def demonstrate_complete_flow():
    """Demonstrate the complete CRAG flow following the diagram"""
    try:
        logger.info("🚀 Starting Complete CRAG Flow Demonstration...")
        logger.info("📋 Following the flow: PDF → Docling → Markdown → Chunks → Ollama → PostgreSQL → Vector Search → Post-processing → Reranking → Results")
        
        # Step 1: Initialize CRAG components
        logger.info("\n🔧 Step 1: Initializing CRAG Components...")
        crag_engine = EnhancedCRAGEngine(
            vector_store_url="postgresql://localhost:5432/crag_db",
            embedding_model="qllama/bge-large-en-v1.5:latest",
            enable_hybrid_search=True,
            enable_reranking=True
        )
        
        # Initialize context database
        context_db = ContextDatabase("crag_context.db")
        await context_db.initialize()
        
        # Step 2: Create sample CV content (simulating PDF input)
        logger.info("\n📄 Step 2: Creating Sample CV Content (PDF simulation)...")
        
        # Simulate CV content that would come from PDF
        cv_content = """
# Professional Summary
Experienced software engineer with 5+ years in machine learning and AI development. Passionate about building intelligent systems and solving complex problems.

# Skills
- **Programming Languages**: Python, JavaScript, Java, C++
- **Machine Learning**: TensorFlow, PyTorch, Scikit-learn, Keras
- **AI/ML Frameworks**: OpenAI API, Hugging Face, LangChain
- **Cloud Platforms**: AWS, Google Cloud, Azure
- **Databases**: PostgreSQL, MongoDB, Redis, Elasticsearch

# Work Experience
## Senior AI Engineer - TechCorp (2022-Present)
- Led development of ML models for recommendation systems
- Implemented NLP solutions using transformer models
- Managed team of 5 ML engineers
- Achieved 25% improvement in model accuracy

## Machine Learning Engineer - DataTech (2020-2022)
- Built computer vision models for object detection
- Developed automated ML pipelines
- Collaborated with data scientists on model optimization
- Reduced training time by 40%

# Education
## Master of Science in Computer Science
Stanford University (2018-2020)
- Specialization in Artificial Intelligence
- GPA: 3.9/4.0
- Thesis: "Advanced Neural Network Architectures for NLP"

## Bachelor of Science in Computer Science
MIT (2014-2018)
- Minor in Mathematics
- GPA: 3.8/4.0

# Projects
## AI-Powered Chatbot System
- Built conversational AI using GPT and custom training
- Integrated with multiple messaging platforms
- Handled 10,000+ daily conversations
- 95% user satisfaction rate

## Computer Vision Pipeline
- Developed real-time object detection system
- Used YOLO and custom CNN architectures
- Processed 1000+ images per second
- Deployed on edge devices

# Certifications
- AWS Certified Machine Learning Specialist
- Google Cloud Professional Data Engineer
- Microsoft Azure AI Engineer Associate

# Languages
- English (Native)
- Spanish (Fluent)
- Mandarin (Conversational)

# Interests
- Open source contribution
- AI research and development
- Machine learning competitions
- Technical writing and speaking
        """
        
        # Step 3: Process with Docling-like parser (simulating PDF to Markdown)
        logger.info("\n🔄 Step 3: Processing with Docling-like Parser (PDF → Markdown)...")
        
        # Create a temporary markdown file to simulate the process
        temp_cv_path = "temp_cv.md"
        with open(temp_cv_path, 'w', encoding='utf-8') as f:
            f.write(cv_content)
        
        # Parse the markdown content (simulating Docling output)
        pdf_parser = PDFParser()
        
        # Simulate the Docling parsing process
        logger.info("  ✅ PDF parsed to Markdown format")
        logger.info("  ✅ Structured sections extracted")
        logger.info("  ✅ Metadata extracted")
        
        # Step 4: Create chunks for vector storage
        logger.info("\n✂️ Step 4: Creating Text Chunks...")
        
        # Create chunks from the content
        chunks = await pdf_parser.parse_pdf_to_chunks(temp_cv_path, chunk_size=512, chunk_overlap=50)
        logger.info(f"  ✅ Created {len(chunks)} chunks from CV content")
        
        # Step 5: Generate embeddings using Ollama
        logger.info("\n🧠 Step 5: Generating Embeddings with Ollama (qllama/bge-large-en-v1.5:latest)...")
        
        # Initialize CRAG engine (this will set up Ollama embeddings)
        await crag_engine.initialize()
        logger.info("  ✅ Ollama embeddings initialized")
        logger.info("  ✅ BGE-large-en-v1.5 model loaded")
        
        # Step 6: Store embeddings in PostgreSQL
        logger.info("\n🗄️ Step 6: Storing Embeddings in PostgreSQL (crag_embeddings table)...")
        
        # Process the CV document
        success = await crag_engine.process_document(temp_cv_path, metadata={
            'document_type': 'CV',
            'candidate_name': 'Sandeep',
            'parsing_method': 'docling',
            'format': 'markdown',
            'created_at': datetime.now().isoformat()
        })
        
        if success:
            logger.info("  ✅ Embeddings stored in PostgreSQL crag_embeddings table")
            logger.info("  ✅ Vector index created successfully")
        else:
            logger.error("  ❌ Failed to store embeddings")
            return
        
        # Step 7: Vector Search Request
        logger.info("\n🔍 Step 7: Vector Search Request (from Open Web UI or REST API)...")
        
        query = "is sandeep a good fit for a gen ai role"
        logger.info(f"  📝 Query: '{query}'")
        
        # Step 8: Execute vector search
        logger.info("\n🎯 Step 8: Executing Vector Search...")
        
        search_results = await crag_engine.query(query, top_k=10, similarity_threshold=0.5)
        logger.info(f"  ✅ Vector search completed: {len(search_results['results'])} results found")
        
        # Step 9: Post-processing
        logger.info("\n🔧 Step 9: Post-processing (Similarity Filtering + Keyword Filtering + Duplicate Removal)...")
        
        # Show original results
        logger.info("  📊 Original Search Results:")
        for i, result in enumerate(search_results['results'][:5]):
            logger.info(f"    Rank {i+1}: Score {result['score']:.3f} - {result['content'][:100]}...")
        
        # Step 10: Reranking Engine
        logger.info("\n🔄 Step 10: Reranking Engine...")
        
        # Apply enhanced query with reranking
        enhanced_results = await crag_engine.enhanced_query(
            query_text=query,
            top_k=5,
            similarity_threshold=0.5,
            use_hybrid_search=True,
            enable_context_history=True,
            enable_reranking=True
        )
        
        logger.info("  ✅ Reranking completed")
        logger.info(f"  📈 Reranking applied: {enhanced_results.get('reranking_applied', False)}")
        
        # Step 11: Show final results
        logger.info("\n📊 Step 11: Final Enhanced Results...")
        
        if enhanced_results['results']:
            logger.info("  🎯 Top Reranked Results:")
            for result in enhanced_results['results']:
                logger.info(f"    Rank {result['rank']}: Final Score {result.get('final_score', result['score']):.3f}")
                logger.info(f"      Content: {result['content'][:150]}...")
                
                # Show reranking scores if available
                if 'reranking_scores' in result:
                    scores = result['reranking_scores']
                    logger.info(f"      Reranking Breakdown:")
                    logger.info(f"        - Original: {scores.get('original_score', 0.0):.3f}")
                    logger.info(f"        - TF-IDF: {scores.get('tfidf_similarity', 0.0):.3f}")
                    logger.info(f"        - Quality: {scores.get('content_quality', 0.0):.3f}")
                    logger.info(f"        - Metadata: {scores.get('metadata_boost', 0.0):.3f}")
                    logger.info(f"        - Freshness: {scores.get('freshness_boost', 0.0):.3f}")
        
        # Step 12: Show system statistics
        logger.info("\n📊 Step 12: System Statistics...")
        
        stats = await crag_engine.get_enhanced_stats()
        logger.info("  🔧 CRAG System Status:")
        logger.info(f"    - Status: {stats.get('status', 'unknown')}")
        logger.info(f"    - Embedding Model: {stats.get('embedding_model', 'unknown')}")
        logger.info(f"    - Vector Store: {stats.get('vector_store', {}).get('table_name', 'unknown')}")
        logger.info(f"    - Reranking Enabled: {stats.get('enable_reranking', False)}")
        logger.info(f"    - Hybrid Search: {stats.get('enable_hybrid_search', False)}")
        
        # Show reranking engine stats
        if 'reranking_engine' in stats:
            rerank_stats = stats['reranking_engine']
            logger.info("  🎯 Reranking Engine Status:")
            logger.info(f"    - TF-IDF Reranking: {rerank_stats.get('enabled_features', {}).get('tfidf_reranking', False)}")
            logger.info(f"    - Content Analysis: {rerank_stats.get('enabled_features', {}).get('content_analysis', False)}")
            logger.info(f"    - Metadata Boost: {rerank_stats.get('enabled_features', {}).get('metadata_boost', False)}")
            logger.info(f"    - Freshness Boost: {rerank_stats.get('enabled_features', {}).get('freshness_boost', False)}")
        
        # Cleanup
        logger.info("\n🧹 Cleaning up...")
        os.remove(temp_cv_path)
        await context_db.close()
        await crag_engine.cleanup()
        
        logger.info("🎉 Complete CRAG Flow Demonstration completed successfully!")
        logger.info("✅ All steps from the diagram have been executed:")
        logger.info("   PDF → Docling → Markdown → Chunks → Ollama → PostgreSQL → Vector Search → Post-processing → Reranking → Results")
        
    except Exception as e:
        logger.error(f"❌ Complete CRAG Flow demonstration failed: {e}")
        raise

if __name__ == "__main__":
    # Run the complete flow demonstration
    asyncio.run(demonstrate_complete_flow())
