"""
backend/test_faiss_search.py

Unit test suite and standalone test for FAISS vector search integration.
"""

import unittest
from embeddings.embedding_service import get_embedding_service
from embeddings.faiss_service import FAISSService


class TestFAISSSearch(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.embedder = get_embedding_service()
        cls.faiss_service = FAISSService(dimension=cls.embedder.dimension())

        cls.chunks = [
            {
                "file": "password_service.py",
                "symbol": "AuthService.reset_password",
                "type": "Method",
                "code": "def reset_password(user, new_password):\n    user.password = hash_password(new_password)\n    user.save()\n    send_password_reset_email(user)",
                "metadata": {"language": "Python", "lines": "20-25"}
            },
            {
                "file": "auth_controller.py",
                "symbol": "AuthController.reset_password_request",
                "type": "Method",
                "code": "def reset_password_request(request):\n    email = request.data.get('email')\n    send_reset_link(email)",
                "metadata": {"language": "Python", "lines": "40-45"}
            },
            {
                "file": "user_repository.py",
                "symbol": "UserRepository.update_password",
                "type": "Method",
                "code": "def update_password(user_id, password_hash):\n    db.execute('UPDATE users SET password = ? WHERE id = ?', (password_hash, user_id))",
                "metadata": {"language": "Python", "lines": "100-105"}
            },
            {
                "file": "database.py",
                "symbol": "Database.connect",
                "type": "Method",
                "code": "def connect():\n    return sqlite3.connect('app.db')",
                "metadata": {"language": "Python", "lines": "1-5"}
            }
        ]

        # Compute embeddings for chunks
        cls.chunk_texts = [
            f"File: {c['file']}\nSymbol: {c['symbol']}\nCode:\n{c['code']}"
            for c in cls.chunks
        ]
        cls.vectors = cls.embedder.embed_many(cls.chunk_texts)
        cls.faiss_service.build_index(cls.chunks, cls.vectors)

    def test_faiss_index_building(self):
        self.assertEqual(self.faiss_service.index.ntotal, 4)

    def test_vector_search_password_reset(self):
        query = "Where is password reset implemented?"
        query_vec = self.embedder.embed(query)
        results = self.faiss_service.search(query_vec, top_k=3)

        self.assertEqual(len(results), 3)
        # Check that top result is password-related
        top_file = results[0]["file"]
        self.assertIn(top_file, ["password_service.py", "auth_controller.py", "user_repository.py"])
        # Check similarity score field exists and is float between 0 and 1
        for res in results:
            self.assertIn("similarity_score", res)
            self.assertGreaterEqual(res["similarity_score"], 0.0)
            self.assertLessEqual(res["similarity_score"], 1.0)

    def test_search_database_connection(self):
        query = "How to connect to database?"
        query_vec = self.embedder.embed(query)
        results = self.faiss_service.search(query_vec, top_k=1)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["file"], "database.py")

    def test_empty_query_or_index(self):
        empty_service = FAISSService()
        self.assertEqual(empty_service.search([0.0] * 384), [])


def main():
    print("==================================================")
    print("Starting FAISS Vector Search Test")
    print("==================================================")

    embedder = EmbeddingService()
    faiss_service = FAISSService(dimension=embedder.dimension())

    chunks = [
        {
            "file": "password_service.py",
            "symbol": "AuthService.reset_password",
            "type": "Method",
            "code": "def reset_password(user, new_password):\n    user.password = hash_password(new_password)\n    user.save()\n    send_password_reset_email(user)",
            "metadata": {"language": "Python", "lines": "20-25"}
        },
        {
            "file": "auth_controller.py",
            "symbol": "AuthController.reset_password_request",
            "type": "Method",
            "code": "def reset_password_request(request):\n    email = request.data.get('email')\n    send_reset_link(email)",
            "metadata": {"language": "Python", "lines": "40-45"}
        },
        {
            "file": "user_repository.py",
            "symbol": "UserRepository.update_password",
            "type": "Method",
            "code": "def update_password(user_id, password_hash):\n    db.execute('UPDATE users SET password = ? WHERE id = ?', (password_hash, user_id))",
            "metadata": {"language": "Python", "lines": "100-105"}
        },
        {
            "file": "database.py",
            "symbol": "Database.connect",
            "type": "Method",
            "code": "def connect():\n    return sqlite3.connect('app.db')",
            "metadata": {"language": "Python", "lines": "1-5"}
        }
    ]

    print("\nIndexing 4 code chunks into FAISS...")
    texts = [f"File: {c['file']}\nSymbol: {c['symbol']}\nCode:\n{c['code']}" for c in chunks]
    vectors = embedder.embed_many(texts)
    added = faiss_service.build_index(chunks, vectors)
    print(f"Successfully indexed {added} vectors into FAISS (IndexFlatIP, L2 normalized).")

    query = "Where is password reset implemented?"
    print(f"\nQuery: '{query}'")
    query_vec = embedder.embed(query)
    results = faiss_service.search(query_vec, top_k=3)

    print("\nResults:")
    for idx, item in enumerate(results, 1):
        print(f"{idx}. {item['file']} -> {item['symbol']} (Similarity: {item['similarity_score']})")

    print("\nRunning unittest suite...")
    unittest.main(exit=False)


if __name__ == "__main__":
    main()
