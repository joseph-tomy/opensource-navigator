from edge_cases.dup_imports_and_constants import API_VERSION
from edge_cases.self_ref import ping
from python_app.auth import AuthService
from python_app.database import get_default_database
from python_app.service import UserService, handle_login
from python_app.subpkg.deep.validator import format_greeting, validate_email


def login_route(email: str, password: str) -> dict:
    if not validate_email(email):
        return {"ok": False, "version": API_VERSION, "error": "invalid_email"}
    result = handle_login(email, password)
    return {"ok": True, "greeting": format_greeting(email), "data": result}


def health_route() -> dict:
    db = get_default_database()
    auth = AuthService(db)
    _ = UserService()
    return {"status": ping(), "has_auth": auth is not None}
