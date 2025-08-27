#!/usr/bin/env python3
"""
Main CRAG Application - Complete Contextual Retrieval Augmented Generation System
Demonstrates the full CRAG system functionality
"""

import asyncio
import logging
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

# Import CRAG components
from core.crag_engine import CRAGEngine, EnhancedCRAGEngine
from core.crag_engine.context_database import ContextDatabase
from core.document_processor.pdf_parser import PDFParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crag_system.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CRAGApplication:
    """
    Main CRAG Application
    Orchestrates all CRAG components and provides high-level interface
    """
    
    def __init__(self, 
                 config_path: Optional[str] = None,
                 enable_enhanced_features: bool = True):
        """
        Initialize CRAG Application
        
        Args:
            config_path: Path to configuration file
            enable_enhanced_features: Enable enhanced CRAG features
        """
        self.config_path = config_path
        self.enable_enhanced_features = enable_enhanced_features
        
        # Initialize components
        self.crag_engine: Optional[EnhancedCRAGEngine] = None
        self.context_db: Optional[ContextDatabase] = None
        self.pdf_parser: Optional[PDFParser] = None
        
        # Application state
        self.initialized = False
        self.session_id = None
        
        logger.info("CRAG Application initialized")
    
    async def initialize(self):
        """Initialize all CRAG components"""
        try:
            logger.info("Initializing CRAG Application...")
            
            # Initialize PDF parser
            self.pdf_parser = PDFParser(
                extract_images=False,
                extract_tables=True,
                extract_headers=True
            )
            logger.info("✅ PDF Parser initialized")
            
            # Initialize context database
            self.context_db = ContextDatabase("crag_context.db")
            await self.context_db.initialize()
            logger.info("✅ Context Database initialized")
            
            # Initialize CRAG engine
            if self.enable_enhanced_features:
                self.crag_engine = EnhancedCRAGEngine(
                    vector_store_url="postgresql://localhost:5432/crag_db",
                    enable_hybrid_search=True,
                    enable_reranking=True,
                    context_window_size=4096
                )
                logger.info("✅ Enhanced CRAG Engine initialized")
            else:
                self.crag_engine = CRAGEngine(
                    vector_store_url="postgresql://localhost:5432/crag_db"
                )
                logger.info("✅ Basic CRAG Engine initialized")
            
            # Generate session ID
            self.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            self.initialized = True
            logger.info("🎉 CRAG Application initialization completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize CRAG Application: {e}")
            return False
    
    async def process_document(self, 
                             content: str, 
                             metadata: Optional[Dict[str, Any]] = None,
                             doc_id: Optional[str] = None) -> str:
        """
        Process and index a document
        
        Args:
            content: Document content
            metadata: Document metadata
            doc_id: Optional document ID
            
        Returns:
            Document ID
        """
        try:
            if not self.initialized:
                raise RuntimeError("CRAG Application not initialized")
            
            logger.info(f"Processing document: {doc_id or 'auto-generated'}")
            
            # Add to context database
            if not doc_id:
                doc_id = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            success = await self.context_db.add_document(doc_id, content, metadata)
            if not success:
                raise RuntimeError("Failed to store document in context database")
            
            # Add context chunks
            chunks = [
                {
                    'text': content[i:i+512],
                    'index': i // 512,
                    'metadata': {'chunk_type': 'text', 'session_id': self.session_id}
                }
                for i in range(0, len(content), 512)
            ]
            
            await self.context_db.add_context_chunks(doc_id, chunks)
            logger.info(f"✅ Document processed: {doc_id} ({len(chunks)} chunks)")
            
            # Add to CRAG engine if available
            if self.crag_engine:
                try:
                    await self.crag_engine.process_document(content, metadata, doc_id)
                    logger.info(f"✅ Document indexed in CRAG engine: {doc_id}")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to index in CRAG engine: {e}")
            
            return doc_id
            
        except Exception as e:
            logger.error(f"❌ Document processing failed: {e}")
            raise
    
    async def process_pdf(self, pdf_path: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """
        Process a PDF document
        
        Args:
            pdf_path: Path to PDF file
            metadata: Additional metadata
            
        Returns:
            Document ID
        """
        try:
            if not self.initialized:
                raise RuntimeError("CRAG Application not initialized")
            
            logger.info(f"Processing PDF: {pdf_path}")
            
            # Parse PDF
            pdf_data = self.pdf_parser.parse_pdf(pdf_path)
            
            # Extract text content
            text_content = ""
            for page in pdf_data.get('text_content', []):
                text_content += page.get('full_text', '') + "\n"
            
            # Prepare metadata
            doc_metadata = metadata or {}
            doc_metadata.update({
                'original_filename': Path(pdf_path).name,
                'file_size': pdf_data.get('file_size', 0),
                'page_count': pdf_data.get('total_pages', 0),
                'parsed_at': pdf_data.get('parsed_at'),
                'file_type': 'PDF',
                'session_id': self.session_id
            })
            
            # Process document
            doc_id = await self.process_document(text_content, doc_metadata)
            
            logger.info(f"✅ PDF processed successfully: {doc_id}")
            return doc_id
            
        except Exception as e:
            logger.error(f"❌ PDF processing failed: {e}")
            raise
    
    async def query_documents(self, 
                            query_text: str, 
                            top_k: int = 5,
                            similarity_threshold: float = 0.7,
                            use_enhanced_search: bool = True) -> Dict[str, Any]:
        """
        Query documents in the CRAG system
        
        Args:
            query_text: Query text
            top_k: Number of top results
            similarity_threshold: Minimum similarity score
            use_enhanced_search: Use enhanced search features
            
        Returns:
            Query results
        """
        try:
            if not self.initialized:
                raise RuntimeError("CRAG Application not initialized")
            
            logger.info(f"Querying documents: '{query_text}'")
            
            # Perform query
            if use_enhanced_search and isinstance(self.crag_engine, EnhancedCRAGEngine):
                results = await self.crag_engine.enhanced_query(
                    query_text,
                    top_k,
                    similarity_threshold
                )
                search_type = "enhanced"
            elif self.crag_engine:
                results = await self.crag_engine.query(
                    query_text,
                    top_k,
                    similarity_threshold
                )
                search_type = "basic"
            else:
                # Fallback to context database only
                results = await self._fallback_query(query_text, top_k)
                search_type = "fallback"
            
            # Add to query history
            await self.context_db.add_query_history(
                query_text,
                results.get('total_results', 0),
                results.get('processing_time_ms', 0.0)
            )
            
            # Add search type to results
            results['search_type'] = search_type
            results['session_id'] = self.session_id
            
            logger.info(f"✅ Query completed: {results.get('total_results', 0)} results")
            return results
            
        except Exception as e:
            logger.error(f"❌ Query failed: {e}")
            raise
    
    async def _fallback_query(self, query_text: str, top_k: int) -> Dict[str, Any]:
        """Fallback query using only context database"""
        try:
            # Simple keyword-based search
            suggestions = await self.context_db.get_query_suggestions(query_text, top_k)
            
            results = {
                'query': query_text,
                'timestamp': datetime.now().isoformat(),
                'search_type': 'fallback',
                'total_results': len(suggestions),
                'processing_time_ms': 0.0,
                'results': []
            }
            
            for i, suggestion in enumerate(suggestions):
                result = {
                    'rank': i + 1,
                    'content': suggestion,
                    'score': 0.5,  # Default score for fallback
                    'metadata': {'source': 'query_history'},
                    'doc_id': 'unknown'
                }
                results['results'].append(result)
            
            return results
            
        except Exception as e:
            logger.error(f"Fallback query failed: {e}")
            return {
                'query': query_text,
                'timestamp': datetime.now().isoformat(),
                'search_type': 'fallback',
                'total_results': 0,
                'processing_time_ms': 0.0,
                'results': []
            }
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        try:
            if not self.initialized:
                return {'status': 'not_initialized'}
            
            status = {
                'status': 'running',
                'timestamp': datetime.now().isoformat(),
                'session_id': self.session_id,
                'components': {}
            }
            
            # Context database status
            if self.context_db:
                try:
                    context_stats = await self.context_db.get_context_statistics()
                    status['components']['context_database'] = {
                        'status': 'healthy',
                        'stats': context_stats
                    }
                except Exception as e:
                    status['components']['context_database'] = {
                        'status': 'error',
                        'error': str(e)
                    }
            
            # CRAG engine status
            if self.crag_engine:
                try:
                    engine_stats = await self.crag_engine.get_enhanced_stats()
                    status['components']['crag_engine'] = {
                        'status': 'healthy',
                        'stats': engine_stats
                    }
                except Exception as e:
                    status['components']['crag_engine'] = {
                        'status': 'error',
                        'error': str(e)
                    }
            
            # PDF parser status
            status['components']['pdf_parser'] = {
                'status': 'healthy' if self.pdf_parser else 'not_available'
            }
            
            return status
            
        except Exception as e:
            logger.error(f"Failed to get system status: {e}")
            return {'status': 'error', 'error': str(e)}
    
    async def cleanup(self):
        """Cleanup resources"""
        try:
            logger.info("Cleaning up CRAG Application...")
            
            if self.context_db:
                await self.context_db.close()
            
            if self.crag_engine:
                await self.crag_engine.cleanup()
            
            logger.info("✅ CRAG Application cleanup completed")
            
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")

async def main():
    """Main function to demonstrate CRAG system"""
    try:
        logger.info("🚀 Starting CRAG System Demonstration...")
        
        # Initialize CRAG application
        crag_app = CRAGApplication(enable_enhanced_features=True)
        
        # Initialize components
        success = await crag_app.initialize()
        if not success:
            logger.error("❌ Failed to initialize CRAG Application")
            return
        
        # Get system status
        status = await crag_app.get_system_status()
        logger.info(f"System Status: {json.dumps(status, indent=2)}")
        
        # Example: Process a sample document
        sample_content = """
        This is a sample document for the CRAG system demonstration.
        It contains information about Contextual Retrieval Augmented Generation.
        
        CRAG systems combine the power of traditional RAG with advanced context awareness.
        They can understand document relationships, maintain conversation context,
        and provide more intelligent responses based on the full document corpus.
        
        Key features include:
        - Context-aware document retrieval
        - Relationship mapping between documents
        - Enhanced search with hybrid algorithms
        - Intelligent result reranking
        - Session management and context history
        """
        
        doc_id = await crag_app.process_document(
            sample_content,
            metadata={'type': 'sample', 'topic': 'CRAG systems'}
        )
        logger.info(f"✅ Sample document processed: {doc_id}")
        
        # Example: Query the system
        query_results = await crag_app.query_documents(
            "What are the key features of CRAG systems?",
            top_k=3,
            use_enhanced_search=True
        )
        
        logger.info("Query Results:")
        logger.info(json.dumps(query_results, indent=2))
        
        # Get final system status
        final_status = await crag_app.get_system_status()
        logger.info("Final System Status:")
        logger.info(json.dumps(final_status, indent=2))
        
        # Cleanup
        await crag_app.cleanup()
        
        logger.info("🎉 CRAG System Demonstration completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ CRAG System Demonstration failed: {e}")
        raise

if __name__ == "__main__":
    # Run the main function
    asyncio.run(main())
