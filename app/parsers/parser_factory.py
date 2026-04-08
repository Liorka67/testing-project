"""Factory for selecting appropriate document parser"""

import logging
from pathlib import Path
from typing import Optional
from app.parsers.base_parser import DocumentParser


logger = logging.getLogger(__name__)


class ParserFactory:
    """Factory class to select appropriate parser based on file extension"""
    
    def __init__(self):
        self._parsers = {}
        self._register_parsers()
    
    def _register_parsers(self):
        """Register all available parsers"""
        # Import parsers here to avoid circular imports
        from app.parsers.pdf_parser import PDFParser
        from app.parsers.docx_parser import DOCXParser
        from app.parsers.text_parser import TextParser
        
        self._parsers['.pdf'] = PDFParser
        self._parsers['.docx'] = DOCXParser
        self._parsers['.txt'] = TextParser
        self._parsers['.md'] = TextParser
        self._parsers['.markdown'] = TextParser
    
    def get_parser(self, file_path: str) -> Optional[DocumentParser]:
        """
        Get appropriate parser for the given file
        
        Args:
            file_path: Path to the document file
            
        Returns:
            DocumentParser instance or None if format not supported
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        
        parser_class = self._parsers.get(extension)
        if parser_class:
            logger.info(f"Selected {parser_class.__name__} for {extension} file")
            return parser_class()
        
        logger.warning(f"No parser available for file extension: {extension}")
        return None
    
    def is_supported(self, file_path: str) -> bool:
        """
        Check if file format is supported
        
        Args:
            file_path: Path to the document file
            
        Returns:
            True if format is supported, False otherwise
        """
        path = Path(file_path)
        extension = path.suffix.lower()
        return extension in self._parsers
    
    def get_supported_formats(self) -> list:
        """
        Get list of supported file extensions
        
        Returns:
            List of supported extensions (e.g., ['.pdf', '.docx', '.txt'])
        """
        return list(self._parsers.keys())
