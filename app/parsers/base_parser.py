"""Abstract base class for document parsers"""

from abc import ABC, abstractmethod
from typing import List
from app.core.models import ParsedDocument, DocumentSection


class DocumentParser(ABC):
    """Abstract base class for all document parsers"""
    
    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse document and return structured content
        
        Args:
            file_path: Path to the document file
            
        Returns:
            ParsedDocument with content and structure
            
        Raises:
            FileNotFoundError: If file doesn't exist
            PermissionError: If file can't be read
            ValueError: If file format is invalid or corrupted
        """
        pass
    
    @abstractmethod
    def extract_chapters(self, parsed_doc: ParsedDocument) -> List[DocumentSection]:
        """
        Identify logical chapters from parsed content
        
        Args:
            parsed_doc: Previously parsed document
            
        Returns:
            List of DocumentSection objects representing chapters
        """
        pass
