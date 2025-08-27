#!/usr/bin/env python3
"""
CRAG Web UI - Interactive Interface for Contextual RAG System
OpenAI Compliant - Production Ready
Provides a web-based interface to query the CRAG engine with real-time results
"""

import streamlit as st
import sys
import os
import json
import time
from typing import Dict, Any, List
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add the core directory to the path
sys.path.append('core')

# Import CRAG components
try:
    from core.crag_engine.crag_engine import CRAGEngine
    from core.crag_engine.reranking_engine import RerankingEngine
except ImportError as e:
    logger.error(f"Failed to import CRAG components: {e}")
    st.error("Failed to import CRAG components. Please check the installation.")

class CRAGWebUI:
    """Web interface for the CRAG system - OpenAI Compliant"""
    
    def __init__(self):
        # Environment-based configuration for production
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': int(os.getenv('DB_PORT', 5432)),
            'database': os.getenv('DB_NAME', 'poc'),
            'user': os.getenv('DB_USER', 'sppandita85'),
            'password': os.getenv('DB_PASSWORD', 'password123')
        }
        
        # Initialize engines
        self.crag_engine = None
        self.reranking_engine = None
        
        # Error handling state
        self.last_error = None
        
    def initialize_engines(self):
        """Initialize CRAG and Reranking engines with proper error handling"""
        try:
            # Initialize CRAG Engine
            self.crag_engine = CRAGEngine(self.db_config)
            self.crag_engine.connect()
            
            # Initialize Reranking Engine
            self.reranking_engine = RerankingEngine(self.db_config)
            self.reranking_engine.connect()
            
            logger.info("CRAG engines initialized successfully")
            return True
            
        except Exception as e:
            error_msg = f"Failed to initialize engines: {str(e)}"
            logger.error(error_msg)
            self.last_error = error_msg
            return False
    
    def run_query(self, query: str, use_multi_hop: bool = True, 
                  use_query_expansion: bool = True, use_dynamic_context: bool = True,
                  use_reranking: bool = True, top_k: int = 5) -> Dict[str, Any]:
        """Run a query through the CRAG system with comprehensive error handling"""
        
        try:
            # Input validation
            if not query or not query.strip():
                raise ValueError("Query cannot be empty")
            
            if top_k < 1 or top_k > 50:
                raise ValueError("Top K must be between 1 and 50")
            
            # Sanitize query (basic security)
            query = query.strip()[:500]  # Limit query length
            
            logger.info(f"Executing query: {query[:100]}...")
            
            # Step 1: Enhanced retrieval through CRAG engine
            if use_multi_hop or use_query_expansion or use_dynamic_context:
                results = self.crag_engine.enhanced_retrieval(
                    query=query,
                    top_k=top_k,
                    use_multi_hop=use_multi_hop,
                    use_query_expansion=use_query_expansion,
                    use_dynamic_context=use_dynamic_context
                )
                chunks = results['chunks']
            else:
                # Fallback to basic retrieval
                chunks = self.crag_engine._semantic_search(query, top_k=top_k)
                results = {
                    'query': query,
                    'chunks': chunks,
                    'total_chunks': len(chunks),
                    'retrieval_method': 'semantic_search'
                }
            
            # Step 2: Apply reranking if enabled
            if use_reranking and chunks:
                reranked_chunks = self.reranking_engine.hybrid_reranking(
                    query=query,
                    chunks=chunks,
                    use_external_reranker=True,
                    use_hybrid_scoring=True
                )
                results['reranked_chunks'] = reranked_chunks
                results['reranking_applied'] = True
            else:
                results['reranked_chunks'] = chunks
                results['reranking_applied'] = False
            
            # Add execution metadata
            results['execution_timestamp'] = time.time()
            results['query_length'] = len(query)
            
            logger.info(f"Query executed successfully. Retrieved {len(chunks)} chunks")
            return results
            
        except Exception as e:
            error_msg = f"Query execution failed: {str(e)}"
            logger.error(error_msg)
            self.last_error = error_msg
            return None
    
    def display_results(self, results: Dict[str, Any]):
        """Display query results in a user-friendly format with error handling"""
        
        if not results:
            st.warning("No results to display")
            return
        
        try:
            # Display query information
            st.subheader("🔍 Query Information")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Query", results.get('query', 'Unknown'))
            with col2:
                st.metric("Total Chunks", results.get('total_chunks', 0))
            with col3:
                if 'total_tokens' in results:
                    st.metric("Total Tokens", results.get('total_tokens', 0))
                else:
                    st.metric("Retrieval Method", results.get('retrieval_method', 'Unknown'))
            
            # Display expanded terms if available
            if 'expanded_terms' in results and results['expanded_terms']:
                st.subheader("📝 Query Expansion")
                expanded_terms = results['expanded_terms'][:10]  # Limit display
                st.info(f"Query expanded from base terms to: {', '.join(expanded_terms)}...")
            
            # Display chunks
            st.subheader("📋 Retrieved Chunks")
            
            chunks_to_display = results.get('reranked_chunks', results.get('chunks', []))
            
            if not chunks_to_display:
                st.info("No chunks retrieved for this query.")
                return
            
            for i, chunk in enumerate(chunks_to_display):
                try:
                    metadata = chunk.get('enhanced_metadata', {})
                    section_header = metadata.get('section_header', 'General')
                    
                    with st.expander(f"Chunk {i+1}: {section_header}"):
                        # Display chunk information
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            st.write("**Section:**", metadata.get('section_header', 'General'))
                            st.write("**Content Type:**", metadata.get('content_type', 'unknown'))
                            st.write("**Section Level:**", metadata.get('section_level', 'unknown'))
                        
                        with col2:
                            st.write("**Chunk Size:**", metadata.get('chunk_size', 'unknown'))
                            st.write("**Parent Section:**", metadata.get('parent_section', 'Root'))
                            st.write("**Parser:**", metadata.get('parser', 'unknown'))
                        
                        with col3:
                            if 'hybrid_score' in chunk:
                                st.write("**Hybrid Score:**", f"{chunk['hybrid_score']:.3f}")
                            if 'reranker_score' in chunk:
                                st.write("**Reranker Score:**", f"{chunk['reranker_score']:.3f}")
                            if 'final_score' in chunk:
                                st.write("**Final Score:**", f"{chunk['final_score']:.3f}")
                            if 'normalized_score' in chunk:
                                st.write("**Normalized Score:**", f"{chunk['normalized_score']:.3f}")
                        
                        # Display semantic keywords safely
                        keywords = metadata.get('semantic_keywords', [])
                        if keywords and isinstance(keywords, list):
                            st.write("**Semantic Keywords:**")
                            # Limit keywords display for performance
                            display_keywords = keywords[:10] if len(keywords) > 10 else keywords
                            st.write(", ".join(str(k) for k in display_keywords))
                        
                        # Display relationships safely
                        relationships = chunk.get('relationships', {})
                        if relationships and isinstance(relationships, dict):
                            st.write("**Relationships:**")
                            # Limit JSON display size
                            if len(json.dumps(relationships)) < 1000:
                                st.json(relationships)
                            else:
                                st.write("Relationships data available (too large to display)")
                
                except Exception as chunk_error:
                    logger.error(f"Error displaying chunk {i}: {chunk_error}")
                    st.error(f"Error displaying chunk {i+1}")
                    continue
            
            # Display performance metrics
            if results.get('reranking_applied', False):
                self.display_performance_metrics()
                
        except Exception as e:
            logger.error(f"Error displaying results: {e}")
            st.error(f"Error displaying results: {str(e)}")
    
    def display_performance_metrics(self):
        """Display performance metrics with error handling"""
        try:
            st.subheader("📈 Performance Metrics")
            
            # Get analytics from reranking engine
            analytics = self.reranking_engine.get_performance_analytics()
            
            if 'message' in analytics:
                st.info(analytics['message'])
                return
            
            # Display metrics in columns
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Total Queries", analytics.get('total_queries', 0))
            with col2:
                avg_time = analytics.get('average_retrieval_time', 0)
                st.metric("Avg Retrieval Time", f"{avg_time:.3f}s")
            with col3:
                avg_relevance = analytics.get('average_relevance_score', 0)
                st.metric("Avg Relevance Score", f"{avg_relevance:.3f}")
            with col4:
                cache_hit_rate = analytics.get('cache_hit_rate', 0)
                st.metric("Cache Hit Rate", f"{cache_hit_rate:.1%}")
            
            # Display trends
            trends = analytics.get('performance_trends', {})
            if 'message' not in trends:
                st.write("**Performance Trends:**")
                
                time_improvement = trends.get('retrieval_time_improvement_percent', 0)
                relevance_improvement = trends.get('relevance_score_improvement_percent', 0)
                
                if time_improvement > 0:
                    st.success(f"Retrieval Time: {time_improvement:.1f}% improvement")
                else:
                    st.warning(f"Retrieval Time: {abs(time_improvement):.1f}% decrease")
                
                if relevance_improvement > 0:
                    st.success(f"Relevance Score: {relevance_improvement:.1f}% improvement")
                else:
                    st.warning(f"Relevance Score: {abs(relevance_improvement):.1f}% decrease")
                
                trend_direction = trends.get('trend_direction', 'unknown')
                st.info(f"Trend Direction: {trend_direction}")
                
        except Exception as e:
            logger.error(f"Error displaying performance metrics: {e}")
            st.error("Error displaying performance metrics")

def main():
    """Main Streamlit application - OpenAI Compliant"""
    
    # Page configuration
    st.set_page_config(
        page_title="CRAG Web UI - Contextual RAG System",
        page_icon="🚀",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Main title and description
    st.title("🚀 CRAG Web UI - Contextual RAG System")
    st.markdown("Interactive interface for querying the Contextual RAG (CRAG) system")
    
    # Initialize UI
    crag_ui = CRAGWebUI()
    
    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")
    
    # Query input with validation
    query = st.sidebar.text_area(
        "Enter your query:",
        placeholder="e.g., What are the technical skills?",
        height=100,
        max_chars=500
    )
    
    # Advanced options
    st.sidebar.subheader("🔧 Advanced Options")
    
    col1, col2 = st.sidebar.columns(2)
    
    with col1:
        use_multi_hop = st.checkbox("Multi-hop Retrieval", value=True, help="Enable multi-hop context expansion")
        use_query_expansion = st.checkbox("Query Expansion", value=True, help="Expand query with relevant terms")
    
    with col2:
        use_dynamic_context = st.checkbox("Dynamic Context", value=True, help="Adjust context window dynamically")
        use_reranking = st.checkbox("Reranking", value=True, help="Apply hybrid reranking")
    
    top_k = st.sidebar.slider(
        "Number of chunks (K):", 
        min_value=1, 
        max_value=20, 
        value=5,
        help="Number of top chunks to retrieve"
    )
    
    # Initialize engines button
    if st.sidebar.button("🔌 Initialize CRAG Engines", help="Connect to database and initialize engines"):
        with st.spinner("Initializing CRAG and Reranking engines..."):
            if crag_ui.initialize_engines():
                st.sidebar.success("✅ Engines initialized successfully!")
                st.session_state.engines_ready = True
            else:
                st.sidebar.error("❌ Failed to initialize engines")
                if crag_ui.last_error:
                    st.sidebar.error(f"Error: {crag_ui.last_error}")
                st.session_state.engines_ready = False
    
    # Check if engines are ready
    if not hasattr(st.session_state, 'engines_ready') or not st.session_state.engines_ready:
        st.warning("⚠️ Please initialize the CRAG engines first using the button in the sidebar.")
        
        # Show error details if available
        if crag_ui.last_error:
            with st.expander("Error Details"):
                st.error(crag_ui.last_error)
        return
    
    # Query execution
    if st.sidebar.button("🚀 Execute Query", help="Run the query through the CRAG system") and query:
        with st.spinner("Executing query through CRAG system..."):
            start_time = time.time()
            
            # Add debugging information
            st.info(f"🔍 Executing query: '{query}'")
            st.info(f"⚙️ Configuration: Multi-hop={use_multi_hop}, Expansion={use_query_expansion}, Dynamic={use_dynamic_context}, Reranking={use_reranking}, Top-K={top_k}")
            
            results = crag_ui.run_query(
                query=query,
                use_multi_hop=use_multi_hop,
                use_query_expansion=use_query_expansion,
                use_dynamic_context=use_dynamic_context,
                use_reranking=use_reranking,
                top_k=top_k
            )
            
            execution_time = time.time() - start_time
            
            if results:
                st.success(f"✅ Query executed successfully in {execution_time:.3f} seconds!")
                crag_ui.display_results(results)
            else:
                st.error("❌ Query execution failed")
                if crag_ui.last_error:
                    st.error(f"Error Details: {crag_ui.last_error}")
                    
                    # Show debugging information
                    with st.expander("🐛 Debug Information"):
                        st.write("**Last Error:**", crag_ui.last_error)
                        st.write("**Query:**", query)
                        st.write("**Configuration:**", {
                            "use_multi_hop": use_multi_hop,
                            "use_query_expansion": use_query_expansion,
                            "use_dynamic_context": use_dynamic_context,
                            "use_reranking": use_reranking,
                            "top_k": top_k
                        })
                        
                        # Test basic functionality
                        st.write("**Testing Basic CRAG Engine...**")
                        try:
                            test_chunks = crag_ui.crag_engine._semantic_search(query, top_k=3)
                            st.success(f"✅ Basic search works: {len(test_chunks)} chunks")
                        except Exception as e:
                            st.error(f"❌ Basic search failed: {e}")
                        
                        # Test database connection
                        st.write("**Testing Database Connection...**")
                        try:
                            crag_ui.crag_engine.cursor.execute("SELECT COUNT(*) FROM chunk_contexts")
                            count = crag_ui.crag_engine.cursor.fetchone()
                            st.success(f"✅ Database connection works: {count[0]} chunks in database")
                        except Exception as e:
                            st.error(f"❌ Database connection failed: {e}")
    
    # Sample queries
    st.sidebar.subheader("💡 Sample Queries")
    sample_queries = [
        "What are the technical skills?",
        "Tell me about AI and ML experience",
        "What cloud platforms are mentioned?",
        "Describe the professional background",
        "What programming languages are mentioned?",
        "Tell me about the work experience"
    ]
    
    for sample_query in sample_queries:
        if st.sidebar.button(sample_query, key=f"sample_{hash(sample_query)}"):
            st.session_state.query = sample_query
            st.experimental_rerun()
    
    # Set query from session state if available
    if hasattr(st.session_state, 'query'):
        st.sidebar.text_area("Current query:", value=st.session_state.query, key="current_query")
    
    # System information
    st.sidebar.subheader("ℹ️ System Info")
    st.sidebar.info("""
    **CRAG System Features:**
    - Multi-hop retrieval
    - Context-aware query expansion
    - Dynamic context window adjustment
    - Hybrid reranking
    - Performance analytics
    - Intelligent caching
    """)
    
    # Main content area
    if not query:
        st.info("👈 Enter a query in the sidebar to get started!")
        
        # Display system overview
        st.header("📊 CRAG System Overview")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("🎯 What is CRAG?")
            st.write("""
            **Contextual RAG (CRAG)** is an enhanced version of traditional RAG that:
            - Understands document structure and relationships
            - Uses multi-hop retrieval for better context
            - Applies intelligent reranking for improved relevance
            - Provides comprehensive performance analytics
            """)
        
        with col2:
            st.subheader("🚀 Key Benefits")
            st.write("""
            - **Better Context Understanding**: Leverages document hierarchy
            - **Improved Relevance**: Multi-factor scoring and reranking
            - **Performance Monitoring**: Real-time analytics and trends
            - **Intelligent Caching**: Faster response times
            - **Flexible Configuration**: Adjustable retrieval parameters
            """)
        
        # Display feature comparison
        st.subheader("📈 RAG vs CRAG Comparison")
        
        comparison_data = {
            "Feature": ["Retrieval Method", "Context Understanding", "Scoring", "Performance", "Analytics"],
            "Traditional RAG": ["Vector similarity", "Limited", "Single score", "Basic", "Minimal"],
            "CRAG": ["Multi-hop + Context", "Rich", "Multi-factor", "Optimized", "Comprehensive"]
        }
        
        st.table(comparison_data)
        
        # Common RAG Issues and Solutions
        st.subheader("🔧 Common Traditional RAG Issues & CRAG Solutions")
        
        issues_data = {
            "Issue": [
                "Poor context understanding",
                "Limited relevance scoring",
                "No performance monitoring",
                "Fixed chunk sizes",
                "No relationship awareness"
            ],
            "Traditional RAG Problem": [
                "Chunks lack structural context",
                "Single similarity score",
                "No visibility into performance",
                "Rigid chunk boundaries",
                "Isolated chunk retrieval"
            ],
            "CRAG Solution": [
                "Section hierarchy awareness",
                "Multi-factor hybrid scoring",
                "Real-time analytics dashboard",
                "Dynamic context adjustment",
                "Multi-hop relationship mapping"
            ]
        }
        
        st.table(issues_data)

if __name__ == "__main__":
    main()
