"""Knowledge folder indexing and management"""

import logging
import json
from pathlib import Path
from typing import List, Optional
from app.core.models import KnowledgeBase, KnowledgeDocument
from app.parsers.parser_factory import ParserFactory


logger = logging.getLogger(__name__)


class KnowledgeIndexer:
    """Index and manage knowledge folder contents"""
    
    def __init__(self, max_folder_size_gb: float = 1.0):
        """
        Initialize KnowledgeIndexer
        
        Args:
            max_folder_size_gb: Maximum folder size in gigabytes
        """
        self.max_folder_size_gb = max_folder_size_gb
        self.max_folder_size_bytes = int(max_folder_size_gb * 1024 * 1024 * 1024)
        self.parser_factory = ParserFactory()
        self._cached_index: Optional[KnowledgeBase] = None
        self._cached_folder_path: Optional[str] = None
        self._document_fingerprint: Optional[str] = None
    
    def clear_cache(self) -> None:
        """
        Clear all cached document context and reset indexer state.
        
        This method ensures complete document context isolation by clearing:
        - Cached knowledge base index
        - Cached folder path
        - Document fingerprint
        
        Should be called when switching between documents or starting new projects
        to prevent document context contamination.
        """
        logger.info("Clearing knowledge indexer cache for document context isolation")
        self._cached_index = None
        self._cached_folder_path = None
        self._document_fingerprint = None
        logger.debug("Knowledge indexer cache cleared successfully")
    
    def _generate_document_fingerprint(self, folder_path: str) -> str:
        """
        Generate a fingerprint for the document context to detect changes.
        
        Args:
            folder_path: Path to knowledge folder
            
        Returns:
            Fingerprint string representing the current document context
        """
        import hashlib
        
        path = Path(folder_path)
        fingerprint_data = []
        
        # Include folder path
        fingerprint_data.append(str(path.absolute()))
        
        # Include modification times and file sizes of all files
        try:
            for file_path in sorted(path.rglob('*')):
                if file_path.is_file():
                    stat = file_path.stat()
                    fingerprint_data.append(f"{file_path.name}:{stat.st_mtime}:{stat.st_size}")
        except (OSError, PermissionError) as e:
            logger.warning(f"Could not access file for fingerprinting: {e}")
        
        # Generate hash of all data
        fingerprint_str = "|".join(fingerprint_data)
        fingerprint = hashlib.md5(fingerprint_str.encode('utf-8')).hexdigest()
        
        logger.debug(f"Generated document fingerprint: {fingerprint} for path: {folder_path}")
        return fingerprint
    def index_folder(self, folder_path: str) -> KnowledgeBase:
        """
        Scan folder and index all supported documents
        
        Simple MVP implementation:
        - Scans folder for supported file types
        - Extracts text content from each file
        - Stores indexed content locally
        - No advanced retrieval (semantic search, embeddings) in MVP
        
        Enhanced with document context isolation:
        - Clears cache if folder path differs from cached path
        - Generates document fingerprint to detect content changes
        - Implements cache invalidation based on document context changes
        
        Args:
            folder_path: Path to knowledge folder
            
        Returns:
            KnowledgeBase with indexed documents
            
        Raises:
            FileNotFoundError: If folder doesn't exist
            PermissionError: If folder is not accessible
            ValueError: If folder size exceeds limit
        """
        path = Path(folder_path)
        
        # Validate folder exists
        if not path.exists():
            raise FileNotFoundError(f"Knowledge folder not found: {folder_path}")
        
        if not path.is_dir():
            raise ValueError(f"Path is not a directory: {folder_path}")
        
        # Check folder accessibility
        try:
            list(path.iterdir())
        except PermissionError:
            raise PermissionError(f"Cannot access knowledge folder: {folder_path}")
        
        # Generate document fingerprint for context validation
        current_fingerprint = self._generate_document_fingerprint(folder_path)
        
        # Check if cache invalidation is needed
        cache_invalid = (
            self._cached_folder_path != str(path) or
            self._document_fingerprint != current_fingerprint or
            self._cached_index is None
        )
        
        if cache_invalid:
            if self._cached_folder_path and self._cached_folder_path != str(path):
                logger.info(f"Folder path changed from {self._cached_folder_path} to {folder_path}, clearing cache")
            elif self._document_fingerprint and self._document_fingerprint != current_fingerprint:
                logger.info(f"Document content changed (fingerprint: {self._document_fingerprint} -> {current_fingerprint}), clearing cache")
            else:
                logger.info(f"No cached index found, indexing folder: {folder_path}")
            
            # Clear cache before indexing new content
            self.clear_cache()
        else:
            logger.info(f"Using cached index for folder: {folder_path}")
            return self._cached_index
        
        # Calculate folder size
        total_size = self._calculate_folder_size(path)
        if total_size > self.max_folder_size_bytes:
            size_gb = total_size / (1024 * 1024 * 1024)
            raise ValueError(
                f"Folder size ({size_gb:.2f} GB) exceeds limit ({self.max_folder_size_gb} GB)"
            )
        
        # Index all supported files
        documents = []
        supported_formats = self.parser_factory.get_supported_formats()
        
        for file_path in path.rglob('*'):
            if file_path.is_file():
                extension = file_path.suffix.lower()
                if extension in supported_formats:
                    try:
                        doc = self._index_file(file_path)
                        documents.append(doc)
                        logger.debug(f"Indexed: {file_path.name}")
                    except Exception as e:
                        logger.warning(f"Failed to index {file_path.name}: {e}")
        
        knowledge_base = KnowledgeBase(
            folder_path=str(path),
            documents=documents,
            total_size_bytes=total_size
        )
        
        # Cache the index with document context validation
        self._cached_index = knowledge_base
        self._cached_folder_path = str(path)
        self._document_fingerprint = current_fingerprint
        
        logger.info(f"Indexed {len(documents)} documents from {folder_path} (fingerprint: {current_fingerprint})")
        return knowledge_base
    
    def get_relevant_context(
        self,
        query: str,
        knowledge_base: Optional[KnowledgeBase] = None,
        max_tokens: int = 2000
    ) -> str:
        """
        Retrieve relevant knowledge snippets for query
        
        MVP implementation uses simple keyword matching:
        - Splits query into keywords
        - Searches for documents containing keywords
        - Returns concatenated relevant snippets
        - No semantic search or embeddings in MVP
        
        Args:
            query: Search query (e.g., chapter content, scenario name)
            knowledge_base: KnowledgeBase to search (uses cached if None)
            max_tokens: Maximum tokens to return (approximate)
            
        Returns:
            Concatenated relevant context snippets
        """
        # Use cached knowledge base if available
        if knowledge_base is None:
            knowledge_base = self._cached_index
        
        if knowledge_base is None or not knowledge_base.documents:
            logger.warning("No knowledge base available for context retrieval")
            return ""
        
        # Extract keywords from query (simple tokenization)
        keywords = self._extract_keywords(query)
        
        if not keywords:
            logger.debug("No keywords extracted from query")
            return ""
        
        # Find relevant documents and snippets
        relevant_snippets = []
        max_chars = max_tokens * 4  # Rough approximation: 1 token ≈ 4 chars
        
        for doc in knowledge_base.documents:
            # Check if document contains any keywords
            doc_content_lower = doc.content.lower()
            matching_keywords = [kw for kw in keywords if kw in doc_content_lower]
            
            if matching_keywords:
                # Extract relevant snippet around keywords
                snippet = self._extract_snippet(doc.content, matching_keywords)
                if snippet:
                    relevant_snippets.append(f"[{doc.file_path}]\n{snippet}")
        
        # Concatenate snippets up to max_chars
        context = "\n\n".join(relevant_snippets)
        if len(context) > max_chars:
            context = context[:max_chars] + "..."
        
        logger.debug(f"Retrieved {len(relevant_snippets)} relevant snippets")
        return context
    
    def refresh_index(self, folder_path: Optional[str] = None) -> KnowledgeBase:
        """
        Re-index knowledge folder contents
        
        Enhanced with cache clearing to ensure document context isolation.
        Always clears cache before re-indexing to prevent contamination.
        
        Args:
            folder_path: Path to folder (uses cached path if None)
            
        Returns:
            Updated KnowledgeBase
            
        Raises:
            ValueError: If no folder path provided and no cached path
        """
        path = folder_path or self._cached_folder_path
        
        if path is None:
            raise ValueError("No folder path provided and no cached path available")
        
        logger.info(f"Refreshing index for: {path} (clearing cache first)")
        
        # Always clear cache before re-indexing to ensure fresh context
        self.clear_cache()
        
        return self.index_folder(path)
    
    def save_index(self, knowledge_base: KnowledgeBase, output_path: str) -> None:
        """
        Save knowledge base index to JSON file
        
        Args:
            knowledge_base: KnowledgeBase to save
            output_path: Path to output JSON file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(knowledge_base.to_json())
        
        logger.info(f"Saved knowledge base index to: {output_path}")
    
    def load_index(self, index_path: str) -> KnowledgeBase:
        """
        Load knowledge base index from JSON file
        
        Args:
            index_path: Path to JSON file
            
        Returns:
            Loaded KnowledgeBase
            
        Raises:
            FileNotFoundError: If index file doesn't exist
        """
        if not Path(index_path).exists():
            raise FileNotFoundError(f"Index file not found: {index_path}")
        
        with open(index_path, 'r', encoding='utf-8') as f:
            json_str = f.read()
        
        knowledge_base = KnowledgeBase.from_json(json_str)
        
        # Cache the loaded index
        self._cached_index = knowledge_base
        self._cached_folder_path = knowledge_base.folder_path
        
        logger.info(f"Loaded knowledge base index from: {index_path}")
        return knowledge_base
    
    def _calculate_folder_size(self, path: Path) -> int:
        """Calculate total size of folder in bytes"""
        total_size = 0
        for file_path in path.rglob('*'):
            if file_path.is_file():
                try:
                    total_size += file_path.stat().st_size
                except (OSError, PermissionError):
                    logger.warning(f"Cannot access file size: {file_path}")
        return total_size
    
    def _index_file(self, file_path: Path) -> KnowledgeDocument:
        """
        Index a single file
        
        Args:
            file_path: Path to file
            
        Returns:
            KnowledgeDocument with extracted content
        """
        parser = self.parser_factory.get_parser(str(file_path))
        if parser is None:
            raise ValueError(f"No parser available for: {file_path}")
        
        # Parse document
        parsed_doc = parser.parse(str(file_path))
        
        # Extract simple keywords (for basic search)
        keywords = self._extract_keywords(parsed_doc.content)
        
        return KnowledgeDocument(
            file_path=str(file_path),
            file_type=parsed_doc.file_type,
            content=parsed_doc.content,
            summary=None,  # No summarization in MVP
            keywords=keywords[:50]  # Limit to 50 keywords
        )
    
    def _extract_keywords(self, text: str, max_keywords: int = 50) -> List[str]:
        """
        Extract keywords from text (simple tokenization)
        
        MVP implementation:
        - Converts to lowercase
        - Splits on whitespace and punctuation
        - Filters out short words (< 3 chars)
        - Removes common stop words
        - Returns unique keywords
        
        Args:
            text: Text to extract keywords from
            max_keywords: Maximum number of keywords to return
            
        Returns:
            List of keywords
        """
        # Common stop words to filter out
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be',
            'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
            'would', 'should', 'could', 'may', 'might', 'must', 'can', 'this',
            'that', 'these', 'those', 'it', 'its', 'they', 'them', 'their'
        }
        
        # Convert to lowercase and split
        words = text.lower().split()
        
        # Filter and clean
        keywords = []
        for word in words:
            # Remove punctuation
            word = ''.join(c for c in word if c.isalnum())
            # Filter: length >= 3, not a stop word
            if len(word) >= 3 and word not in stop_words:
                keywords.append(word)
        
        # Return unique keywords (preserve order)
        seen = set()
        unique_keywords = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)
                if len(unique_keywords) >= max_keywords:
                    break
        
        return unique_keywords
    
    def _extract_snippet(
        self,
        content: str,
        keywords: List[str],
        snippet_length: int = 300
    ) -> str:
        """
        Extract relevant snippet around keywords
        
        Args:
            content: Full document content
            keywords: Keywords to search for
            snippet_length: Length of snippet to extract
            
        Returns:
            Relevant snippet
        """
        content_lower = content.lower()
        
        # Find first occurrence of any keyword
        first_pos = len(content)
        for keyword in keywords:
            pos = content_lower.find(keyword)
            if pos != -1 and pos < first_pos:
                first_pos = pos
        
        if first_pos == len(content):
            # No keywords found, return beginning
            return content[:snippet_length] + "..."
        
        # Extract snippet around keyword
        start = max(0, first_pos - snippet_length // 2)
        end = min(len(content), first_pos + snippet_length // 2)
        
        snippet = content[start:end].strip()
        
        # Add ellipsis if truncated
        if start > 0:
            snippet = "..." + snippet
        if end < len(content):
            snippet = snippet + "..."
        
        return snippet
