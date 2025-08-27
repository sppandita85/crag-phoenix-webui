#!/usr/bin/env python3
"""
Simple CRAG Application Test
Demonstrates that the PoC-CRAG environment is working correctly
"""

import asyncio
from pathlib import Path
from llama_index.core import Document as LlamaDocument
from llama_index.core import VectorStoreIndex
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.postgres import PGVectorStore
import asyncpg
import os

async def test_crag_environment():
    """Test basic CRAG functionality"""
    print("🚀 Testing PoC-CRAG CRAG Environment...")
    
    # Test 1: Document Processing
    print("\n📄 Test 1: Document Processing")
    try:
        # Create a simple test document
        test_content = "This is a test document for the PoC-CRAG project. It contains information about CRAG systems."
        llama_doc = LlamaDocument(text=test_content)
        print(f"✅ LlamaIndex document created: {len(llama_doc.text)} characters")
        print(f"   Content preview: {llama_doc.text[:50]}...")
    except Exception as e:
        print(f"❌ Document processing test failed: {e}")
        return False
    
    # Test 2: LlamaIndex Core
    print("\n🔍 Test 2: LlamaIndex Core")
    try:
        # Create LlamaIndex document
        llama_doc = LlamaDocument(text=test_content)
        print(f"✅ LlamaIndex document created: {len(llama_doc.text)} characters")
    except Exception as e:
        print(f"❌ LlamaIndex test failed: {e}")
        return False
    
    # Test 3: Embeddings
    print("\n🧠 Test 3: HuggingFace Embeddings")
    try:
        # Use a lightweight embedding model
        embed_model = HuggingFaceEmbedding(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        embeddings = embed_model.get_text_embedding("Hello, CRAG world!")
        print(f"✅ Embeddings generated: {len(embeddings)} dimensions")
    except Exception as e:
        print(f"❌ Embeddings test failed: {e}")
        return False
    
    # Test 4: Vector Store (in-memory for testing)
    print("\n🗄️ Test 4: Vector Store Operations")
    try:
        # Create a simple in-memory index
        documents = [llama_doc]
        index = VectorStoreIndex.from_documents(documents, embed_model=embed_model)
        print(f"✅ Vector store index created with {len(documents)} documents")
        
        # Test basic query
        query_engine = index.as_query_engine()
        response = query_engine.query("What is this document about?")
        print(f"✅ Query test successful: {response.response[:100]}...")
    except Exception as e:
        print(f"❌ Vector store test failed: {e}")
        return False
    
    print("\n🎉 All CRAG tests passed successfully!")
    print("✅ PoC-CRAG environment is fully functional!")
    return True

async def test_database_connection():
    """Test database connectivity (optional)"""
    print("\n🗄️ Test 5: Database Connectivity (Optional)")
    try:
        # This would require a running PostgreSQL instance
        # For now, just test if the packages are available
        import psycopg2
        import asyncpg
        print("✅ Database packages available (psycopg2, asyncpg)")
        print("   Note: Actual database connection requires running PostgreSQL instance")
    except Exception as e:
        print(f"❌ Database test failed: {e}")

async def main():
    """Main test function"""
    print("=" * 60)
    print("🧪 PoC-CRAG CRAG Environment Test Suite")
    print("=" * 60)
    
    # Run basic CRAG tests
    success = await test_crag_environment()
    
    # Run optional database test
    await test_database_connection()
    
    print("\n" + "=" * 60)
    if success:
        print("🎯 RESULT: PoC-CRAG is ready for development!")
    else:
        print("⚠️  RESULT: Some tests failed - check the output above")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(main())
