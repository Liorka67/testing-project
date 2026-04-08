"""Text and Markdown document parser"""

import logging
import re
from pathlib import Path
from typing import List
from app.parsers.base_parser import DocumentParser
from app.core.models import ParsedDocument, DocumentSection


logger = logging.getLogger(__name__)


class TextParser(DocumentParser):
    """Parser for plain text and Markdown documents"""
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse text/markdown document and extract content
        
        Args:
            file_path: Path to text or markdown file
            
        Returns:
            ParsedDocument with extracted content
            
        Raises:
            FileNotFoundError: If file doesn't exist
            UnicodeDecodeError: If file encoding is not supported
        """
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Try multiple encodings
        encodings = ['utf-8', 'utf-8-sig', 'latin-1', 'cp1252']
        content = None
        used_encoding = None
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as file:
                    content = file.read()
                used_encoding = encoding
                break
            except UnicodeDecodeError:
                continue
        
        if content is None:
            raise UnicodeDecodeError(
                'unknown', b'', 0, 1,
                f"Could not decode file with any of: {encodings}"
            )
        
        if not content.strip():
            logger.warning(f"File is empty: {file_path}")
        
        # Determine if it's Markdown based on extension
        is_markdown = path.suffix.lower() in ['.md', '.markdown']
        
        # Extract structure
        if is_markdown:
            structure = self._extract_markdown_structure(content)
        else:
            structure = self._extract_text_structure(content)
        
        return ParsedDocument(
            file_path=str(path),
            file_type='md' if is_markdown else 'txt',
            content=content,
            structure=structure,
            metadata={
                'encoding': used_encoding,
                'is_markdown': is_markdown,
                'parser': 'TextParser'
            }
        )
    
    def extract_chapters(self, parsed_doc: ParsedDocument) -> List[DocumentSection]:
        """
        Extract chapters from parsed text document
        
        Args:
            parsed_doc: Previously parsed document
            
        Returns:
            List of DocumentSection objects
        """
        return parsed_doc.structure
    
    def _extract_markdown_structure(self, content: str) -> List[DocumentSection]:
        """
        Extract structure from Markdown using heading syntax
        
        Markdown headings:
        # Heading 1
        ## Heading 2
        ### Heading 3
        etc.
        
        Args:
            content: Markdown content
            
        Returns:
            List of DocumentSection objects
        """
        sections = []
        lines = content.split('\n')
        
        # Regex to match Markdown headings
        heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$')
        
        current_position = 0
        i = 0
        
        while i < len(lines):
            line = lines[i]
            match = heading_pattern.match(line)
            
            if match:
                hashes = match.group(1)
                title = match.group(2).strip()
                level = len(hashes)
                
                # Find content until next heading
                content_lines = []
                j = i + 1
                while j < len(lines):
                    if heading_pattern.match(lines[j]):
                        break
                    content_lines.append(lines[j])
                    j += 1
                
                section_content = '\n'.join(content_lines).strip()
                section_length = len(line) + len(section_content) + (j - i)
                
                sections.append(DocumentSection(
                    level=level,
                    title=title,
                    content=section_content,
                    start_position=current_position,
                    end_position=current_position + section_length
                ))
                
                i = j
            else:
                i += 1
            
            current_position += len(line) + 1
        
        # If no headings found, create one section
        if not sections:
            sections.append(DocumentSection(
                level=1,
                title="Document Content",
                content=content,
                start_position=0,
                end_position=len(content)
            ))
        
        logger.info(f"Extracted {len(sections)} sections from Markdown")
        return sections
    
    def _extract_text_structure(self, content: str) -> List[DocumentSection]:
        """
        Extract structure from plain text using heuristics
        
        Heuristics for plain text:
        - Lines that are short and followed by blank lines
        - Lines in ALL CAPS
        - Lines starting with numbers (1., 1.1, etc.)
        
        Args:
            content: Plain text content
            
        Returns:
            List of DocumentSection objects
        """
        sections = []
        lines = content.split('\n')
        
        current_position = 0
        i = 0
        
        while i < len(lines):
            line = lines[i].strip()
            
            # Skip empty lines
            if not line:
                current_position += len(lines[i]) + 1
                i += 1
                continue
            
            # Check if line is a potential heading
            is_heading = False
            level = 1
            
            if len(line) < 100:
                # ALL CAPS heading
                if line.isupper() and len(line.split()) > 1:
                    is_heading = True
                    level = 1
                # Numbered heading (1., 1.1, etc.)
                elif line[0].isdigit() and '.' in line[:10]:
                    is_heading = True
                    level = line.split()[0].count('.') + 1
                # Followed by blank line
                elif i + 1 < len(lines) and not lines[i + 1].strip():
                    is_heading = True
                    level = 2
            
            if is_heading:
                # Find content until next heading
                content_lines = []
                j = i + 1
                while j < len(lines):
                    next_line = lines[j].strip()
                    if next_line and self._is_likely_heading(next_line):
                        break
                    content_lines.append(lines[j])
                    j += 1
                
                section_content = '\n'.join(content_lines).strip()
                section_length = len(lines[i]) + len(section_content) + (j - i)
                
                sections.append(DocumentSection(
                    level=min(level, 6),
                    title=line,
                    content=section_content,
                    start_position=current_position,
                    end_position=current_position + section_length
                ))
                
                i = j
            else:
                i += 1
            
            current_position += len(lines[i - 1] if i > 0 else lines[0]) + 1
        
        # If no headings found, create one section
        if not sections:
            sections.append(DocumentSection(
                level=1,
                title="Document Content",
                content=content,
                start_position=0,
                end_position=len(content)
            ))
        
        logger.info(f"Extracted {len(sections)} sections from plain text")
        return sections
    
    def _is_likely_heading(self, line: str) -> bool:
        """Check if line is likely a heading"""
        if len(line) > 100:
            return False
        if line.isupper() and len(line.split()) > 1:
            return True
        if line and line[0].isdigit() and '.' in line[:10]:
            return True
        return False
