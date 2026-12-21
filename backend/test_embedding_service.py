"""
backend/test_embedding_service.py

Test suite and validation script for EmbeddingService.
Tests single code embedding, batch code embedding, natural language query embedding, and error handling.
"""

import unittest
from embeddings.embedding_service import get_embedding_service


class TestEmbeddingService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.service = get_embedding_service()

    def test_single_code_embedding(self):
        code = """
        def reset_password(user, new_password):
            user.password = new_password
            user.save()
        """
        vector = self.service.embed(code)
        self.assertIsInstance(vector, list)
        self.assertEqual(len(vector), 384)
        self.assertEqual(self.service.dimension(), 384)

    def test_multiple_code_chunks_embedding(self):
        chunks = [
            """
            def reset_password(user, new_password):
                user.password = new_password
                user.save()
            """,
            """
            def login(username, password):
                user = authenticate(username, password)
                return user
            """,
            """
            def connect_database():
                return database.connect()
            """,
        ]
        vectors = self.service.embed_many(chunks)
        self.assertEqual(len(vectors), 3)
        for vec in vectors:
            self.assertEqual(len(vec), 384)

    def test_query_embedding(self):
        query = "Where is password reset implemented?"
        vector = self.service.embed(query)
        self.assertEqual(len(vector), 384)

    def test_error_handling_empty_string(self):
        with self.assertRaises(ValueError):
            self.service.embed("")

    def test_error_handling_whitespace(self):
        with self.assertRaises(ValueError):
            self.service.embed("   ")

    def test_error_handling_empty_list(self):
        result = self.service.embed_many([])
        self.assertEqual(result, [])

    def test_error_handling_invalid_element_in_batch(self):
        with self.assertRaises(ValueError):
            self.service.embed_many(["valid code chunk", ""])


def main():
    print("==================================================")
    print("Starting EmbeddingService Test")
    print("==================================================")

    service = EmbeddingService()

    # 1. Single Code Test
    code = """
    def reset_password(user, new_password):
        user.password = new_password
        user.save()
    """
    vector = service.embed(code)
    print("\n--- 1. Single Code Chunk Test ---")
    print("Vector length:", len(vector))
    print("First 10 values:", [round(v, 4) for v in vector[:10]])
    print("Embedding dimension:", service.dimension())

    # 2. Batch Test
    chunks = [
        """
        def reset_password(user, new_password):
            user.password = new_password
            user.save()
        """,
        """
        def login(username, password):
            user = authenticate(username, password)
            return user
        """,
        """
        def connect_database():
            return database.connect()
        """,
    ]
    vectors = service.embed_many(chunks)
    print("\n--- 2. Multiple Chunks Batch Test ---")
    print("Number of chunks:", len(chunks))
    print("Number of vectors:", len(vectors))
    for index, vec in enumerate(vectors):
        print(f"Chunk {index + 1}: {len(vec)} dimensions")

    # 3. Query Embedding Test
    query = "Where is password reset implemented?"
    query_vector = service.embed(query)
    print("\n--- 3. Natural Language Query Embedding Test ---")
    print("Query:", f"'{query}'")
    print("Query vector dimension:", len(query_vector))
    print("First 5 values:", [round(v, 4) for v in query_vector[:5]])

    print("\nRunning unittest suite...")
    unittest.main(exit=False)


if __name__ == "__main__":
    main()
