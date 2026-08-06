import unittest
import tempfile
from pathlib import Path
from analyzers.ts_ast_parser import parse_ts_file


class TestTSASTParser(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.ts_file = Path(self.temp_dir.name) / "sample.ts"

        ts_code = """
        import type { User } from './models';
        import { repository } from 'express';

        export interface UserConfig {
            id: string;
        }

        export enum Status {
            ACTIVE,
            INACTIVE
        }

        export class AuthService {
            private token: string;
        }

        export async function authenticateUser(config: UserConfig): Promise<boolean> {
            return true;
        }

        const parseToken = (raw: string): string => {
            return raw.trim();
        };
        """
        with open(self.ts_file, "w", encoding="utf-8") as f:
            f.write(ts_code)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_parse_ts_file_success(self):
        report = parse_ts_file(str(self.ts_file))

        self.assertEqual(report["file_name"], "sample.ts")
        self.assertIn("./models", report["imports"])
        self.assertIn("express", report["imports"])
        self.assertIn("UserConfig", report["classes"])
        self.assertIn("Status", report["classes"])
        self.assertIn("AuthService", report["classes"])
        self.assertIn("authenticateUser", report["functions"])
        self.assertIn("parseToken", report["functions"])

    def test_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            parse_ts_file("non_existent.ts")


if __name__ == "__main__":
    unittest.main()
