"""
backend/embeddings/faiss_service.py

Local FAISS Vector Indexing & Search Service for OpenSource Navigator.

Uses FAISS (IndexFlatIP with L2 normalization) to perform fast, local Cosine Similarity
searches over symbol-aware code chunk embeddings.
"""

from typing import Any, Dict, List, Optional
import faiss
import numpy as np


class FAISSService:
    """
    Manages local FAISS vector index and metadata mapping for fast semantic search.
    """

    def __init__(self, dimension: int = 384):
        """
        Initialize FAISS index.

        Args:
            dimension (int): Vector dimension (default: 384 for all-MiniLM-L6-v2).
        """
        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)
        self.chunks_metadata: List[Dict[str, Any]] = []

    def build_index(self, chunks: List[Dict[str, Any]], vectors: List[List[float]]) -> int:
        """
        Build FAISS vector index from code chunks and embedding vectors.

        Args:
            chunks (List[Dict[str, Any]]): List of chunk metadata dictionaries.
            vectors (List[List[float]]): List of embedding vectors.

        Returns:
            int: Number of vectors added to the index.
        """
        if not vectors or not chunks or len(chunks) != len(vectors):
            self.index.reset()
            self.chunks_metadata = []
            return 0

        # Convert vectors to 2D float32 numpy array
        np_vectors = np.array(vectors, dtype=np.float32)

        # Normalize vectors for Cosine Similarity (Inner Product of normalized vectors = Cosine Similarity)
        faiss.normalize_L2(np_vectors)

        # Reset index and add vectors
        self.index.reset()
        self.index.add(np_vectors)
        self.chunks_metadata = list(chunks)

        return self.index.ntotal

    def search(self, query_vector: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Perform vector similarity search for a query embedding.

        Args:
            query_vector (List[float]): The 384-dim numerical query embedding.
            top_k (int): Number of top results to return.

        Returns:
            List[Dict[str, Any]]: Ranked list of matched code chunks with similarity scores.
        """
        if self.index.ntotal == 0 or not query_vector or top_k <= 0:
            return []

        # Convert query vector to 2D float32 numpy array & normalize
        np_query = np.array([query_vector], dtype=np.float32)
        faiss.normalize_L2(np_query)

        # Query top_k nearest neighbors
        k_to_search = min(top_k, self.index.ntotal)
        distances, indices = self.index.search(np_query, k_to_search)

        results: List[Dict[str, Any]] = []
        if len(distances) > 0 and len(indices) > 0:
            for score, idx in zip(distances[0], indices[0]):
                if idx < 0 or idx >= len(self.chunks_metadata):
                    continue

                chunk_item = dict(self.chunks_metadata[idx])
                # Convert inner product score to a clean similarity score between 0.0 and 1.0
                raw_score = float(score)
                norm_score = round(max(0.0, min(1.0, raw_score)), 4)

                chunk_item["similarity_score"] = norm_score
                results.append(chunk_item)

        # Sort by similarity score descending
        results.sort(key=lambda x: x.get("similarity_score", 0.0), reverse=True)
        return results

    def reset(self) -> None:
        """Clear the FAISS index and metadata cache."""
        self.index.reset()
        self.chunks_metadata = []
