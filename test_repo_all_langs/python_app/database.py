import os
import sqlite3


class Database:
    """Simple SQLite database wrapper."""

    def __init__(self, path: str = ":memory:"):
        self.path = path
        self.conn = None

    def connect(self):
        dsn = os.getenv("DATABASE_URL", self.path)
        self.conn = sqlite3.connect(dsn)
        return self.conn

    def query(self, sql: str):
        if self.conn is None:
            self.connect()
        return self.conn.execute(sql).fetchall()


def get_default_database() -> Database:
    return Database()
