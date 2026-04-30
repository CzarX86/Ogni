"""Agno Knowledge Service Module

Knowledge base management using Agno's Knowledge class for RAG.
"""
import os
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    from agno.knowledge import Knowledge
    from agno.embedder.openai import OpenAIEmbedder
    from agno.vectordb.chroma import ChromaDb
    from agno.document.reader.text_reader import TextReader
    from agno.document.reader.pdf_reader import PDFReader
    AGNO_KNOWLEDGE_AVAILABLE = True
except ImportError:
    AGNO_KNOWLEDGE_AVAILABLE = False
    Knowledge = None
    OpenAIEmbedder = None
    ChromaDb = None

logger = logging.getLogger(__name__)


class AgnoKnowledgeService:
    """
    Service for managing clinical knowledge base using Agno Knowledge.
    
    Provides RAG (Retrieval-Augmented Generation) capabilities with:
    - Vector embeddings using OpenAI
    - ChromaDB for vector storage
    - Support for multiple document types (TXT, MD, PDF)
    """
    
    def __init__(
        self,
        tenant_id: str,
        knowledge_base_name: str = "clinical_knowledge",
        chroma_path: Optional[str] = None,
        embedder_model: str = "text-embedding-3-small",
    ):
        """
        Initialize Agno Knowledge Service.
        
        Args:
            tenant_id: Tenant identifier for isolation
            knowledge_base_name: Name of the knowledge base
            chroma_path: Path to ChromaDB storage (default: ./chroma_db)
            embedder_model: OpenAI embedding model to use
        """
        if not AGNO_KNOWLEDGE_AVAILABLE:
            raise ImportError(
                "Agno Knowledge features require agno with knowledge extras. "
                "Install with: pip install agno[knowledge,chromadb]"
            )
        
        self.tenant_id = tenant_id
        self.knowledge_base_name = knowledge_base_name
        
        # Set ChromaDB path
        if chroma_path is None:
            chroma_path = os.getenv(
                "CHROMA_DB_PATH",
                f"./chroma_db/{tenant_id}"
            )
        
        # Create embedder
        self.embedder = OpenAIEmbedder(model=embedder_model)
        
        # Create vector database
        self.vectordb = ChromaDb(
            collection_name=f"{knowledge_base_name}_{tenant_id}",
            embedder=self.embedder,
            path=chroma_path,
        )
        
        # Create knowledge base
        self.knowledge = Knowledge(
            name=knowledge_base_name,
            vectordb=self.vectordb,
        )
        
        logger.info(f"Initialized Agno Knowledge: {knowledge_base_name} for tenant {tenant_id}")
    
    def load_documents(
        self,
        directory: str,
        file_types: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Load documents from a directory into the knowledge base.
        
        Args:
            directory: Path to directory containing documents
            file_types: List of file extensions to load (default: ['.txt', '.md', '.pdf'])
        
        Returns:
            Dictionary with loading results
        """
        if file_types is None:
            file_types = ['.txt', '.md', '.pdf']
        
        loaded_count = 0
        errors = []
        
        directory_path = Path(directory)
        if not directory_path.exists():
            return {
                "success": False,
                "error": f"Directory not found: {directory}",
            }
        
        # Load documents based on type
        for file_path in directory_path.rglob('*'):
            if file_path.suffix.lower() not in file_types:
                continue
            
            try:
                if file_path.suffix.lower() == '.pdf':
                    reader = PDFReader()
                else:
                    reader = TextReader()
                
                documents = reader.read(file_path)
                if documents:
                    self.knowledge.load_documents(documents)
                    loaded_count += 1
                    logger.info(f"Loaded document: {file_path.name}")
            
            except Exception as e:
                error_msg = f"Error loading {file_path.name}: {str(e)}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        return {
            "success": True,
            "loaded_documents": loaded_count,
            "errors": errors,
            "knowledge_base": self.knowledge_base_name,
        }
    
    def search(
        self,
        query: str,
        top_k: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Search the knowledge base.
        
        Args:
            query: Search query
            top_k: Number of results to return
            filters: Optional filters for search
        
        Returns:
            List of search results with content and metadata
        """
        try:
            results = self.knowledge.search(
                query=query,
                top_k=top_k,
                filters=filters,
            )
            
            # Format results
            formatted_results = []
            for result in results:
                formatted_results.append({
                    "content": result.content if hasattr(result, 'content') else str(result),
                    "metadata": result.metadata if hasattr(result, 'metadata') else {},
                    "score": result.score if hasattr(result, 'score') else None,
                })
            
            logger.info(f"Knowledge search: {query[:50]}... found {len(formatted_results)} results")
            return formatted_results
        
        except Exception as e:
            logger.error(f"Knowledge search error: {e}")
            return []
    
    def add_document(
        self,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        document_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Add a document to the knowledge base.
        
        Args:
            content: Document content
            metadata: Optional metadata
            document_id: Optional document ID
        
        Returns:
            Dictionary with add result
        """
        try:
            from agno.document import Document
            
            doc = Document(
                content=content,
                metadata=metadata or {},
                document_id=document_id,
            )
            
            self.knowledge.load_documents([doc])
            
            logger.info(f"Added document to knowledge base: {document_id or 'unnamed'}")
            
            return {
                "success": True,
                "document_id": document_id,
            }
        
        except Exception as e:
            logger.error(f"Error adding document: {e}")
            return {
                "success": False,
                "error": str(e),
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get knowledge base statistics.
        
        Returns:
            Dictionary with statistics
        """
        try:
            # Get collection info from ChromaDB
            collection = self.vectordb.get_collection()
            count = collection.count() if collection else 0
            
            return {
                "knowledge_base": self.knowledge_base_name,
                "tenant_id": self.tenant_id,
                "document_count": count,
                "collection": self.vectordb.collection_name,
                "embedder_model": self.embedder.model if self.embedder else None,
            }
        
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {
                "knowledge_base": self.knowledge_base_name,
                "error": str(e),
            }
    
    def clear(self) -> Dict[str, Any]:
        """
        Clear the knowledge base.
        
        Returns:
            Dictionary with clear result
        """
        try:
            self.vectordb.delete()
            logger.info(f"Cleared knowledge base: {self.knowledge_base_name}")
            
            return {
                "success": True,
                "message": f"Knowledge base cleared: {self.knowledge_base_name}",
            }
        
        except Exception as e:
            logger.error(f"Error clearing knowledge base: {e}")
            return {
                "success": False,
                "error": str(e),
            }


# Convenience function for creating knowledge service
def create_knowledge_service(
    tenant_id: str,
    **kwargs
) -> AgnoKnowledgeService:
    """
    Create a knowledge service for a tenant.
    
    Args:
        tenant_id: Tenant identifier
        **kwargs: Additional arguments for AgnoKnowledgeService
    
    Returns:
        Configured AgnoKnowledgeService instance
    """
    return AgnoKnowledgeService(tenant_id, **kwargs)
