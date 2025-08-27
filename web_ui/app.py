#!/usr/bin/env python3
"""
CRAG Web UI - Modern web interface for the CRAG system
"""

import asyncio
import json
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import aiofiles
import asyncpg
import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jinja2 import Environment, FileSystemLoader
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CRAGWebUI:
    """Web UI for the CRAG system"""
    
    def __init__(self):
        self.app = FastAPI(title="CRAG Web UI", version="1.0.0")
        self.db_url = "postgresql://localhost:5432/poc"
        self.embedding_dim = 1024
        
        # Setup routes
        self.setup_routes()
        
        # Setup templates
        self.templates = Jinja2Templates(directory="web_ui/templates")
        
    def setup_routes(self):
        """Setup all the web routes"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def home(request: Request):
            """Home page with CRAG interface"""
            return self.templates.TemplateResponse("index.html", {"request": request})
        
        @self.app.post("/upload-pdf")
        async def upload_pdf(file: UploadFile = File(...)):
            """Upload and process a PDF file"""
            try:
                if not file.filename.endswith('.pdf'):
                    raise HTTPException(status_code=400, detail="Only PDF files are allowed")
                
                # Save uploaded file temporarily
                with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                    content = await file.read()
                    tmp_file.write(content)
                    tmp_file_path = tmp_file.name
                
                # Process the PDF
                result = await self.process_pdf_file(tmp_file_path, file.filename)
                
                # Clean up temp file
                os.unlink(tmp_file_path)
                
                return JSONResponse(content=result)
                
            except Exception as e:
                logger.error(f"PDF upload failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/query")
        async def query_crag(query: str = Form(...), top_k: int = Form(5)):
            """Query the CRAG system"""
            try:
                results = await self.query_similar_chunks(query, top_k)
                return JSONResponse(content={"results": results, "query": query})
                
            except Exception as e:
                logger.error(f"Query failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/stats")
        async def get_stats():
            """Get database statistics"""
            try:
                stats = await self.get_database_stats()
                return JSONResponse(content=stats)
                
            except Exception as e:
                logger.error(f"Stats failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/chunks")
        async def get_chunks(limit: int = 10, offset: int = 0):
            """Get chunks from database"""
            try:
                chunks = await self.get_chunks_from_db(limit, offset)
                return JSONResponse(content={"chunks": chunks})
                
            except Exception as e:
                logger.error(f"Get chunks failed: {e}")
                raise HTTPException(status_code=500, detail=str(e))
    
    async def get_db_connection(self):
        """Get database connection"""
        try:
            conn = await asyncpg.connect(self.db_url)
            return conn
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise HTTPException(status_code=500, detail="Database connection failed")
    
    async def process_pdf_file(self, file_path: str, filename: str) -> dict:
        """Process a PDF file and store in database"""
        try:
            # Read PDF content using PyPDF2
            content = self._read_pdf_content(file_path)
            
            # Chunk the content
            chunks = self._chunk_content(content)
            
            # Store chunks in database
            conn = await self.get_db_connection()
            try:
                successful_stores = 0
                for i, chunk in enumerate(chunks):
                    if await self._store_chunk_with_embedding(conn, chunk['content'], {
                        'file_name': filename,
                        'file_path': file_path,
                        'chunk_id': i,
                        'start_char': chunk['start_char'],
                        'end_char': chunk['end_char'],
                        'section': chunk['section'],
                        'processed_at': datetime.now().isoformat(),
                        'processed_by': 'CRAG Web UI'
                    }, i):
                        successful_stores += 1
                
                return {
                    "success": True,
                    "filename": filename,
                    "chunks_created": successful_stores,
                    "total_chunks": len(chunks),
                    "message": f"Successfully processed {successful_stores} chunks"
                }
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"PDF processing failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _read_pdf_content(self, pdf_path: str) -> str:
        """Read PDF content using PyPDF2"""
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                content = ""
                for page in pdf_reader.pages:
                    content += page.extract_text() + "\n"
                logger.info(f"PyPDF2 extracted: {len(content)} characters")
                return content
        except Exception as e:
            logger.error(f"PDF reading failed: {e}")
            raise
    
    def _chunk_content(self, content: str, chunk_size: int = 512, overlap: int = 50) -> List[dict]:
        """Chunk content into semantic pieces"""
        chunks = []
        start = 0
        
        # Split by paragraphs first for better semantic chunks
        paragraphs = content.split('\n\n')
        
        for i, paragraph in enumerate(paragraphs):
            if len(paragraph.strip()) < 50:  # Skip very short paragraphs
                continue
                
            # Further split long paragraphs
            if len(paragraph) > chunk_size:
                words = paragraph.split()
                current_chunk = ""
                chunk_start = start
                
                for word in words:
                    if len(current_chunk + " " + word) <= chunk_size:
                        current_chunk += (" " + word).lstrip()
                    else:
                        if current_chunk.strip():
                            chunks.append({
                                'content': current_chunk.strip(),
                                'start_char': chunk_start,
                                'end_char': start + len(current_chunk),
                                'section': self._determine_section(current_chunk)
                            })
                        
                        current_chunk = word
                        chunk_start = start + len(current_chunk) - len(word)
                
                if current_chunk.strip():
                    chunks.append({
                        'content': current_chunk.strip(),
                        'start_char': chunk_start,
                        'end_char': start + len(current_chunk),
                        'section': self._determine_section(current_chunk)
                    })
            else:
                chunks.append({
                    'content': paragraph.strip(),
                    'start_char': start,
                    'end_char': start + len(paragraph),
                    'section': self._determine_section(paragraph)
                })
            
            start += len(paragraph) + 2  # +2 for \n\n
        
        return chunks
    
    def _determine_section(self, text: str) -> str:
        """Determine the section type based on content"""
        text_lower = text.lower()
        
        if any(keyword in text_lower for keyword in ['experience', 'work', 'job']):
            return 'experience'
        elif any(keyword in text_lower for keyword in ['skill', 'technology', 'programming']):
            return 'skills'
        elif any(keyword in text_lower for keyword in ['education', 'degree', 'university']):
            return 'education'
        elif any(keyword in text_lower for keyword in ['project', 'achievement', 'accomplishment']):
            return 'projects'
        elif any(keyword in text_lower for keyword in ['certification', 'certificate']):
            return 'certifications'
        elif any(keyword in text_lower for keyword in ['language']):
            return 'languages'
        else:
            return 'general'
    
    async def _store_chunk_with_embedding(self, conn, content: str, metadata: dict, chunk_id: int) -> bool:
        """Store a chunk with its embedding in the database"""
        try:
            # Generate embedding for this chunk
            embedding = await self._generate_embeddings(content)
            
            # Convert embedding to PostgreSQL vector format
            embedding_str = '[' + ','.join(map(str, embedding)) + ']'
            
            # Insert into database
            await conn.execute(
                """
                INSERT INTO crag_embeddings (content, metadata, chunk_id, embedding)
                VALUES ($1, $2, $3, $4::vector)
                """,
                content,
                json.dumps(metadata),
                chunk_id,
                embedding_str
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to store chunk {chunk_id}: {e}")
            return False
    
    async def _generate_embeddings(self, text: str) -> np.ndarray:
        """Generate embeddings (simulated for now)"""
        try:
            # Simulate BGE-large-en-v1.5 embeddings
            np.random.seed(hash(text) % 2**32)
            embedding = np.random.normal(0, 0.5, self.embedding_dim).astype(np.float32)
            embedding = embedding / np.linalg.norm(embedding)
            return embedding
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            return np.random.normal(0, 0.5, self.embedding_dim).astype(np.float32)
    
    async def query_similar_chunks(self, query: str, top_k: int = 5) -> List[dict]:
        """Query for similar chunks using vector similarity"""
        try:
            conn = await self.get_db_connection()
            try:
                # Generate embedding for query
                query_embedding = await self._generate_embeddings(query)
                query_embedding_str = '[' + ','.join(map(str, query_embedding)) + ']'
                
                # Perform vector similarity search
                results = await conn.fetch(
                    """
                    SELECT content, metadata, chunk_id, 
                           1 - (embedding <=> $1::vector) as similarity
                    FROM crag_embeddings 
                    ORDER BY embedding <=> $1::vector
                    LIMIT $2
                    """,
                    query_embedding_str,
                    top_k
                )
                
                # Format results
                formatted_results = []
                for row in results:
                    formatted_results.append({
                        'content': row['content'],
                        'metadata': json.loads(row['metadata']) if row['metadata'] else {},
                        'chunk_id': row['chunk_id'],
                        'similarity': float(row['similarity'])
                    })
                
                return formatted_results
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"Query failed: {e}")
            return []
    
    async def get_database_stats(self) -> dict:
        """Get statistics about the database"""
        try:
            conn = await self.get_db_connection()
            try:
                # Get total count
                total_count = await conn.fetchval("SELECT COUNT(*) FROM crag_embeddings")
                
                # Get chunk distribution by section
                section_stats = await conn.fetch(
                    """
                    SELECT 
                        metadata->>'section' as section,
                        COUNT(*) as count
                    FROM crag_embeddings 
                    GROUP BY metadata->>'section'
                    ORDER BY count DESC
                    """
                )
                
                # Get file distribution
                file_stats = await conn.fetch(
                    """
                    SELECT 
                        metadata->>'file_name' as file_name,
                        COUNT(*) as count
                    FROM crag_embeddings 
                    GROUP BY metadata->>'file_name'
                    ORDER BY count DESC
                    """
                )
                
                stats = {
                    'total_chunks': total_count,
                    'sections': {row['section']: row['count'] for row in section_stats},
                    'files': {row['file_name']: row['count'] for row in file_stats},
                    'embedding_dimensions': self.embedding_dim,
                    'database_name': 'poc',
                    'table_name': 'crag_embeddings'
                }
                
                return stats
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"Failed to get database stats: {e}")
            return {'error': str(e)}
    
    async def get_chunks_from_db(self, limit: int = 10, offset: int = 0) -> List[dict]:
        """Get chunks from database with pagination"""
        try:
            conn = await self.get_db_connection()
            try:
                results = await conn.fetch(
                    """
                    SELECT content, metadata, chunk_id, 
                           metadata->>'file_name' as file_name,
                           metadata->>'section' as section
                    FROM crag_embeddings 
                    ORDER BY chunk_id
                    LIMIT $1 OFFSET $2
                    """,
                    limit,
                    offset
                )
                
                chunks = []
                for row in results:
                    chunks.append({
                        'chunk_id': row['chunk_id'],
                        'content': row['content'][:200] + "..." if len(row['content']) > 200 else row['content'],
                        'file_name': row['file_name'],
                        'section': row['section']
                    })
                
                return chunks
                
            finally:
                await conn.close()
                
        except Exception as e:
            logger.error(f"Get chunks failed: {e}")
            return []
    
    def run(self, host: str = "0.0.0.0", port: int = 8081):
        """Run the web UI"""
        uvicorn.run(self.app, host=host, port=port)

if __name__ == "__main__":
    web_ui = CRAGWebUI()
    web_ui.run(port=8081)
