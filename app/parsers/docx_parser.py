"""DOCX document parser using python-docx"""

import logging
import base64
from pathlib import Path
from typing import List
import docx
from app.parsers.base_parser import DocumentParser
from app.core.models import ParsedDocument, DocumentSection


logger = logging.getLogger(__name__)


class DOCXParser(DocumentParser):
    """Parser for DOCX (Microsoft Word) documents"""
    
    def parse(self, file_path: str) -> ParsedDocument:
        """
        Parse DOCX document and extract content and images

        Args:
            file_path: Path to DOCX file

        Returns:
            ParsedDocument with extracted content and images

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If DOCX is corrupted or invalid
        """
        path = Path(file_path)

        if not path.exists():
            raise FileNotFoundError(f"DOCX file not found: {file_path}")

        try:
            doc = docx.Document(file_path)

            # Extract all paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)

            content = "\n\n".join(paragraphs)

            if not content.strip():
                logger.warning(f"No text content extracted from DOCX: {file_path}")

            # Extract structure based on heading styles
            structure = self._extract_structure(doc)

            # Extract images from document
            images = self.extract_images(file_path)
            if images:
                logger.info(f"Extracted {len(images)} images from DOCX")

            return ParsedDocument(
                file_path=str(path),
                file_type='docx',
                content=content,
                structure=structure,
                images=images,
                metadata={
                    'num_paragraphs': len(doc.paragraphs),
                    'num_images': len(images),
                    'parser': 'DOCXParser'
                }
            )
        
        except docx.opc.exceptions.PackageNotFoundError:
            logger.error(f"Invalid DOCX file: {file_path}")
            raise ValueError(f"File is not a valid DOCX document: {file_path}")
        except Exception as e:
            logger.error(f"Unexpected error parsing DOCX: {e}")
            raise
    
    def extract_images(self, file_path: str) -> List[str]:
        """
        Extract images from DOCX file and return as base64-encoded strings

        Args:
            file_path: Path to DOCX file

        Returns:
            List of base64-encoded image strings (PNG format)
        """
        images = []
        try:
            doc = docx.Document(file_path)

            # Extract images from document parts
            for rel in doc.part.rels.values():
                if "image" in rel.target_ref:
                    try:
                        image_part = rel.target_part
                        image_blob = image_part.blob

                        # Convert to base64
                        image_base64 = base64.b64encode(image_blob).decode('utf-8')
                        images.append(image_base64)
                    except Exception as e:
                        logger.warning(f"Failed to extract image: {e}")

            logger.debug(f"Extracted {len(images)} images from DOCX")
        except Exception as e:
            logger.warning(f"Error extracting images from DOCX: {e}")

        return images

    def extract_chapters(self, parsed_doc: ParsedDocument) -> List[DocumentSection]:
        """
        Extract chapters from parsed DOCX document

        Args:
            parsed_doc: Previously parsed document

        Returns:
            List of DocumentSection objects
        """
        return parsed_doc.structure
    
    def _extract_structure(self, doc) -> List[DocumentSection]:
        """
        Extract document structure based on heading styles
        
        DOCX provides explicit heading styles (Heading 1, Heading 2, etc.)
        which makes structure extraction more reliable than PDF.
        
        Args:
            doc: python-docx Document object
            
        Returns:
            List of DocumentSection objects
        """
        sections = []
        current_position = 0
        
        # Track current heading and its content
        current_heading = None
        current_content = []
        current_level = 0
        current_start = 0
        
        for para in doc.paragraphs:
            para_text = para.text.strip()
            
            # Check if paragraph is a heading
            style_name = para.style.name if para.style else ""
            is_heading = style_name.startswith('Heading')
            
            if is_heading:
                # Save previous section if exists
                if current_heading:
                    section_content = "\n\n".join(current_content)
                    sections.append(DocumentSection(
                        level=current_level,
                        title=current_heading,
                        content=section_content,
                        start_position=current_start,
                        end_position=current_position
                    ))
                
                # Start new section
                current_heading = para_text
                current_content = []
                current_start = current_position
                
                # Extract heading level (e.g., "Heading 1" -> 1)
                try:
                    level_str = style_name.replace('Heading', '').strip()
                    current_level = int(level_str) if level_str.isdigit() else 1
                except:
                    current_level = 1
            else:
                # Add to current section content
                if para_text:
                    current_content.append(para_text)
            
            current_position += len(para.text) + 2  # +2 for newlines
        
        # Save last section
        if current_heading:
            section_content = "\n\n".join(current_content)
            sections.append(DocumentSection(
                level=current_level,
                title=current_heading,
                content=section_content,
                start_position=current_start,
                end_position=current_position
            ))
        
        # If no headings found, create one section with all content
        if not sections:
            all_text = "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])
            sections.append(DocumentSection(
                level=1,
                title="Document Content",
                content=all_text,
                start_position=0,
                end_position=len(all_text)
            ))
        
        logger.info(f"Extracted {len(sections)} sections from DOCX")
        return sections
