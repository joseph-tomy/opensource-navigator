import hashlib
import os
from os import getenv

from python_app.database import Database
from python_app.service import log_event


class AuthService:
    """Handles user authentication and password verification."""

    def __init__(self, db: Database):
        self.db = db

    def authenticate(self, username: str, password: str) -> bool:
        hashed = hash_password(password)
        log_event(f"auth:{username}")
        return verify_password(password, hashed)


def hash_password(password: str) -> str:
    salt = getenv("AUTH_SALT") or os.getenv("DEFAULT_SALT", "dev")
    return hashlib.sha256(f"{salt}:{password}".encode("utf-8")).hexdigest()


def verify_password(password: str, expected_hash: str) -> bool:
    return hash_password(password) == expected_hash
