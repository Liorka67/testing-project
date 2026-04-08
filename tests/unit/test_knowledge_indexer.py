"""Unit tests for KnowledgeIndexer"""

import pytest
import json
from pathlib import Path
from app.knowledge.indexer import KnowledgeIndexer
from app.core.models import KnowledgeBase, KnowledgeDocument


class TestKnowledgeIndexer:
    """Tests for KnowledgeIndexer class"""
    
    def test_instantiation(self):
        """Test creating a KnowledgeIndexer"""
        indexer = KnowledgeIndexer()
        assert indexer is not None
        assert indexer.max_folder_size_gb == 1.0
    
    def test_instantiation_with_custom_size(self):
        """Test creating KnowledgeIndexer with custom max size"""
        indexer = KnowledgeIndexer(max_folder_size_gb=2.0)
        assert indexer.max_folder_size_gb == 2.0
    
    def test_index_folder_not_found(self):
        """Test indexing non-existent folder"""
        indexer = KnowledgeIndexer()
        with pytest.raises(FileNotFoundError):
            indexer.index_folder("/nonexistent/folder")
    
    def test_index_folder_not_directory(self, tmp_path):
        """Test indexing a file instead of directory"""
        test_file = tmp_path / "file.txt"
        test_file.write_text("content")
        
        indexer = KnowledgeIndexer()
        with pytest.raises(ValueError, match="not a directory"):
            indexer.index_folder(str(test_file))
    
    def test_index_empty_folder(self, tmp_path):
        """Test indexing empty folder"""
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        assert kb.folder_path == str(tmp_path)
        assert len(kb.documents) == 0
        assert kb.total_size_bytes == 0
    
    def test_index_folder_with_text_files(self, tmp_path):
        """Test indexing folder with text files"""
        # Create test files
        file1 = tmp_path / "doc1.txt"
        file1.write_text("This is document one about authentication.")
        
        file2 = tmp_path / "doc2.md"
        file2.write_text("# Document Two\n\nThis is about authorization.")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        assert len(kb.documents) == 2
        assert kb.folder_path == str(tmp_path)
        assert kb.total_size_bytes > 0
        
        # Check documents were indexed
        doc_paths = [doc.file_path for doc in kb.documents]
        assert str(file1) in doc_paths
        assert str(file2) in doc_paths
    
    def test_index_folder_filters_unsupported_files(self, tmp_path):
        """Test that unsupported file types are filtered out"""
        # Create supported and unsupported files
        (tmp_path / "doc.txt").write_text("Supported file")
        (tmp_path / "image.jpg").write_text("Unsupported file")
        (tmp_path / "data.xyz").write_text("Unsupported file")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        # Only .txt should be indexed
        assert len(kb.documents) == 1
        assert kb.documents[0].file_type == 'txt'
    
    def test_index_folder_recursive(self, tmp_path):
        """Test indexing folder recursively"""
        # Create nested structure
        subfolder = tmp_path / "subfolder"
        subfolder.mkdir()
        
        (tmp_path / "root.txt").write_text("Root document")
        (subfolder / "nested.txt").write_text("Nested document")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        # Should find both files
        assert len(kb.documents) == 2
    
    def test_index_folder_caches_result(self, tmp_path):
        """Test that indexing caches the result"""
        (tmp_path / "doc.txt").write_text("Test document")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        # Check cache
        assert indexer._cached_index is not None
        assert indexer._cached_folder_path == str(tmp_path)
        assert len(indexer._cached_index.documents) == 1
    
    def test_extract_keywords(self):
        """Test keyword extraction"""
        indexer = KnowledgeIndexer()
        text = "The user authentication system requires secure password validation."
        
        keywords = indexer._extract_keywords(text)
        
        # Should extract meaningful keywords
        assert "user" in keywords
        assert "authentication" in keywords
        assert "system" in keywords
        assert "secure" in keywords
        assert "password" in keywords
        assert "validation" in keywords
        
        # Should filter out common stop words
        assert "the" not in keywords
    
    def test_extract_keywords_filters_short_words(self):
        """Test that short words are filtered"""
        indexer = KnowledgeIndexer()
        text = "A big cat is on it"
        
        keywords = indexer._extract_keywords(text)
        
        # Should filter words < 3 chars
        assert "big" in keywords
        assert "cat" in keywords
        # Short words and stop words filtered
        assert "a" not in keywords
        assert "is" not in keywords
        assert "on" not in keywords
        assert "it" not in keywords
    
    def test_extract_keywords_unique(self):
        """Test that keywords are unique"""
        indexer = KnowledgeIndexer()
        text = "test test test document document"
        
        keywords = indexer._extract_keywords(text)
        
        # Should return unique keywords
        assert keywords.count("test") == 1
        assert keywords.count("document") == 1
    
    def test_get_relevant_context_no_knowledge_base(self):
        """Test context retrieval with no knowledge base"""
        indexer = KnowledgeIndexer()
        context = indexer.get_relevant_context("test query")
        
        assert context == ""
    
    def test_get_relevant_context_with_matching_keywords(self, tmp_path):
        """Test context retrieval with matching keywords"""
        # Create knowledge documents
        (tmp_path / "auth.txt").write_text(
            "User authentication requires username and password validation. "
            "The system must verify credentials securely."
        )
        (tmp_path / "api.txt").write_text(
            "API endpoints provide access to system resources. "
            "Authentication tokens are required for all requests."
        )
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        # Query for authentication-related content
        context = indexer.get_relevant_context("authentication password", kb)
        
        assert context != ""
        assert "authentication" in context.lower()
        assert "password" in context.lower()
    
    def test_get_relevant_context_no_matches(self, tmp_path):
        """Test context retrieval with no matching keywords"""
        (tmp_path / "doc.txt").write_text("This document is about something else.")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(tmp_path))
        
        # Query for unrelated content
        context = indexer.get_relevant_context("nonexistent keywords", kb)
        
        # Should return empty or minimal context
        assert len(context) < 100
    
    def test_get_relevant_context_uses_cached_kb(self, tmp_path):
        """Test that context retrieval uses cached knowledge base"""
        (tmp_path / "doc.txt").write_text("Test document with authentication info.")
        
        indexer = KnowledgeIndexer()
        indexer.index_folder(str(tmp_path))
        
        # Should use cached KB
        context = indexer.get_relevant_context("authentication")
        
        assert context != ""
        assert "authentication" in context.lower()
    
    def test_refresh_index(self, tmp_path):
        """Test refreshing index"""
        file1 = tmp_path / "doc1.txt"
        file1.write_text("Original document")
        
        indexer = KnowledgeIndexer()
        kb1 = indexer.index_folder(str(tmp_path))
        assert len(kb1.documents) == 1
        
        # Add another file
        file2 = tmp_path / "doc2.txt"
        file2.write_text("New document")
        
        # Refresh index
        kb2 = indexer.refresh_index()
        assert len(kb2.documents) == 2
    
    def test_refresh_index_with_path(self, tmp_path):
        """Test refreshing index with explicit path"""
        (tmp_path / "doc.txt").write_text("Test document")
        
        indexer = KnowledgeIndexer()
        kb = indexer.refresh_index(str(tmp_path))
        
        assert len(kb.documents) == 1
    
    def test_refresh_index_no_path_error(self):
        """Test refresh without path and no cache"""
        indexer = KnowledgeIndexer()
        with pytest.raises(ValueError, match="No folder path"):
            indexer.refresh_index()
    
    def test_save_and_load_index(self, tmp_path):
        """Test saving and loading index"""
        # Create knowledge folder
        knowledge_folder = tmp_path / "knowledge"
        knowledge_folder.mkdir()
        (knowledge_folder / "doc.txt").write_text("Test document content")
        
        # Index and save
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(knowledge_folder))
        
        index_file = tmp_path / "index.json"
        indexer.save_index(kb, str(index_file))
        
        assert index_file.exists()
        
        # Load index
        indexer2 = KnowledgeIndexer()
        kb_loaded = indexer2.load_index(str(index_file))
        
        assert kb_loaded.folder_path == kb.folder_path
        assert len(kb_loaded.documents) == len(kb.documents)
        assert kb_loaded.documents[0].content == kb.documents[0].content
    
    def test_load_index_not_found(self):
        """Test loading non-existent index"""
        indexer = KnowledgeIndexer()
        with pytest.raises(FileNotFoundError):
            indexer.load_index("/nonexistent/index.json")
    
    def test_load_index_caches_result(self, tmp_path):
        """Test that loading index caches the result"""
        # Create and save index
        knowledge_folder = tmp_path / "knowledge"
        knowledge_folder.mkdir()
        (knowledge_folder / "doc.txt").write_text("Test")
        
        indexer = KnowledgeIndexer()
        kb = indexer.index_folder(str(knowledge_folder))
        
        index_file = tmp_path / "index.json"
        indexer.save_index(kb, str(index_file))
        
        # Load index
        indexer2 = KnowledgeIndexer()
        indexer2.load_index(str(index_file))
        
        # Check cache
        assert indexer2._cached_index is not None
        assert indexer2._cached_folder_path == str(knowledge_folder)
    
    def test_extract_snippet(self):
        """Test snippet extraction"""
        indexer = KnowledgeIndexer()
        content = "This is a long document. " * 50  # Long content
        content += "Important authentication information here. "
        content += "More content. " * 50
        
        snippet = indexer._extract_snippet(content, ["authentication"], snippet_length=100)
        
        assert "authentication" in snippet.lower()
        assert len(snippet) <= 200  # Approximate (with ellipsis)
        assert "..." in snippet  # Should have ellipsis
