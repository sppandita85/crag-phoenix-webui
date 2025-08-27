#!/usr/bin/env python3
"""
PDF Parser using Docling Library
Converts PDFs to markdown format for better structure preservation
"""

import logging
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import json

# Import docling for PDF processing
try:
    import docling
    from docling import Document
    from docling.formatters import MarkdownFormatter
    DOCLING_AVAILABLE = True
except ImportError:
    logging.warning("Docling library not available. Please install: pip install docling")
    DOCLING_AVAILABLE = False

logger = logging.getLogger(__name__)

class PDFParser:
    """
    PDF Parser using Docling library
    Converts PDFs to structured markdown with metadata
    """
    
    def __init__(self):
        """Initialize PDF Parser"""
        if not DOCLING_AVAILABLE:
            logger.warning("Docling not available, using fallback parser")
        
        self.formatter = MarkdownFormatter() if DOCLING_AVAILABLE else None
        logger.info("PDF Parser initialized")
    
    async def parse_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Parse PDF file using Docling library
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            Dictionary containing parsed content and metadata
        """
        try:
            pdf_path = Path(pdf_path)
            if not pdf_path.exists():
                raise FileNotFoundError(f"PDF file not found: {pdf_path}")
            
            logger.info(f"Parsing PDF: {pdf_path}")
            
            if DOCLING_AVAILABLE:
                # Use Docling for PDF parsing
                doc = Document.from_path(str(pdf_path))
                markdown_content = self.formatter.format(doc)
                metadata = self._extract_metadata_docling(doc, pdf_path)
            else:
                # Fallback: treat as markdown file
                with open(pdf_path, 'r', encoding='utf-8') as f:
                    markdown_content = f.read()
                metadata = self._extract_metadata_fallback(pdf_path)
            
            # Parse markdown into structured sections
            sections = self._parse_markdown_sections(markdown_content)
            
            result = {
                'content': markdown_content,
                'sections': sections,
                'metadata': metadata,
                'total_sections': len(sections),
                'parsing_method': 'docling' if DOCLING_AVAILABLE else 'fallback',
                'format': 'markdown'
            }
            
            logger.info(f"PDF parsed successfully: {len(sections)} sections extracted")
            return result
            
        except Exception as e:
            logger.error(f"Failed to parse PDF {pdf_path}: {e}")
            raise
    
    def _extract_metadata_docling(self, doc, pdf_path: Path) -> Dict[str, Any]:
        """Extract metadata from Docling document"""
        try:
            metadata = {
                'filename': pdf_path.name,
                'file_path': str(pdf_path),
                'file_size_mb': pdf_path.stat().st_size / (1024 * 1024),
                'parsing_timestamp': docling.utils.get_timestamp() if hasattr(docling, 'utils') else datetime.now().isoformat(),
                'document_type': 'pdf'
            }
            
            # Extract document properties if available
            if hasattr(doc, 'properties'):
                doc_props = doc.properties
                if doc_props:
                    metadata.update({
                        'title': doc_props.get('title', ''),
                        'author': doc_props.get('author', ''),
                        'subject': doc_props.get('subject', ''),
                        'creator': doc_props.get('creator', ''),
                        'producer': doc_props.get('producer', ''),
                        'creation_date': doc_props.get('creation_date', ''),
                        'modification_date': doc_props.get('modification_date', '')
                    })
            
            return metadata
            
        except Exception as e:
            logger.warning(f"Docling metadata extraction failed: {e}")
            return self._extract_metadata_fallback(pdf_path)
    
    def _extract_metadata_fallback(self, pdf_path: Path) -> Dict[str, Any]:
        """Extract metadata using fallback method"""
        try:
            from datetime import datetime
            metadata = {
                'filename': pdf_path.name,
                'file_path': str(pdf_path),
                'file_size_mb': pdf_path.stat().st_size / (1024 * 1024),
                'parsing_timestamp': datetime.now().isoformat(),
                'document_type': 'markdown'  # Fallback assumes markdown
            }
            return metadata
        except Exception as e:
            logger.warning(f"Fallback metadata extraction failed: {e}")
            return {'filename': pdf_path.name, 'file_path': str(pdf_path)}
    
    def _parse_markdown_sections(self, markdown_content: str) -> List[Dict[str, Any]]:
        """Parse markdown content into structured sections"""
        try:
            sections = []
            lines = markdown_content.split('\n')
            current_section = None
            current_content = []
            
            for line in lines:
                # Check for headers (markdown headers start with #)
                if line.strip().startswith('#'):
                    # Save previous section if exists
                    if current_section:
                        current_section['content'] = '\n'.join(current_content).strip()
                        current_section['word_count'] = len(current_section['content'].split())
                        current_section['char_count'] = len(current_section['content'])
                        sections.append(current_section)
                    
                    # Start new section
                    header_level = len(line) - len(line.lstrip('#'))
                    header_text = line.strip('#').strip()
                    
                    current_section = {
                        'header': header_text,
                        'level': header_level,
                        'content': '',
                        'word_count': 0,
                        'char_count': 0,
                        'section_type': self._determine_section_type(header_text)
                    }
                    current_content = []
                else:
                    # Add line to current section content
                    if current_section:
                        current_content.append(line)
            
            # Add last section
            if current_section:
                current_section['content'] = '\n'.join(current_content).strip()
                current_section['word_count'] = len(current_section['content'].split())
                current_section['char_count'] = len(current_section['content'])
                sections.append(current_section)
            
            return sections
            
        except Exception as e:
            logger.error(f"Markdown section parsing failed: {e}")
            return []
    
    def _determine_section_type(self, header_text: str) -> str:
        """Determine the type of section based on header text"""
        try:
            header_lower = header_text.lower()
            
            # Common CV section types
            if any(word in header_lower for word in ['experience', 'work', 'employment', 'career']):
                return 'experience'
            elif any(word in header_lower for word in ['education', 'academic', 'degree', 'university']):
                return 'education'
            elif any(word in header_lower for word in ['skill', 'technology', 'programming', 'tools']):
                return 'skills'
            elif any(word in header_lower for word in ['project', 'achievement', 'accomplishment']):
                return 'projects'
            elif any(word in header_lower for word in ['certification', 'certificate', 'training']):
                return 'certifications'
            elif any(word in header_lower for word in ['summary', 'objective', 'profile']):
                return 'summary'
            elif any(word in header_lower for word in ['hobby', 'interest', 'personal']):
                return 'personal'
            else:
                return 'other'
            
        except Exception as e:
            logger.warning(f"Section type determination failed: {e}")
            return 'other'
    
    async def parse_pdf_to_chunks(self, pdf_path: str, chunk_size: int = 512, chunk_overlap: int = 50) -> List[Dict[str, Any]]:
        """
        Parse PDF and create chunks for vector storage
        
        Args:
            pdf_path: Path to PDF file
            chunk_size: Maximum chunk size in characters
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of chunks with metadata
        """
        try:
            # Parse PDF to markdown
            parsed_result = await self.parse_pdf(pdf_path)
            
            # Create chunks from markdown content
            chunks = self._create_chunks_from_markdown(
                parsed_result['content'], 
                chunk_size, 
                chunk_overlap,
                parsed_result['metadata']
            )
            
            logger.info(f"Created {len(chunks)} chunks from PDF")
            return chunks
            
        except Exception as e:
            logger.error(f"Failed to create chunks from PDF: {e}")
            raise
    
    def _create_chunks_from_markdown(self, markdown_content: str, chunk_size: int, chunk_overlap: int, metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Create chunks from markdown content"""
        try:
            chunks = []
            content = markdown_content.strip()
            
            if len(content) <= chunk_size:
                # Single chunk if content is small
                chunks.append({
                    'content': content,
                    'chunk_id': 0,
                    'start_char': 0,
                    'end_char': len(content),
                    'metadata': {
                        **metadata,
                        'chunk_type': 'full_document',
                        'chunk_size': len(content)
                    }
                })
                return chunks
            
            # Create overlapping chunks
            start = 0
            chunk_id = 0
            
            while start < len(content):
                end = min(start + chunk_size, len(content))
                
                # Try to break at sentence boundary
                if end < len(content):
                    # Look for sentence endings
                    for i in range(end, max(start, end - 100), -1):
                        if content[i] in '.!?':
                            end = i + 1
                            break
                
                chunk_content = content[start:end].strip()
                
                if chunk_content:
                    chunks.append({
                        'content': chunk_content,
                        'chunk_id': chunk_id,
                        'start_char': start,
                        'end_char': end,
                        'metadata': {
                            **metadata,
                            'chunk_type': 'document_section',
                            'chunk_size': len(chunk_content),
                            'chunk_position': chunk_id
                        }
                    })
                    chunk_id += 1
                
                # Move start position with overlap
                start = max(start + 1, end - chunk_overlap)
                
                # Prevent infinite loop
                if start >= len(content):
                    break
            
            return chunks
            
        except Exception as e:
            logger.error(f"Chunk creation failed: {e}")
            return []
    
    def get_parser_info(self) -> Dict[str, Any]:
        """Get parser information and capabilities"""
        return {
            'parser_name': 'Docling PDF Parser' if DOCLING_AVAILABLE else 'Fallback PDF Parser',
            'version': '1.0.0',
            'supported_formats': ['pdf', 'markdown'],
            'output_format': 'markdown',
            'features': [
                'PDF to Markdown conversion' if DOCLING_AVAILABLE else 'Markdown processing',
                'Structured section extraction',
                'Metadata extraction',
                'Intelligent chunking',
                'Section type classification'
            ],
            'chunking_support': True,
            'metadata_extraction': True,
            'docling_available': DOCLING_AVAILABLE
        }
