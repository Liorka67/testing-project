"""
Direct test of KnowledgeIndexer cache clearing functionality.
"""
import pytest
import tempfile
from pathlib import Path
from app.knowledge.indexer import KnowledgeIndexer


def test_knowledge_indexer_cache_clearing():
    """
    Test that KnowledgeIndexer properly clears cache when switching between documents.
    """
    # Create a single KnowledgeIndexer instance
    indexer = KnowledgeIndexer()
    
    # Document A content
    doc_a_content = "Restaurant license application process for business owners."
    
    # Document B content  
    doc_b_content = "Building permit application process for contractors."
    
    # STEP 1: Index Document A
    with tempfile.TemporaryDirectory() as temp_dir_a:
        doc_a_path = Path(temp_dir_a) / "doc_a.txt"
        doc_a_path.write_text(doc_a_content, encoding='utf-8')
        
        kb_a = indexer.index_folder(temp_dir_a)
        
        # Verify Document A is indexed
        assert len(kb_a.documents) == 1
        assert "restaurant" in kb_a.documents[0].content.lower()
        
        # Get context for restaurant-related query
        context_a = indexer.get_relevant_context("restaurant license")
        assert "restaurant" in context_a.lower()
        print(f"Document A context: {context_a[:100]}...")
    
    # STEP 2: Index Document B (should clear Document A cache)
    with tempfile.TemporaryDirectory() as temp_dir_b:
        doc_b_path = Path(temp_dir_b) / "doc_b.txt"
        doc_b_path.write_text(doc_b_content, encoding='utf-8')
        
        kb_b = indexer.index_folder(temp_dir_b)
        
        # Verify Document B is indexed
        assert len(kb_b.documents) == 1
        assert "building" in kb_b.documents[0].content.lower()
        
        # CRITICAL: Get context for building-related query should NOT contain restaurant content
        context_b = indexer.get_relevant_context("building permit")
        print(f"Document B context: {context_b[:100]}...")
        
        # Verify no contamination from Document A
        assert "restaurant" not in context_b.lower(), f"Document B context contaminated with Document A content: {context_b}"
        assert "building" in context_b.lower(), f"Document B context should contain building content: {context_b}"
        
        # Also test that restaurant queries return empty (no Document A content)
        restaurant_context = indexer.get_relevant_context("restaurant license")
        assert restaurant_context == "" or "restaurant" not in restaurant_context.lower(), \
            f"Restaurant query should not return Document A content after Document B indexing: {restaurant_context}"


if __name__ == "__main__":
    test_knowledge_indexer_cache_clearing()
    print("✅ KnowledgeIndexer cache clearing test passed!")