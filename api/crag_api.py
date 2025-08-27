#!/usr/bin/env python3
"""
CRAG API Server - FastAPI-based REST API for CRAG System
Provides endpoints for document processing, querying, and system management
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
from datetime import datetime

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import uvicorn

# Import CRAG components
import sys
sys.path.append(str(Path(__file__).parent.parent))

from core.crag_engine import CRAGEngine, EnhancedCRAGEngine
from core.crag_engine.context_database import ContextDatabase
from core.document_processor.pdf_parser import PDFParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic models
class DocumentUpload(BaseModel):
    """Document upload request model"""
    content: str = Field(..., description="Document content")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Document metadata")
    doc_id: Optional[str] = Field(default=None, description="Optional document ID")

class QueryRequest(BaseModel):
    """Query request model"""
    query_text: str = Field(..., description="Query text")
    top_k: int = Field(default=5, description="Number of top results")
    similarity_threshold: float = Field(default=0.7, description="Minimum similarity score")
    use_enhanced_search: bool = Field(default=True, description="Use enhanced search features")

class DocumentResponse(BaseModel):
    """Document response model"""
    doc_id: str
    content_preview: str
    metadata: Dict[str, Any]
    created_at: str
    chunks_count: int

class QueryResponse(BaseModel):
    """Query response model"""
    query: str
    timestamp: str
    total_results: int
    processing_time_ms: float
    results: List[Dict[str, Any]]

class SystemStatus(BaseModel):
    """System status model"""
    status: str
    timestamp: str
    engine_ready: bool
    documents_count: int
    context_database_ready: bool

# Initialize FastAPI app
app = FastAPI(
    title="CRAG API Server",
    description="Contextual Retrieval Augmented Generation API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global CRAG components
crag_engine: Optional[EnhancedCRAGEngine] = None
context_db: Optional[ContextDatabase] = None
pdf_parser: Optional[PDFParser] = None

@app.on_event("startup")
async def startup_event():
    """Initialize CRAG components on startup"""
    global crag_engine, context_db, pdf_parser
    
    try:
        logger.info("Starting CRAG API Server...")
        
        # Initialize PDF parser
        pdf_parser = PDFParser()
        logger.info("PDF Parser initialized")
        
        # Initialize context database
        context_db = ContextDatabase("crag_context.db")
        await context_db.initialize()
        logger.info("Context Database initialized")
        
        # Initialize CRAG engine
        crag_engine = EnhancedCRAGEngine(
            vector_store_url="postgresql://localhost:5432/crag_db",
            enable_hybrid_search=True,
            enable_reranking=True
        )
        
        # Note: In production, you'd want to handle database connection failures gracefully
        # For now, we'll initialize without the vector store for demo purposes
        logger.info("CRAG Engine initialized (vector store connection not configured)")
        
        logger.info("CRAG API Server startup completed")
        
    except Exception as e:
        logger.error(f"Failed to initialize CRAG components: {e}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    try:
        if context_db:
            await context_db.close()
        if crag_engine:
            await crag_engine.cleanup()
        logger.info("CRAG API Server shutdown completed")
        
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")

# Health check endpoint
@app.get("/health", response_model=SystemStatus)
async def health_check():
    """Health check endpoint"""
    try:
        status = "healthy"
        engine_ready = crag_engine is not None
        documents_count = 0
        context_db_ready = context_db is not None and context_db.initialized
        
        if context_db_ready:
            stats = await context_db.get_context_statistics()
            documents_count = stats.get('total_documents', 0)
        
        return SystemStatus(
            status=status,
            timestamp=datetime.now().isoformat(),
            engine_ready=engine_ready,
            documents_count=documents_count,
            context_database_ready=context_db_ready
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")

# Document management endpoints
@app.post("/documents/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    content: str = Form(...),
    metadata: Optional[str] = Form(None),
    doc_id: Optional[str] = Form(None)
):
    """Upload a document to the CRAG system"""
    try:
        # Parse metadata if provided
        doc_metadata = {}
        if metadata:
            try:
                doc_metadata = json.loads(metadata)
            except json.JSONDecodeError:
                raise HTTPException(status_code=400, detail="Invalid metadata JSON")
        
        # Add document to context database
        if context_db:
            # Generate doc_id if not provided
            if not doc_id:
                doc_id = f"doc_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            success = await context_db.add_document(doc_id, content, doc_metadata)
            if not success:
                raise HTTPException(status_code=500, detail="Failed to store document")
            
            # Add context chunks
            chunks = [
                {
                    'text': content[i:i+512],
                    'index': i // 512,
                    'metadata': {'chunk_type': 'text'}
                }
                for i in range(0, len(content), 512)
            ]
            
            await context_db.add_context_chunks(doc_id, chunks)
            
            # Background task: Add to CRAG engine if available
            if crag_engine:
                background_tasks.add_task(
                    crag_engine.process_document,
                    content,
                    doc_metadata,
                    doc_id
                )
            
            return DocumentResponse(
                doc_id=doc_id,
                content_preview=content[:200] + "..." if len(content) > 200 else content,
                metadata=doc_metadata,
                created_at=datetime.now().isoformat(),
                chunks_count=len(chunks)
            )
        else:
            raise HTTPException(status_code=500, detail="Context database not available")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Document upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Document upload failed: {str(e)}")

@app.post("/documents/upload-pdf")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    metadata: Optional[str] = Form(None)
):
    """Upload a PDF document to the CRAG system"""
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        # Save uploaded file temporarily
        temp_path = Path(f"temp_{file.filename}")
        with open(temp_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        try:
            # Parse PDF
            if pdf_parser:
                pdf_data = pdf_parser.parse_pdf(str(temp_path))
                
                # Extract text content
                text_content = ""
                for page in pdf_data.get('text_content', []):
                    text_content += page.get('full_text', '') + "\n"
                
                # Parse metadata
                doc_metadata = {}
                if metadata:
                    try:
                        doc_metadata = json.loads(metadata)
                    except json.JSONDecodeError:
                        pass
                
                # Add PDF metadata
                doc_metadata.update({
                    'original_filename': file.filename,
                    'file_size': pdf_data.get('file_size', 0),
                    'page_count': pdf_data.get('total_pages', 0),
                    'parsed_at': pdf_data.get('parsed_at'),
                    'file_type': 'PDF'
                })
                
                # Generate doc_id
                doc_id = f"pdf_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                
                # Store in context database
                if context_db:
                    success = await context_db.add_document(doc_id, text_content, doc_metadata)
                    if not success:
                        raise HTTPException(status_code=500, detail="Failed to store PDF document")
                    
                    # Add context chunks
                    chunks = [
                        {
                            'text': text_content[i:i+512],
                            'index': i // 512,
                            'metadata': {'chunk_type': 'pdf_text', 'page': 'auto'}
                        }
                        for i in range(0, len(text_content), 512)
                    ]
                    
                    await context_db.add_context_chunks(doc_id, chunks)
                    
                    # Background task: Add to CRAG engine if available
                    if crag_engine:
                        background_tasks.add_task(
                            crag_engine.process_document,
                            text_content,
                            doc_metadata,
                            doc_id
                        )
                    
                    return {
                        "message": "PDF uploaded successfully",
                        "doc_id": doc_id,
                        "filename": file.filename,
                        "page_count": pdf_data.get('total_pages', 0),
                        "text_length": len(text_content),
                        "chunks_count": len(chunks)
                    }
                else:
                    raise HTTPException(status_code=500, detail="Context database not available")
            else:
                raise HTTPException(status_code=500, detail="PDF parser not available")
                
        finally:
            # Clean up temporary file
            if temp_path.exists():
                temp_path.unlink()
                
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"PDF upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"PDF upload failed: {str(e)}")

@app.get("/documents", response_model=List[DocumentResponse])
async def list_documents():
    """List all documents in the system"""
    try:
        if not context_db:
            raise HTTPException(status_code=500, detail="Context database not available")
        
        # Get documents from context database
        # Note: This is a simplified implementation
        # In production, you'd want pagination and filtering
        
        return []  # Placeholder - implement actual document listing
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list documents: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")

@app.get("/documents/{doc_id}")
async def get_document(doc_id: str):
    """Get a specific document by ID"""
    try:
        if not context_db:
            raise HTTPException(status_code=500, detail="Context database not available")
        
        document_context = await context_db.get_document_context(doc_id)
        if not document_context:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return document_context
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get document: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get document: {str(e)}")

# Query endpoints
@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    """Query documents in the CRAG system"""
    try:
        if not crag_engine:
            raise HTTPException(status_code=500, detail="CRAG engine not available")
        
        # Perform query
        if request.use_enhanced_search:
            results = await crag_engine.enhanced_query(
                request.query_text,
                request.top_k,
                request.similarity_threshold
            )
        else:
            results = await crag_engine.query(
                request.query_text,
                request.top_k,
                request.similarity_threshold
            )
        
        # Add to query history
        if context_db:
            await context_db.add_query_history(
                request.query_text,
                results.get('total_results', 0),
                results.get('processing_time_ms', 0.0)
            )
        
        return QueryResponse(**results)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

@app.get("/query/suggestions")
async def get_query_suggestions(partial: str, limit: int = 5):
    """Get query suggestions based on partial input"""
    try:
        if not context_db:
            raise HTTPException(status_code=500, detail="Context database not available")
        
        suggestions = await context_db.get_query_suggestions(partial, limit)
        return {"suggestions": suggestions}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get query suggestions: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get query suggestions: {str(e)}")

# System management endpoints
@app.get("/system/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        stats = {}
        
        if context_db:
            context_stats = await context_db.get_context_statistics()
            stats['context_database'] = context_stats
        
        if crag_engine:
            engine_stats = await crag_engine.get_enhanced_stats()
            stats['crag_engine'] = engine_stats
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get system stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system stats: {str(e)}")

@app.post("/system/cleanup")
async def cleanup_system(days_old: int = 30):
    """Clean up old system data"""
    try:
        if context_db:
            await context_db.cleanup_old_data(days_old)
            return {"message": f"Cleanup completed for data older than {days_old} days"}
        else:
            raise HTTPException(status_code=500, detail="Context database not available")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"System cleanup failed: {e}")
        raise HTTPException(status_code=500, detail=f"System cleanup failed: {str(e)}")

# Error handlers
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    # Run the API server
    uvicorn.run(
        "crag_api:app",
        host="0.0.0.0",
        port=8001,
        reload=True,
        log_level="info"
    )
