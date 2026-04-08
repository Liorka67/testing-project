"""PDF document parser using PyPDF2 and PyMuPDF"""

import logging
import base64
from pathlib import Path
from typing import List
import PyPDF2
try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

from app.parsers.base_parser import DocumentParser
from app.core.models import ParsedDocument, DocumentSection


logger = logging.getLogger(__name__)


class PDFParser(DocumentParser):
    """Parser for PDF documents"""
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse PDF document and extract content and images

        Args:
            file_path: Path to PDF file

        Returns:
            ParsedDocument with extracted content and images

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If PDF is corrupted or password-protected
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"PDF file not found: {file_path}")

        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)

                # Check if PDF is encrypted
                if pdf_reader.is_encrypted:
                    logger.error(f"PDF is password-protected: {file_path}")
                    raise ValueError("PDF is password-protected. Please provide an unencrypted version.")

                # Extract text from all pages
                full_content = []
                for page_num, page in enumerate(pdf_reader.pages):
                    try:
                        text = page.extract_text()
                        if text:
                            full_content.append(text)
                    except Exception as e:
                        logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")

                content = "\n\n".join(full_content)

                if not content.strip():
                    logger.warning(f"No text content extracted from PDF: {file_path}")

                # Extract basic structure (simplified for MVP)
                structure = self._extract_structure(content)

                # Extract images from PDF
                images = self.extract_images(file_path)
                if images:
                    logger.info(f"Extracted {len(images)} images from PDF")

                return ParsedDocument(
                    file_path=str(path),
                    file_type='pdf',
                    content=content,
                    structure=structure,
                    images=images,
                    metadata={
                        'num_pages': len(pdf_reader.pages),
                        'num_images': len(images),
                        'parser': 'PDFParser'
                    }
                )
        
        except PyPDF2.errors.PdfReadError as e:
            logger.error(f"Failed to read PDF file: {e}")
            raise ValueError(f"PDF file is corrupted or invalid: {file_path}")
        except Exception as e:
            logger.error(f"Unexpected error parsing PDF: {e}")
            raise
    
    def extract_images(self, file_path: str) -> List[str]:
        """
        Extract images from PDF file and return as base64-encoded strings

        Uses PyMuPDF (fitz) if available for efficient image extraction.
        Falls back gracefully if library not installed.

        Args:
            file_path: Path to PDF file

        Returns:
            List of base64-encoded image strings (PNG format)
        """
        images = []

        # Use PyMuPDF if available for better image extraction
        if fitz:
            try:
                doc = fitz.open(file_path)
                for page_num in range(len(doc)):
                    page = doc[page_num]
                    image_list = page.get_images()

                    for img_index in image_list:
                        try:
                            xref = img_index[0]
                            pix = fitz.Pixmap(doc, xref)

                            # Convert to PNG if needed
                            if pix.n - pix.alpha < 4:  # GRAY or RGB
                                img_data = pix.tobytes("png")
                            else:  # CMYK
                                pix = fitz.Pixmap(fitz.csRGB, pix)
                                img_data = pix.tobytes("png")

                            # Encode to base64
                            image_base64 = base64.b64encode(img_data).decode('utf-8')
                            images.append(image_base64)
                        except Exception as e:
                            logger.warning(f"Failed to extract image {img_index} from page {page_num + 1}: {e}")

                doc.close()
                logger.debug(f"Extracted {len(images)} images from PDF using PyMuPDF")
            except Exception as e:
                logger.warning(f"Error extracting images from PDF using PyMuPDF: {e}")
        else:
            logger.debug("PyMuPDF (fitz) not available for image extraction")

        return images

    def extract_chapters(self, parsed_doc: ParsedDocument) -> List[DocumentSection]:
        """
        Extract chapters from parsed PDF document

        Args:
            parsed_doc: Previously parsed document

        Returns:
            List of DocumentSection objects
        """
        return parsed_doc.structure
    
    def _extract_structure(self, content: str) -> List[DocumentSection]:
        """
        Extract document structure using heuristics
        
        Note: PDF heading detection is limited without font information.
        This implementation uses simple heuristics:
        - Lines that are short (< 100 chars)
        - Lines that are followed by blank lines
        - Lines that start with numbers (1., 1.1, etc.)
        - Lines in ALL CAPS
        
        Args:
            content: Full document text
            
        Returns:
            List of DocumentSection objects
        """
        sections = []
        lines = content.split('\n')
        
        current_position = 0
        for i, line in enumerate(lines):
            line_stripped = line.strip()
            
            # Skip empty lines
            if not line_stripped:
                current_position += len(line) + 1
                continue
            
            # Heuristic: Detect potential headings
            is_heading = False
            level = 1
            
            # Check if line is short (potential heading)
            if len(line_stripped) < 100:
                # Check if ALL CAPS (likely heading)
                if line_stripped.isupper() and len(line_stripped.split()) > 1:
                    is_heading = True
                    level = 1
                # Check if starts with number pattern (1., 1.1, etc.)
                elif line_stripped[0].isdigit() and '.' in line_stripped[:10]:
                    is_heading = True
                    # Count dots to determine level
                    level = line_stripped.split()[0].count('.') + 1
                # Check if followed by blank line
                elif i + 1 < len(lines) and not lines[i + 1].strip():
                    is_heading = True
                    level = 2
            
            if is_heading:
                # Find content until next heading or end
                content_lines = []
                j = i + 1
                while j < len(lines):
                    next_line = lines[j].strip()
                    if next_line and self._is_likely_heading(next_line):
                        break
                    content_lines.append(lines[j])
                    j += 1
                
                section_content = '\n'.join(content_lines).strip()
                end_position = current_position + len(line) + len(section_content)
                
                sections.append(DocumentSection(
                    level=min(level, 6),  # Cap at level 6
                    title=line_stripped,
                    content=section_content,
                    start_position=current_position,
                    end_position=end_position
                ))
            
            current_position += len(line) + 1
        
        # If no sections found, create one section with all content
        if not sections:
            sections.append(DocumentSection(
                level=1,
                title="Document Content",
                content=content,
                start_position=0,
                end_position=len(content)
            ))
        
        logger.info(f"Extracted {len(sections)} sections from PDF")
        return sections
    
    def _is_likely_heading(self, line: str) -> bool:
        """Check if line is likely a heading"""
        if len(line) > 100:
            return False
        if line.isupper() and len(line.split()) > 1:
            return True
        if line[0].isdigit() and '.' in line[:10]:
            return True
        return False
