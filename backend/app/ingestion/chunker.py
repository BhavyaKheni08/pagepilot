"""
Chunker Module
==============
Handles splitting of text and markdown content into semantic chunks.
"""

from typing import List, Dict, Any
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

class Chunker:
    def __init__(self):
        # 1. Split by headers first to keep context
        self.markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "Header 1"),
                ("##", "Header 2"),
                ("###", "Header 3"),
            ]
        )
        
        # 2. Split long sections into smaller chunks
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            separators=["\n\n", "\n", " ", ""],
            length_function=len,
        )

    def split(self, text: str, source_url: str) -> List[Dict[str, Any]]:
        """
        Split markdown text into chunks with metadata.
        
        Args:
            text: The markdown content.
            source_url: The source URL of the content.
            
        Returns:
            List of dicts containing 'text' and 'metadata'.
        """
        # First pass: Split by headers
        header_splits = self.markdown_splitter.split_text(text)
        
        final_chunks = []
        
        for split in header_splits:
            # Get headers from metadata
            headers = split.metadata
            
            # Construct a composite header string for context
            # e.g. "Main Title > Section > Subsection"
            header_path = " > ".join(filter(None, [
                headers.get("Header 1"),
                headers.get("Header 2"),
                headers.get("Header 3")
            ]))
            
            # Second pass: Split content if it's too long
            content_chunks = self.text_splitter.create_documents([split.page_content])
            
            for chunk in content_chunks:
                # Merge metadata
                chunk_meta = {
                    "source_url": source_url,
                    "parent_header": header_path,
                    "modality": "text",
                    **headers
                }
                
                final_chunks.append({
                    "text": chunk.page_content,
                    "metadata": chunk_meta
                })
                
        return final_chunks
