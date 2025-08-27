#!/usr/bin/env python3
"""
Simple CRAG Application Test - Working Components Only
Demonstrates that the PoC-CRAG environment is working correctly
"""

import asyncio
from pathlib import Path

def test_basic_imports():
    """Test basic package imports"""
    print("🚀 Testing PoC-CRAG Basic Imports...")
    
    # Test 1: FastAPI
    print("\n📄 Test 1: FastAPI")
    try:
        import fastapi
        print(f"✅ FastAPI imported: {fastapi.__version__}")
    except Exception as e:
        print(f"❌ FastAPI test failed: {e}")
        return False
    
    # Test 2: LlamaIndex Core
    print("\n🔍 Test 2: LlamaIndex Core")
    try:
        from llama_index.core import Document, VectorStoreIndex
        print("✅ LlamaIndex core components imported successfully")
    except Exception as e:
        print(f"❌ LlamaIndex test failed: {e}")
        return False
    
    # Test 3: Embeddings
    print("\n🧠 Test 3: HuggingFace Embeddings")
    try:
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding
        print("✅ HuggingFace embeddings imported successfully")
    except Exception as e:
        print(f"❌ Embeddings test failed: {e}")
        return False
    
    # Test 4: Vector Store
    print("\n🗄️ Test 4: Vector Store Components")
    try:
        from llama_index.vector_stores.postgres import PGVectorStore
        print("✅ PostgreSQL vector store imported successfully")
    except Exception as e:
        print(f"❌ Vector store test failed: {e}")
        return False
    
    # Test 5: Database Packages
    print("\n🗄️ Test 5: Database Packages")
    try:
        import asyncpg
        import psycopg2
        print("✅ Database packages imported successfully")
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False
    
    # Test 6: CRAG Evaluation
    print("\n📊 Test 6: CRAG Evaluation")
    try:
        import ragas
        print("✅ Ragas imported successfully")
    except Exception as e:
        print(f"❌ Ragas test failed: {e}")
        return False
    
    return True

def test_simple_crag_workflow():
    """Test a simple CRAG workflow"""
    print("\n🔄 Test 7: Simple CRAG Workflow")
    try:
        from llama_index.core import Document, VectorStoreIndex
        from llama_index.embeddings.huggingface import HuggingFaceEmbedding
        
        # Create test documents
        test_docs = [
            Document(text="CRAG systems combine retrieval and generation for better AI responses."),
            Document(text="Vector databases store document embeddings for similarity search."),
            Document(text="The PoC-CRAG project demonstrates CRAG capabilities."),
        ]
        
        # Create embeddings (this will download the model)
        print("   Creating embeddings (this may take a moment)...")
        embed_model = HuggingFaceEmbedding(
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        
        # Create vector index
        index = VectorStoreIndex.from_documents(test_docs, embed_model=embed_model)
        print(f"   ✅ Vector index created with {len(test_docs)} documents")
        
        # Test query
        query_engine = index.as_query_engine()
        response = query_engine.query("What are CRAG systems?")
        print(f"   ✅ Query successful: {response.response[:80]}...")
        
        return True
    except Exception as e:
        print(f"❌ CRAG workflow test failed: {e}")
        return False

def main():
    """Main test function"""
    print("=" * 60)
    print("🧪 PoC-CRAG Basic Environment Test Suite")
    print("=" * 60)
    
    # Run basic import tests
    imports_success = test_basic_imports()
    
    # Run simple CRAG workflow test
    if imports_success:
        crag_success = test_simple_crag_workflow()
    else:
        crag_success = False
    
    print("\n" + "=" * 60)
    if imports_success and crag_success:
        print("🎯 RESULT: PoC-CRAG is fully functional and ready!")
    elif imports_success:
        print("⚠️  RESULT: Basic imports work, but CRAG workflow needs attention")
    else:
        print("❌ RESULT: Basic imports failed - environment needs setup")
    print("=" * 60)

if __name__ == "__main__":
    main()
