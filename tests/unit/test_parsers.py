"""Unit tests for document parsers"""

import pytest
from pathlib import Path
from app.parsers.parser_factory import ParserFactory
from app.parsers.pdf_parser import PDFParser
from app.parsers.docx_parser import DOCXParser
from app.parsers.text_parser import TextParser


class TestParserFactory:
    """Tests for ParserFactory"""
    
    def test_instantiation(self):
        """Test creating a ParserFactory"""
        factory = ParserFactory()
        assert factory is not None
    
    def test_get_supported_formats(self):
        """Test getting supported formats"""
        factory = ParserFactory()
        formats = factory.get_supported_formats()
        assert '.pdf' in formats
        assert '.docx' in formats
        assert '.txt' in formats
        assert '.md' in formats
    
    def test_is_supported_pdf(self):
        """Test checking if PDF is supported"""
        factory = ParserFactory()
        assert factory.is_supported('document.pdf') is True
        assert factory.is_supported('document.PDF') is True
    
    def test_is_supported_docx(self):
        """Test checking if DOCX is supported"""
        factory = ParserFactory()
        assert factory.is_supported('document.docx') is True
        assert factory.is_supported('document.DOCX') is True
    
    def test_is_supported_txt(self):
        """Test checking if TXT is supported"""
        factory = ParserFactory()
        assert factory.is_supported('document.txt') is True
        assert factory.is_supported('document.TXT') is True
    
    def test_is_supported_markdown(self):
        """Test checking if Markdown is supported"""
        factory = ParserFactory()
        assert factory.is_supported('document.md') is True
        assert factory.is_supported('document.markdown') is True
    
    def test_is_not_supported(self):
        """Test checking unsupported format"""
        factory = ParserFactory()
        assert factory.is_supported('document.xyz') is False
        assert factory.is_supported('document.doc') is False
    
    def test_get_parser_pdf(self):
        """Test getting PDF parser"""
        factory = ParserFactory()
        parser = factory.get_parser('document.pdf')
        assert isinstance(parser, PDFParser)
    
    def test_get_parser_docx(self):
        """Test getting DOCX parser"""
        factory = ParserFactory()
        parser = factory.get_parser('document.docx')
        assert isinstance(parser, DOCXParser)
    
    def test_get_parser_txt(self):
        """Test getting text parser"""
        factory = ParserFactory()
        parser = factory.get_parser('document.txt')
        assert isinstance(parser, TextParser)
    
    def test_get_parser_markdown(self):
        """Test getting Markdown parser"""
        factory = ParserFactory()
        parser = factory.get_parser('document.md')
        assert isinstance(parser, TextParser)
    
    def test_get_parser_unsupported(self):
        """Test getting parser for unsupported format"""
        factory = ParserFactory()
        parser = factory.get_parser('document.xyz')
        assert parser is None


class TestTextParser:
    """Tests for TextParser"""
    
    def test_parse_simple_text(self, tmp_path):
        """Test parsing simple text file"""
        # Create a temporary text file
        test_file = tmp_path / "test.txt"
        test_file.write_text("This is a test document.\n\nWith multiple paragraphs.")
        
        parser = TextParser()
        parsed_doc = parser.parse(str(test_file))
        
        assert parsed_doc.file_type == 'txt'
        assert "test document" in parsed_doc.content
        assert len(parsed_doc.structure) > 0
    
    def test_parse_markdown_with_headings(self, tmp_path):
        """Test parsing Markdown with headings"""
        # Create a temporary Markdown file
        test_file = tmp_path / "test.md"
        content = """# Main Heading

This is content under main heading.

## Sub Heading

This is content under sub heading.

### Sub Sub Heading

More content here.
"""
        test_file.write_text(content)
        
        parser = TextParser()
        parsed_doc = parser.parse(str(test_file))
        
        assert parsed_doc.file_type == 'md'
        assert parsed_doc.metadata['is_markdown'] is True
        assert len(parsed_doc.structure) == 3
        assert parsed_doc.structure[0].title == "Main Heading"
        assert parsed_doc.structure[0].level == 1
        assert parsed_doc.structure[1].title == "Sub Heading"
        assert parsed_doc.structure[1].level == 2
        assert parsed_doc.structure[2].title == "Sub Sub Heading"
        assert parsed_doc.structure[2].level == 3
    
    def test_parse_file_not_found(self):
        """Test parsing non-existent file"""
        parser = TextParser()
        with pytest.raises(FileNotFoundError):
            parser.parse("nonexistent.txt")
    
    def test_parse_empty_file(self, tmp_path):
        """Test parsing empty file"""
        test_file = tmp_path / "empty.txt"
        test_file.write_text("")
        
        parser = TextParser()
        parsed_doc = parser.parse(str(test_file))
        
        assert parsed_doc.content == ""
        assert len(parsed_doc.structure) == 1  # Should create default section
    
    def test_extract_chapters(self, tmp_path):
        """Test extracting chapters"""
        test_file = tmp_path / "test.md"
        content = "# Chapter 1\n\nContent 1\n\n# Chapter 2\n\nContent 2"
        test_file.write_text(content)
        
        parser = TextParser()
        parsed_doc = parser.parse(str(test_file))
        chapters = parser.extract_chapters(parsed_doc)
        
        assert len(chapters) == 2
        assert chapters[0].title == "Chapter 1"
        assert chapters[1].title == "Chapter 2"


class TestPDFParser:
    """Tests for PDFParser"""
    
    def test_parse_file_not_found(self):
        """Test parsing non-existent PDF"""
        parser = PDFParser()
        with pytest.raises(FileNotFoundError):
            parser.parse("nonexistent.pdf")


class TestDOCXParser:
    """Tests for DOCXParser"""
    
    def test_parse_file_not_found(self):
        """Test parsing non-existent DOCX"""
        parser = DOCXParser()
        with pytest.raises(FileNotFoundError):
            parser.parse("nonexistent.docx")


class TestParserIntegration:
    """Integration tests for parser workflow"""
    
    def test_factory_to_parser_workflow(self, tmp_path):
        """Test complete workflow from factory to parsing"""
        # Create test file
        test_file = tmp_path / "test.md"
        content = "# Test Document\n\nThis is test content."
        test_file.write_text(content)
        
        # Use factory to get parser
        factory = ParserFactory()
        parser = factory.get_parser(str(test_file))
        
        assert parser is not None
        
        # Parse document
        parsed_doc = parser.parse(str(test_file))
        
        assert parsed_doc.file_type == 'md'
        assert "Test Document" in parsed_doc.content
        assert len(parsed_doc.structure) > 0
    
    def test_parse_and_extract_chapters(self, tmp_path):
        """Test parsing and extracting chapters"""
        # Create test file
        test_file = tmp_path / "test.md"
        content = """# Chapter 1

Content for chapter 1 with enough text to pass minimum length requirements.

# Chapter 2

Content for chapter 2 with enough text to pass minimum length requirements.
"""
        test_file.write_text(content)
        
        # Parse
        parser = TextParser()
        parsed_doc = parser.parse(str(test_file))
        
        # Extract chapters
        chapters = parser.extract_chapters(parsed_doc)
        
        assert len(chapters) == 2
        assert chapters[0].title == "Chapter 1"
        assert chapters[1].title == "Chapter 2"
