"""Chapter extraction and editing operations"""

import logging
import uuid
from typing import List, Optional
from app.core.models import ParsedDocument, DocumentSection, Chapter


logger = logging.getLogger(__name__)


class ChapterExtractor:
    """Extract and manipulate chapters from parsed documents"""
    
    def __init__(self, min_chapter_length: int = 100):
        """
        Initialize ChapterExtractor
        
        Args:
            min_chapter_length: Minimum content length for a valid chapter
        """
        self.min_chapter_length = min_chapter_length
    
    def extract_from_document(
        self, 
        parsed_doc: ParsedDocument,
        min_chapter_length: Optional[int] = None
    ) -> List[Chapter]:
        """
        Extract chapters from parsed document
        
        Converts DocumentSection objects to Chapter objects with proper IDs
        and metadata. Filters out sections that are too short.
        
        Args:
            parsed_doc: Previously parsed document
            min_chapter_length: Override minimum chapter length
            
        Returns:
            List of Chapter objects
        """
        min_length = min_chapter_length or self.min_chapter_length
        chapters = []
        
        for section in parsed_doc.structure:
            # Skip sections with very little content
            if len(section.content.strip()) < min_length:
                logger.debug(f"Skipping short section: {section.title}")
                continue
            
            chapter = Chapter(
                id=str(uuid.uuid4()),
                name=section.title,
                description=self._generate_description(section),
                content=section.content,
                source_document=parsed_doc.file_path,
                metadata={
                    'level': section.level,
                    'start_position': section.start_position,
                    'end_position': section.end_position,
                    'file_type': parsed_doc.file_type
                }
            )
            chapters.append(chapter)
        
        logger.info(f"Extracted {len(chapters)} chapters from document")
        return chapters
    
    def merge_chapters(
        self, 
        chapters: List[Chapter], 
        indices: List[int],
        new_name: Optional[str] = None
    ) -> Chapter:
        """
        Merge multiple chapters into one
        
        Args:
            chapters: List of all chapters
            indices: Indices of chapters to merge
            new_name: Optional name for merged chapter
            
        Returns:
            New merged Chapter object
            
        Raises:
            ValueError: If indices are invalid
        """
        if not indices:
            raise ValueError("No indices provided for merge")
        
        if any(i < 0 or i >= len(chapters) for i in indices):
            raise ValueError(f"Invalid indices: {indices}")
        
        # Sort indices to merge in order
        sorted_indices = sorted(indices)
        chapters_to_merge = [chapters[i] for i in sorted_indices]
        
        # Create merged chapter
        merged_name = new_name or " + ".join([ch.name for ch in chapters_to_merge])
        merged_content = "\n\n".join([ch.content for ch in chapters_to_merge])
        merged_description = f"Merged from {len(chapters_to_merge)} chapters"
        
        # Combine source documents
        source_docs = list(set([ch.source_document for ch in chapters_to_merge]))
        
        merged_chapter = Chapter(
            id=str(uuid.uuid4()),
            name=merged_name,
            description=merged_description,
            content=merged_content,
            source_document=", ".join(source_docs),
            metadata={
                'merged_from': [ch.id for ch in chapters_to_merge],
                'original_names': [ch.name for ch in chapters_to_merge]
            }
        )
        
        logger.info(f"Merged {len(chapters_to_merge)} chapters into: {merged_name}")
        return merged_chapter
    
    def split_chapter(
        self, 
        chapter: Chapter, 
        split_point: int,
        first_name: Optional[str] = None,
        second_name: Optional[str] = None
    ) -> tuple[Chapter, Chapter]:
        """
        Split a chapter at specified position
        
        Args:
            chapter: Chapter to split
            split_point: Character position to split at
            first_name: Optional name for first part
            second_name: Optional name for second part
            
        Returns:
            Tuple of (first_chapter, second_chapter)
            
        Raises:
            ValueError: If split_point is invalid
        """
        if split_point <= 0 or split_point >= len(chapter.content):
            raise ValueError(f"Invalid split point: {split_point}")
        
        # Split content
        first_content = chapter.content[:split_point].strip()
        second_content = chapter.content[split_point:].strip()
        
        # Create first chapter
        first_chapter = Chapter(
            id=str(uuid.uuid4()),
            name=first_name or f"{chapter.name} (Part 1)",
            description=f"First part of split chapter: {chapter.name}",
            content=first_content,
            source_document=chapter.source_document,
            metadata={
                'split_from': chapter.id,
                'original_name': chapter.name,
                'part': 1
            }
        )
        
        # Create second chapter
        second_chapter = Chapter(
            id=str(uuid.uuid4()),
            name=second_name or f"{chapter.name} (Part 2)",
            description=f"Second part of split chapter: {chapter.name}",
            content=second_content,
            source_document=chapter.source_document,
            metadata={
                'split_from': chapter.id,
                'original_name': chapter.name,
                'part': 2
            }
        )
        
        logger.info(f"Split chapter '{chapter.name}' at position {split_point}")
        return first_chapter, second_chapter
    
    def add_chapter(
        self,
        chapters: List[Chapter],
        name: str,
        content: str,
        description: str = "",
        position: Optional[int] = None
    ) -> List[Chapter]:
        """
        Add a new chapter to the list
        
        Args:
            chapters: Existing list of chapters
            name: Name for new chapter
            content: Content for new chapter
            description: Optional description
            position: Optional position to insert (None = append)
            
        Returns:
            New list with added chapter
        """
        new_chapter = Chapter(
            id=str(uuid.uuid4()),
            name=name,
            description=description or f"Manually added chapter: {name}",
            content=content,
            source_document="manual",
            metadata={'manually_added': True}
        )
        
        new_chapters = chapters.copy()
        if position is None or position >= len(chapters):
            new_chapters.append(new_chapter)
            logger.info(f"Added chapter '{name}' at end")
        else:
            new_chapters.insert(position, new_chapter)
            logger.info(f"Added chapter '{name}' at position {position}")
        
        return new_chapters
    
    def remove_chapter(
        self,
        chapters: List[Chapter],
        index: int
    ) -> List[Chapter]:
        """
        Remove a chapter from the list
        
        Args:
            chapters: List of chapters
            index: Index of chapter to remove
            
        Returns:
            New list without removed chapter
            
        Raises:
            ValueError: If index is invalid
        """
        if index < 0 or index >= len(chapters):
            raise ValueError(f"Invalid index: {index}")
        
        removed_chapter = chapters[index]
        new_chapters = chapters[:index] + chapters[index + 1:]
        
        logger.info(f"Removed chapter '{removed_chapter.name}' at index {index}")
        return new_chapters
    
    def rename_chapter(
        self,
        chapter: Chapter,
        new_name: str,
        new_description: Optional[str] = None
    ) -> Chapter:
        """
        Rename a chapter (creates new Chapter object)
        
        Args:
            chapter: Chapter to rename
            new_name: New name for chapter
            new_description: Optional new description
            
        Returns:
            New Chapter object with updated name
        """
        # Create new chapter with updated name
        renamed_chapter = Chapter(
            id=chapter.id,  # Keep same ID
            name=new_name,
            description=new_description or chapter.description,
            content=chapter.content,
            source_document=chapter.source_document,
            created_at=chapter.created_at,
            metadata={
                **chapter.metadata,
                'renamed_from': chapter.name
            }
        )
        
        logger.info(f"Renamed chapter from '{chapter.name}' to '{new_name}'")
        return renamed_chapter
    
    def _generate_description(self, section: DocumentSection) -> str:
        """
        Generate a brief description from section content
        
        Args:
            section: DocumentSection to describe
            
        Returns:
            Brief description (first 100 chars of content)
        """
        content = section.content.strip()
        if len(content) <= 100:
            return content
        return content[:97] + "..."
