#!/usr/bin/env python3
"""
Context Database - Manages CRAG Context and Relationships
Provides persistent storage and retrieval of contextual information
"""

import asyncio
import logging
import json
import sqlite3
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from datetime import datetime, timedelta
import hashlib

logger = logging.getLogger(__name__)

class ContextDatabase:
    """
    Context Database for CRAG system
    Manages document context, relationships, and metadata
    """
    
    def __init__(self, db_path: str = "crag_context.db"):
        """
        Initialize Context Database
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.connection = None
        self.initialized = False
        
        logger.info(f"Context Database initialized: {db_path}")
    
    async def initialize(self):
        """Initialize database and create tables"""
        try:
            # Create database directory if it doesn't exist
            db_dir = Path(self.db_path).parent
            db_dir.mkdir(parents=True, exist_ok=True)
            
            # Connect to database
            self.connection = sqlite3.connect(self.db_path)
            self.connection.row_factory = sqlite3.Row
            
            # Create tables
            await self._create_tables()
            
            self.initialized = True
            logger.info("Context Database initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Context Database: {e}")
            return False
    
    async def _create_tables(self):
        """Create database tables"""
        try:
            cursor = self.connection.cursor()
            
            # Documents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    doc_id TEXT PRIMARY KEY,
                    content_hash TEXT NOT NULL,
                    content_preview TEXT,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    access_count INTEGER DEFAULT 0
                )
            """)
            
            # Context chunks table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS context_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    chunk_text TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    embedding_vector BLOB,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (doc_id) REFERENCES documents (doc_id)
                )
            """)
            
            # Relationships table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS relationships (
                    relationship_id TEXT PRIMARY KEY,
                    source_doc_id TEXT NOT NULL,
                    target_doc_id TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    strength REAL DEFAULT 1.0,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (source_doc_id) REFERENCES documents (doc_id),
                    FOREIGN KEY (target_doc_id) REFERENCES documents (doc_id)
                )
            """)
            
            # Query history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS query_history (
                    query_id TEXT PRIMARY KEY,
                    query_text TEXT NOT NULL,
                    results_count INTEGER DEFAULT 0,
                    processing_time_ms REAL DEFAULT 0.0,
                    user_feedback INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Context sessions table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS context_sessions (
                    session_id TEXT PRIMARY KEY,
                    session_name TEXT,
                    documents TEXT,  -- JSON array of doc_ids
                    queries TEXT,    -- JSON array of query_ids
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_accessed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create indexes
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_documents_content_hash ON documents(content_hash)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_context_chunks_doc_id ON context_chunks(doc_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_relationships_source ON relationships(source_doc_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_relationships_target ON relationships(target_doc_id)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_query_history_created ON query_history(created_at)")
            
            self.connection.commit()
            logger.info("Database tables created successfully")
            
        except Exception as e:
            logger.error(f"Failed to create tables: {e}")
            raise
    
    async def add_document(self, 
                          doc_id: str, 
                          content: str, 
                          metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add a document to the context database
        
        Args:
            doc_id: Document identifier
            content: Document content
            metadata: Document metadata
            
        Returns:
            Success status
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            # Generate content hash
            content_hash = hashlib.md5(content.encode()).hexdigest()
            
            # Create content preview
            content_preview = content[:200] + "..." if len(content) > 200 else content
            
            # Store document
            cursor.execute("""
                INSERT OR REPLACE INTO documents 
                (doc_id, content_hash, content_preview, metadata, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                doc_id,
                content_hash,
                content_preview,
                json.dumps(metadata or {}),
                datetime.now().isoformat()
            ))
            
            self.connection.commit()
            logger.info(f"Document added to context database: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add document: {e}")
            return False
    
    async def add_context_chunks(self, 
                               doc_id: str, 
                               chunks: List[Dict[str, Any]]) -> bool:
        """
        Add context chunks for a document
        
        Args:
            doc_id: Document identifier
            chunks: List of chunk dictionaries
            
        Returns:
            Success status
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            for chunk in chunks:
                chunk_id = f"{doc_id}_chunk_{chunk.get('index', 0)}"
                
                cursor.execute("""
                    INSERT OR REPLACE INTO context_chunks 
                    (chunk_id, doc_id, chunk_text, chunk_index, metadata)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    chunk_id,
                    doc_id,
                    chunk.get('text', ''),
                    chunk.get('index', 0),
                    json.dumps(chunk.get('metadata', {}))
                ))
            
            self.connection.commit()
            logger.info(f"Added {len(chunks)} context chunks for document: {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add context chunks: {e}")
            return False
    
    async def add_relationship(self, 
                             source_doc_id: str, 
                             target_doc_id: str, 
                             relationship_type: str,
                             strength: float = 1.0,
                             metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add a relationship between documents
        
        Args:
            source_doc_id: Source document ID
            target_doc_id: Target document ID
            relationship_type: Type of relationship
            strength: Relationship strength (0.0 to 1.0)
            metadata: Additional metadata
            
        Returns:
            Success status
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            relationship_id = f"{source_doc_id}_{relationship_type}_{target_doc_id}"
            
            cursor.execute("""
                INSERT OR REPLACE INTO relationships 
                (relationship_id, source_doc_id, target_doc_id, relationship_type, strength, metadata)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                relationship_id,
                source_doc_id,
                target_doc_id,
                relationship_type,
                strength,
                json.dumps(metadata or {})
            ))
            
            self.connection.commit()
            logger.info(f"Relationship added: {source_doc_id} -> {target_doc_id} ({relationship_type})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to add relationship: {e}")
            return False
    
    async def add_query_history(self, 
                               query_text: str, 
                               results_count: int = 0,
                               processing_time_ms: float = 0.0) -> str:
        """
        Add query to history
        
        Args:
            query_text: Query text
            results_count: Number of results returned
            processing_time_ms: Processing time in milliseconds
            
        Returns:
            Query ID
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            query_id = hashlib.md5(f"{query_text}_{datetime.now().isoformat()}".encode()).hexdigest()
            
            cursor.execute("""
                INSERT INTO query_history 
                (query_id, query_text, results_count, processing_time_ms)
                VALUES (?, ?, ?, ?)
            """, (
                query_id,
                query_text,
                results_count,
                processing_time_ms
            ))
            
            self.connection.commit()
            logger.info(f"Query added to history: {query_id}")
            return query_id
            
        except Exception as e:
            logger.error(f"Failed to add query to history: {e}")
            return ""
    
    async def get_document_context(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get document context and metadata"""
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            # Get document info
            cursor.execute("""
                SELECT * FROM documents WHERE doc_id = ?
            """, (doc_id,))
            
            doc_row = cursor.fetchone()
            if not doc_row:
                return None
            
            # Get context chunks
            cursor.execute("""
                SELECT * FROM context_chunks 
                WHERE doc_id = ? 
                ORDER BY chunk_index
            """, (doc_id,))
            
            chunks = [dict(row) for row in cursor.fetchall()]
            
            # Get relationships
            cursor.execute("""
                SELECT * FROM relationships 
                WHERE source_doc_id = ? OR target_doc_id = ?
            """, (doc_id, doc_id))
            
            relationships = [dict(row) for row in cursor.fetchall()]
            
            # Update access count and timestamp
            cursor.execute("""
                UPDATE documents 
                SET access_count = access_count + 1, last_accessed = ?
                WHERE doc_id = ?
            """, (datetime.now().isoformat(), doc_id))
            
            self.connection.commit()
            
            return {
                'document': dict(doc_row),
                'chunks': chunks,
                'relationships': relationships
            }
            
        except Exception as e:
            logger.error(f"Failed to get document context: {e}")
            return None
    
    async def find_related_documents(self, 
                                   doc_id: str, 
                                   relationship_type: Optional[str] = None,
                                   min_strength: float = 0.5) -> List[Dict[str, Any]]:
        """
        Find documents related to a given document
        
        Args:
            doc_id: Source document ID
            relationship_type: Filter by relationship type
            min_strength: Minimum relationship strength
            
        Returns:
            List of related documents
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            if relationship_type:
                cursor.execute("""
                    SELECT r.*, d.content_preview, d.metadata
                    FROM relationships r
                    JOIN documents d ON (r.target_doc_id = d.doc_id OR r.source_doc_id = d.doc_id)
                    WHERE (r.source_doc_id = ? OR r.target_doc_id = ?)
                    AND r.relationship_type = ?
                    AND r.strength >= ?
                    AND d.doc_id != ?
                """, (doc_id, doc_id, relationship_type, min_strength, doc_id))
            else:
                cursor.execute("""
                    SELECT r.*, d.content_preview, d.metadata
                    FROM relationships r
                    JOIN documents d ON (r.target_doc_id = d.doc_id OR r.source_doc_id = d.doc_id)
                    WHERE (r.source_doc_id = ? OR r.target_doc_id = ?)
                    AND r.strength >= ?
                    AND d.doc_id != ?
                """, (doc_id, doc_id, min_strength, doc_id))
            
            relationships = [dict(row) for row in cursor.fetchall()]
            
            return relationships
            
        except Exception as e:
            logger.error(f"Failed to find related documents: {e}")
            return []
    
    async def get_query_suggestions(self, 
                                  partial_query: str, 
                                  limit: int = 5) -> List[str]:
        """
        Get query suggestions based on partial input
        
        Args:
            partial_query: Partial query text
            limit: Maximum number of suggestions
            
        Returns:
            List of query suggestions
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            cursor.execute("""
                SELECT query_text, COUNT(*) as frequency
                FROM query_history
                WHERE query_text LIKE ?
                GROUP BY query_text
                ORDER BY frequency DESC, created_at DESC
                LIMIT ?
            """, (f"%{partial_query}%", limit))
            
            suggestions = [row['query_text'] for row in cursor.fetchall()]
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Failed to get query suggestions: {e}")
            return []
    
    async def get_context_statistics(self) -> Dict[str, Any]:
        """Get context database statistics"""
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            # Document count
            cursor.execute("SELECT COUNT(*) as count FROM documents")
            doc_count = cursor.fetchone()['count']
            
            # Chunk count
            cursor.execute("SELECT COUNT(*) as count FROM context_chunks")
            chunk_count = cursor.fetchone()['count']
            
            # Relationship count
            cursor.execute("SELECT COUNT(*) as count FROM relationships")
            relationship_count = cursor.fetchone()['count']
            
            # Query count
            cursor.execute("SELECT COUNT(*) as count FROM query_history")
            query_count = cursor.fetchone()['count']
            
            # Recent activity
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM documents 
                WHERE last_accessed >= datetime('now', '-7 days')
            """)
            recent_access = cursor.fetchone()['count']
            
            return {
                'total_documents': doc_count,
                'total_chunks': chunk_count,
                'total_relationships': relationship_count,
                'total_queries': query_count,
                'recent_access_count': recent_access,
                'database_size_mb': Path(self.db_path).stat().st_size / (1024 * 1024)
            }
            
        except Exception as e:
            logger.error(f"Failed to get context statistics: {e}")
            return {}
    
    async def cleanup_old_data(self, days_old: int = 30):
        """
        Clean up old data from the database
        
        Args:
            days_old: Remove data older than this many days
        """
        try:
            if not self.initialized:
                await self.initialize()
            
            cursor = self.connection.cursor()
            
            cutoff_date = (datetime.now() - timedelta(days=days_old)).isoformat()
            
            # Remove old query history
            cursor.execute("""
                DELETE FROM query_history 
                WHERE created_at < ?
            """, (cutoff_date,))
            
            deleted_queries = cursor.rowcount
            
            # Remove old context sessions
            cursor.execute("""
                DELETE FROM context_sessions 
                WHERE last_accessed < ?
            """, (cutoff_date,))
            
            deleted_sessions = cursor.rowcount
            
            self.connection.commit()
            
            logger.info(f"Cleanup completed: {deleted_queries} queries, {deleted_sessions} sessions removed")
            
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")
    
    async def close(self):
        """Close database connection"""
        try:
            if self.connection:
                self.connection.close()
                logger.info("Context Database connection closed")
                
        except Exception as e:
            logger.error(f"Failed to close database connection: {e}")
    
    def __del__(self):
        """Destructor to ensure connection is closed"""
        if hasattr(self, 'connection') and self.connection:
            self.connection.close()
