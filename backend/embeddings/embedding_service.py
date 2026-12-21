"""
backend/embeddings/embedding_service.py

Converts source-code text and natural-language queries into numerical embedding vectors
using sentence-transformers.
"""

import threading
from typing import Dict, List
from sentence_transformers import SentenceTransformer

_MODEL_CACHE: Dict[str, "EmbeddingService"] = {}
_MODEL_LOCK = threading.Lock()


def get_embedding_service(
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
) -> "EmbeddingService":
    """
    Return a cached singleton EmbeddingService instance for the given model name.
    """
    service = _MODEL_CACHE.get(model_name)
    if service is None:
        with _MODEL_LOCK:
            service = _MODEL_CACHE.get(model_name)
            if service is None:
                service = EmbeddingService(model_name=model_name)
                _MODEL_CACHE[model_name] = service
    return service


class EmbeddingService:
    """
    Converts source-code text and natural-language queries
    into numerical embedding vectors.
    """

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    ):
        """
        Load the embedding model, preferring the local cache to avoid offline retries.

        Args:
            model_name: Name of the sentence-transformers embedding model.
        """
        try:
            self.model = SentenceTransformer(model_name, local_files_only=True)
        except Exception as local_err:
            err_name = type(local_err).__name__
            err_msg = str(local_err).lower()
            is_missing_local = (
                isinstance(local_err, FileNotFoundError)
                or "localentrynotfound" in err_name.lower()
                or "cannot find" in err_msg
                or "not found in" in err_msg
                or "local cache" in err_msg
            )
            if not is_missing_local:
                raise
            self.model = SentenceTransformer(model_name)

    def embed(self, text: str) -> List[float]:
        """
        Convert a single piece of text into an embedding.

        Args:
            text: Source code, documentation, or query text.

        Returns:
            A numerical embedding vector.
        """
        if not text or not text.strip():
            raise ValueError("Text cannot be empty.")

        vector = self.model.encode(
            text,
            convert_to_numpy=True
        )

        return vector.tolist()

    def embed_many(
        self,
        texts: List[str]
    ) -> List[List[float]]:
        """
        Convert multiple texts into embedding vectors.

        Args:
            texts: List of source-code chunks or queries.

        Returns:
            A list of embedding vectors.
        """
        if not texts:
            return []

        for text in texts:
            if not text or not text.strip():
                raise ValueError(
                    "Embedding input cannot contain empty text."
                )

        vectors = self.model.encode(
            texts,
            convert_to_numpy=True
        )

        return vectors.tolist()

    def dimension(self) -> int:
        """
        Return the dimensionality of the embedding model.
        """
        if hasattr(self.model, "get_embedding_dimension"):
            return self.model.get_embedding_dimension()
        return self.model.get_sentence_embedding_dimension()

