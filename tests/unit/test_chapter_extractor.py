"""Unit tests for ChapterExtractor"""

import pytest
from app.parsers.chapter_extractor import ChapterExtractor
from app.core.models import ParsedDocument, DocumentSection, Chapter


class TestChapterExtractor:
    """Tests for ChapterExtractor class"""
    
    def test_instantiation(self):
        """Test creating a ChapterExtractor"""
        extractor = ChapterExtractor()
        assert extractor is not None
        assert extractor.min_chapter_length == 100
    
    def test_instantiation_with_custom_length(self):
        """Test creating ChapterExtractor with custom min length"""
        extractor = ChapterExtractor(min_chapter_length=50)
        assert extractor.min_chapter_length == 50
    
    def test_extract_from_document(self):
        """Test extracting chapters from parsed document"""
        sections = [
            DocumentSection(1, "Chapter 1", "Content for chapter 1" * 10, 0, 100),
            DocumentSection(2, "Chapter 2", "Content for chapter 2" * 10, 100, 200)
        ]
        parsed_doc = ParsedDocument(
            file_path="/path/to/doc.pdf",
            file_type="pdf",
            content="Full content",
            structure=sections
        )
        
        extractor = ChapterExtractor()
        chapters = extractor.extract_from_document(parsed_doc)
        
        assert len(chapters) == 2
        assert chapters[0].name == "Chapter 1"
        assert chapters[1].name == "Chapter 2"
        assert chapters[0].source_document == "/path/to/doc.pdf"
        assert chapters[0].id is not None
    
    def test_extract_filters_short_sections(self):
        """Test that short sections are filtered out"""
        sections = [
            DocumentSection(1, "Long Chapter", "Content" * 50, 0, 100),
            DocumentSection(2, "Short", "Too short", 100, 110)
        ]
        parsed_doc = ParsedDocument(
            file_path="/path/to/doc.pdf",
            file_type="pdf",
            content="Full content",
            structure=sections
        )
        
        extractor = ChapterExtractor(min_chapter_length=50)
        chapters = extractor.extract_from_document(parsed_doc)
        
        assert len(chapters) == 1
        assert chapters[0].name == "Long Chapter"
    
    def test_merge_chapters(self):
        """Test merging multiple chapters"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf"),
            Chapter(name="Chapter 2", content="Content 2", source_document="doc.pdf"),
            Chapter(name="Chapter 3", content="Content 3", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        merged = extractor.merge_chapters(chapters, [0, 1])
        
        assert "Chapter 1" in merged.name
        assert "Chapter 2" in merged.name
        assert "Content 1" in merged.content
        assert "Content 2" in merged.content
        assert "Content 3" not in merged.content
        assert len(merged.metadata['merged_from']) == 2
    
    def test_merge_chapters_with_custom_name(self):
        """Test merging chapters with custom name"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf"),
            Chapter(name="Chapter 2", content="Content 2", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        merged = extractor.merge_chapters(chapters, [0, 1], new_name="Combined Chapter")
        
        assert merged.name == "Combined Chapter"
        assert "Content 1" in merged.content
        assert "Content 2" in merged.content
    
    def test_merge_chapters_invalid_indices(self):
        """Test merging with invalid indices"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        
        with pytest.raises(ValueError):
            extractor.merge_chapters(chapters, [0, 5])
        
        with pytest.raises(ValueError):
            extractor.merge_chapters(chapters, [])
    
    def test_split_chapter(self):
        """Test splitting a chapter"""
        chapter = Chapter(
            name="Long Chapter",
            content="First part of content. Second part of content.",
            source_document="doc.pdf"
        )
        
        extractor = ChapterExtractor()
        first, second = extractor.split_chapter(chapter, 23)  # Split after "First part of content."
        
        assert first.name == "Long Chapter (Part 1)"
        assert second.name == "Long Chapter (Part 2)"
        assert "First part" in first.content
        assert "Second part" in second.content
        assert first.metadata['split_from'] == chapter.id
        assert second.metadata['split_from'] == chapter.id
    
    def test_split_chapter_with_custom_names(self):
        """Test splitting chapter with custom names"""
        chapter = Chapter(
            name="Long Chapter",
            content="First part. Second part.",
            source_document="doc.pdf"
        )
        
        extractor = ChapterExtractor()
        first, second = extractor.split_chapter(
            chapter, 12,
            first_name="Part A",
            second_name="Part B"
        )
        
        assert first.name == "Part A"
        assert second.name == "Part B"
    
    def test_split_chapter_invalid_position(self):
        """Test splitting with invalid position"""
        chapter = Chapter(
            name="Chapter",
            content="Content here",
            source_document="doc.pdf"
        )
        
        extractor = ChapterExtractor()
        
        with pytest.raises(ValueError):
            extractor.split_chapter(chapter, 0)
        
        with pytest.raises(ValueError):
            extractor.split_chapter(chapter, 1000)
    
    def test_add_chapter_at_end(self):
        """Test adding chapter at end"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf"),
            Chapter(name="Chapter 2", content="Content 2", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        new_chapters = extractor.add_chapter(
            chapters,
            name="New Chapter",
            content="New content",
            description="Added chapter"
        )
        
        assert len(new_chapters) == 3
        assert new_chapters[2].name == "New Chapter"
        assert new_chapters[2].content == "New content"
        assert new_chapters[2].metadata['manually_added'] is True
    
    def test_add_chapter_at_position(self):
        """Test adding chapter at specific position"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf"),
            Chapter(name="Chapter 3", content="Content 3", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        new_chapters = extractor.add_chapter(
            chapters,
            name="Chapter 2",
            content="Content 2",
            position=1
        )
        
        assert len(new_chapters) == 3
        assert new_chapters[1].name == "Chapter 2"
        assert new_chapters[0].name == "Chapter 1"
        assert new_chapters[2].name == "Chapter 3"
    
    def test_remove_chapter(self):
        """Test removing a chapter"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf"),
            Chapter(name="Chapter 2", content="Content 2", source_document="doc.pdf"),
            Chapter(name="Chapter 3", content="Content 3", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        new_chapters = extractor.remove_chapter(chapters, 1)
        
        assert len(new_chapters) == 2
        assert new_chapters[0].name == "Chapter 1"
        assert new_chapters[1].name == "Chapter 3"
    
    def test_remove_chapter_invalid_index(self):
        """Test removing chapter with invalid index"""
        chapters = [
            Chapter(name="Chapter 1", content="Content 1", source_document="doc.pdf")
        ]
        
        extractor = ChapterExtractor()
        
        with pytest.raises(ValueError):
            extractor.remove_chapter(chapters, 5)
        
        with pytest.raises(ValueError):
            extractor.remove_chapter(chapters, -1)
    
    def test_rename_chapter(self):
        """Test renaming a chapter"""
        chapter = Chapter(
            name="Old Name",
            content="Content here",
            description="Old description",
            source_document="doc.pdf"
        )
        
        extractor = ChapterExtractor()
        renamed = extractor.rename_chapter(chapter, "New Name")
        
        assert renamed.name == "New Name"
        assert renamed.content == chapter.content
        assert renamed.id == chapter.id  # ID should be preserved
        assert renamed.metadata['renamed_from'] == "Old Name"
    
    def test_rename_chapter_with_description(self):
        """Test renaming chapter with new description"""
        chapter = Chapter(
            name="Old Name",
            content="Content",
            description="Old description",
            source_document="doc.pdf"
        )
        
        extractor = ChapterExtractor()
        renamed = extractor.rename_chapter(
            chapter,
            "New Name",
            new_description="New description"
        )
        
        assert renamed.name == "New Name"
        assert renamed.description == "New description"
