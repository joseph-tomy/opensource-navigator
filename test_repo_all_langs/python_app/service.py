import json

from python_app.auth import AuthService
from python_app.database import get_default_database


class UserService:
    """Coordinates user login using AuthService and Database."""

    def __init__(self):
        self.db = get_default_database()
        self.auth = AuthService(self.db)

    def login(self, username: str, password: str) -> str:
        ok = self.auth.authenticate(username, password)
        return json.dumps({"username": username, "authenticated": ok})


def log_event(event: str) -> None:
    print(f"[EVENT] {event}")


def handle_login(username: str, password: str) -> str:
    service = UserService()
    return service.login(username, password)
