"""
backend/embeddings/__init__.py

Embedding & Vector Search module for OpenSource Navigator.
Exposes EmbeddingService and FAISSService.
"""

from embeddings.embedding_service import EmbeddingService
from embeddings.faiss_service import FAISSService

__all__ = ["EmbeddingService", "FAISSService"]
