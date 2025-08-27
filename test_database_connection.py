#!/usr/bin/env python3
"""
Test Database Connection and Populate crag_embeddings table
"""

import asyncio
import logging
import json
from datetime import datetime
from typing import List, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_database_connection():
    """Test PostgreSQL connection and populate table"""
    try:
        logger.info("🔌 Testing PostgreSQL Connection...")
        
        # Test connection
        import asyncpg
        
        # Connection parameters
        connection_string = "postgresql://localhost:5432/crag_db"
        
        # Connect to database
        conn = await asyncpg.connect(connection_string)
        logger.info("✅ Successfully connected to PostgreSQL database")
        
        # Check if table exists
        table_exists = await conn.fetchval(
            "SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = 'crag_embeddings')"
        )
        
        if table_exists:
            logger.info("✅ crag_embeddings table exists")
            
            # Check current row count
            row_count = await conn.fetchval("SELECT COUNT(*) FROM crag_embeddings")
            logger.info(f"📊 Current row count: {row_count}")
            
            # Insert sample data
            logger.info("📝 Inserting sample data...")
            
            # Sample CV content chunks
            sample_chunks = [
                {
                    'content': 'Experienced software engineer with 5+ years in machine learning and AI development.',
                    'metadata': {
                        'document_type': 'CV',
                        'section': 'summary',
                        'candidate_name': 'Sandeep',
                        'created_at': datetime.now().isoformat()
                    }
                },
                {
                    'content': 'Skills: Python, JavaScript, Java, C++, TensorFlow, PyTorch, Scikit-learn, Keras',
                    'metadata': {
                        'document_type': 'CV',
                        'section': 'skills',
                        'candidate_name': 'Sandeep',
                        'created_at': datetime.now().isoformat()
                    }
                },
                {
                    'content': 'Senior AI Engineer at TechCorp (2022-Present) - Led development of ML models for recommendation systems',
                    'metadata': {
                        'document_type': 'CV',
                        'section': 'experience',
                        'candidate_name': 'Sandeep',
                        'created_at': datetime.now().isoformat()
                    }
                },
                {
                    'content': 'Master of Science in Computer Science from Stanford University, Specialization in Artificial Intelligence',
                    'metadata': {
                        'document_type': 'CV',
                        'section': 'education',
                        'candidate_name': 'Sandeep',
                        'created_at': datetime.now().isoformat()
                    }
                },
                {
                    'content': 'AI-Powered Chatbot System - Built conversational AI using GPT and custom training, Handled 10,000+ daily conversations',
                    'metadata': {
                        'document_type': 'CV',
                        'section': 'projects',
                        'candidate_name': 'Sandeep',
                        'created_at': datetime.now().isoformat()
                    }
                }
            ]
            
            # Insert each chunk
            for i, chunk in enumerate(sample_chunks):
                # Create a dummy embedding vector (1024 dimensions of 0.1)
                # Format as string for pgvector: '[0.1, 0.1, 0.1, ...]'
                dummy_embedding = '[' + ','.join(['0.1'] * 1024) + ']'
                
                await conn.execute(
                    """
                    INSERT INTO crag_embeddings (content, metadata, embedding)
                    VALUES ($1, $2, $3::vector)
                    """,
                    chunk['content'],
                    json.dumps(chunk['metadata']),
                    dummy_embedding
                )
                logger.info(f"  ✅ Inserted chunk {i+1}: {chunk['content'][:50]}...")
            
            # Check final row count
            final_count = await conn.fetchval("SELECT COUNT(*) FROM crag_embeddings")
            logger.info(f"📊 Final row count: {final_count}")
            
            # Show sample data
            logger.info("📋 Sample data from table:")
            rows = await conn.fetch("SELECT id, content, metadata FROM crag_embeddings LIMIT 3")
            for row in rows:
                logger.info(f"  ID {row['id']}: {row['content'][:80]}...")
                logger.info(f"    Metadata: {row['metadata']}")
            
        else:
            logger.error("❌ crag_embeddings table does not exist")
        
        # Close connection
        await conn.close()
        logger.info("🔌 Database connection closed")
        
    except Exception as e:
        logger.error(f"❌ Database connection test failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(test_database_connection())
