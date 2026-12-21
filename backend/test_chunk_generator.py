"""
test_chunk_generator.py

Unit tests for the Symbol-Aware Code Chunk Generator.
"""

import unittest
from ai.code_chunk_generator import CodeChunk, generate_code_chunks
from ir.models import (
    ClassIR,
    FileIR,
    FunctionIR,
    InterfaceIR,
    MethodIR,
    RepositoryIR,
)


class TestCodeChunkGenerator(unittest.TestCase):
    def setUp(self):
        self.sample_ir = RepositoryIR(
            id="repo_test_123",
            repository_name="sample-project",
            repository_path="/tmp/sample-project",
            files=[
                FileIR(
                    id="file_auth",
                    name="auth.py",
                    path="/tmp/sample-project/src/auth.py",
                    relative_path="src/auth.py",
                    language="Python",
                    extension=".py",
                    classes=[
                        ClassIR(
                            id="cls_auth_service",
                            name="AuthService",
                            qualified_name="src/auth.py:AuthService",
                            parent_file="src/auth.py",
                            start_line=10,
                            end_line=50,
                            docstring="Authentication service class.",
                            methods=[
                                MethodIR(
                                    id="m_login",
                                    name="login",
                                    qualified_name="src/auth.py:AuthService.login",
                                    parent_file="src/auth.py",
                                    parent_class="AuthService",
                                    start_line=20,
                                    end_line=35,
                                    visibility="public",
                                )
                            ],
                        )
                    ],
                    functions=[
                        FunctionIR(
                            id="fn_hash_password",
                            name="hash_password",
                            qualified_name="src/auth.py:hash_password",
                            parent_file="src/auth.py",
                            start_line=55,
                            end_line=65,
                            docstring="Hashes raw password.",
                        )
                    ],
                    interfaces=[
                        InterfaceIR(
                            id="iface_authenticator",
                            name="IAuthenticator",
                            qualified_name="src/auth.py:IAuthenticator",
                            parent_file="src/auth.py",
                            start_line=70,
                            end_line=85,
                        )
                    ],
                )
            ],
        )

    def test_generate_code_chunks(self):
        chunks = generate_code_chunks(self.sample_ir)

        # Expected 4 chunks: 1 Class, 1 Method, 1 Function, 1 Interface
        self.assertEqual(len(chunks), 4)

        types = [c.symbol_type for c in chunks]
        self.assertIn("class", types)
        self.assertIn("method", types)
        self.assertIn("function", types)
        self.assertIn("interface", types)

        # Check Method chunk symbol naming (e.g. AuthService.login)
        method_chunk = next(c for c in chunks if c.symbol_type == "method")
        self.assertEqual(method_chunk.symbol_name, "AuthService.login")
        self.assertEqual(method_chunk.file_path, "src/auth.py")
        self.assertEqual(method_chunk.start_line, 20)
        self.assertEqual(method_chunk.end_line, 35)
        self.assertEqual(method_chunk.language, "Python")

        # Check Function chunk
        fn_chunk = next(c for c in chunks if c.symbol_type == "function")
        self.assertEqual(fn_chunk.symbol_name, "hash_password")
        self.assertEqual(fn_chunk.start_line, 55)
        self.assertEqual(fn_chunk.end_line, 65)

        # Check Interface chunk
        iface_chunk = next(c for c in chunks if c.symbol_type == "interface")
        self.assertEqual(iface_chunk.symbol_name, "IAuthenticator")

    def test_chunk_to_dict(self):
        chunks = generate_code_chunks(self.sample_ir)
        chunk_dict = chunks[0].to_dict()
        self.assertIn("chunk_id", chunk_dict)
        self.assertIn("file_path", chunk_dict)
        self.assertIn("symbol_name", chunk_dict)
        self.assertIn("symbol_type", chunk_dict)
        self.assertIn("metadata", chunk_dict)


if __name__ == "__main__":
    unittest.main()
