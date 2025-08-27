#!/usr/bin/env python3
"""
Simple test of the CRAG flow components
"""

import asyncio
import logging
from core.document_processor.pdf_parser import PDFParser

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_basic_flow():
    """Test basic flow components"""
    try:
        logger.info("🚀 Testing Basic CRAG Flow Components...")
        
        # Test PDF parser
        logger.info("📄 Testing PDF Parser...")
        pdf_parser = PDFParser()
        logger.info(f"✅ PDF Parser initialized: {pdf_parser.get_parser_info()}")
        
        # Create test content
        test_content = """
# Test Document
This is a test document to verify the flow.

## Section 1
Content for section 1.

## Section 2
Content for section 2.
        """
        
        # Write to file
        with open("test_doc.md", "w") as f:
            f.write(test_content)
        
        # Parse document
        logger.info("🔄 Parsing test document...")
        chunks = await pdf_parser.parse_pdf_to_chunks("test_doc.md", chunk_size=100, chunk_overlap=20)
        logger.info(f"✅ Created {len(chunks)} chunks")
        
        # Show chunk details
        for i, chunk in enumerate(chunks):
            logger.info(f"  Chunk {i+1}: {len(chunk['content'])} chars - {chunk['content'][:50]}...")
        
        # Cleanup
        import os
        os.remove("test_doc.md")
        
        logger.info("🎉 Basic flow test completed successfully!")
        
    except Exception as e:
        logger.error(f"❌ Test failed: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(test_basic_flow())
